"""Tests for TemplateRegistry: loading, rendering, validation, and fingerprints."""
import json
import tempfile
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from registry import TemplateRegistry, Template


class TestRegistryLoad(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self._write_default()

    def tearDown(self):
        self.tmp.cleanup()

    def _write_default(self):
        data = {
            "client": "default",
            "templates": {
                "initial": {
                    "name": "Initial outreach",
                    "subject": "Collab: {{campaign_name}}",
                    "body": "Hi {{creator_name}},\n\n{{pitch}}\n\nBest,\n{{sender_name}}",
                    "required": ["campaign_name", "creator_name", "pitch", "sender_name"],
                    "optional": []
                },
                "followup_1": {
                    "name": "Follow-up 1",
                    "subject": "Re: {{original_subject}}",
                    "body": "Hi {{creator_name}},\n\nFollowing up.\n\nBest,\n{{sender_name}}",
                    "required": ["original_subject", "creator_name", "sender_name"],
                    "optional": []
                }
            }
        }
        (self.dir / 'default.json').write_text(json.dumps(data))

    def _write_client(self, client, templates):
        data = {"client": client, "templates": templates}
        (self.dir / f'{client}.json').write_text(json.dumps(data))

    def test_loads_default_templates(self):
        reg = TemplateRegistry(self.dir)
        self.assertIn('default', reg.list_clients())
        t = reg.get('default', 'initial')
        self.assertIsInstance(t, Template)
        self.assertEqual(t.kind, 'initial')

    def test_all_kinds(self):
        reg = TemplateRegistry(self.dir)
        kinds = reg.all_kinds()
        self.assertIn('initial', kinds)
        self.assertIn('followup_1', kinds)

    def test_client_fallback_to_default(self):
        reg = TemplateRegistry(self.dir)
        t = reg.get('nonexistent_client', 'initial')
        self.assertEqual(t.client, 'default')

    def test_client_override(self):
        self._write_client('acme', {
            'initial': {
                'name': 'Acme outreach',
                'subject': 'ACME: {{campaign_name}}',
                'body': '{{creator_name}}, check out ACME.\n{{sender_name}}',
                'required': ['campaign_name', 'creator_name', 'sender_name'],
                'optional': []
            }
        })
        reg = TemplateRegistry(self.dir)
        t = reg.get('acme', 'initial')
        self.assertEqual(t.client, 'acme')
        self.assertIn('ACME', t.subject)
        # Fallback still works for non-overridden kinds
        t2 = reg.get('acme', 'followup_1')
        self.assertEqual(t2.client, 'default')

    def test_missing_kind_raises(self):
        reg = TemplateRegistry(self.dir)
        with self.assertRaises(ValueError):
            reg.get('default', 'nonexistent_kind')

    def test_empty_directory(self):
        empty = Path(self.tmp.name) / 'empty'
        empty.mkdir()
        reg = TemplateRegistry(empty)
        self.assertEqual(reg.list_clients(), [])

    def test_nonexistent_directory(self):
        reg = TemplateRegistry(Path(self.tmp.name) / 'nope')
        self.assertEqual(reg.list_clients(), [])


class TestRegistryRender(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        data = {
            "client": "default",
            "templates": {
                "initial": {
                    "name": "Initial",
                    "subject": "Collab: {{campaign_name}}",
                    "body": "Hi {{creator_name}},\n\n{{pitch}}\n\nBest,\n{{sender_name}}{{extra}}",
                    "required": ["campaign_name", "creator_name", "pitch", "sender_name"],
                    "optional": ["extra"]
                }
            }
        }
        (self.dir / 'default.json').write_text(json.dumps(data))
        self.reg = TemplateRegistry(self.dir)

    def tearDown(self):
        self.tmp.cleanup()

    def test_render_success(self):
        result = self.reg.render('default', 'initial', {
            'campaign_name': 'RingConn Q4',
            'creator_name': 'Alice',
            'pitch': 'We love your content.',
            'sender_name': 'Bob',
        })
        self.assertEqual(result['subject'], 'Collab: RingConn Q4')
        self.assertIn('Alice', result['body'])
        self.assertIn('template_id', result)
        self.assertIn('template_fingerprint', result)

    def test_render_missing_required(self):
        with self.assertRaises(ValueError) as ctx:
            self.reg.render('default', 'initial', {
                'campaign_name': 'Test',
            })
        self.assertIn('Missing required', str(ctx.exception))

    def test_render_optional_stripped(self):
        result = self.reg.render('default', 'initial', {
            'campaign_name': 'Test',
            'creator_name': 'Alice',
            'pitch': 'Hello',
            'sender_name': 'Bob',
        })
        self.assertNotIn('{{extra}}', result['body'])

    def test_render_optional_provided(self):
        result = self.reg.render('default', 'initial', {
            'campaign_name': 'Test',
            'creator_name': 'Alice',
            'pitch': 'Hello',
            'sender_name': 'Bob',
            'extra': '\nP.S. check our site',
        })
        self.assertIn('P.S. check our site', result['body'])

    def test_render_blank_required_rejected(self):
        with self.assertRaises(ValueError):
            self.reg.render('default', 'initial', {
                'campaign_name': 'Test',
                'creator_name': '   ',
                'pitch': 'Hello',
                'sender_name': 'Bob',
            })


class TestValidateVariables(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        data = {
            "client": "default",
            "templates": {
                "initial": {
                    "name": "Initial",
                    "subject": "{{campaign_name}}",
                    "body": "{{creator_name}} {{sender_name}}",
                    "required": ["campaign_name", "creator_name", "sender_name"],
                    "optional": []
                }
            }
        }
        (self.dir / 'default.json').write_text(json.dumps(data))
        self.reg = TemplateRegistry(self.dir)

    def tearDown(self):
        self.tmp.cleanup()

    def test_all_present(self):
        missing = self.reg.validate_variables('default', 'initial', {
            'campaign_name': 'X', 'creator_name': 'Y', 'sender_name': 'Z',
        })
        self.assertEqual(missing, [])

    def test_missing_vars(self):
        missing = self.reg.validate_variables('default', 'initial', {
            'campaign_name': 'X',
        })
        self.assertIn('creator_name', missing)
        self.assertIn('sender_name', missing)

    def test_none_value_is_missing(self):
        missing = self.reg.validate_variables('default', 'initial', {
            'campaign_name': 'X', 'creator_name': None, 'sender_name': 'Z',
        })
        self.assertIn('creator_name', missing)


class TestFingerprint(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_deterministic(self):
        data = {
            "client": "default",
            "templates": {
                "initial": {
                    "subject": "Hello {{name}}",
                    "body": "World",
                    "required": ["name"],
                    "optional": []
                }
            }
        }
        (self.dir / 'default.json').write_text(json.dumps(data))
        reg1 = TemplateRegistry(self.dir)
        reg2 = TemplateRegistry(self.dir)
        self.assertEqual(
            reg1.get('default', 'initial').fingerprint,
            reg2.get('default', 'initial').fingerprint,
        )

    def test_changes_on_edit(self):
        data = {
            "client": "default",
            "templates": {
                "initial": {
                    "subject": "V1 {{name}}",
                    "body": "Body",
                    "required": ["name"],
                    "optional": []
                }
            }
        }
        (self.dir / 'default.json').write_text(json.dumps(data))
        fp1 = TemplateRegistry(self.dir).get('default', 'initial').fingerprint
        data['templates']['initial']['subject'] = 'V2 {{name}}'
        (self.dir / 'default.json').write_text(json.dumps(data))
        fp2 = TemplateRegistry(self.dir).get('default', 'initial').fingerprint
        self.assertNotEqual(fp1, fp2)


class TestListTemplates(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        default = {
            "client": "default",
            "templates": {
                "initial": {"subject": "A", "body": "B", "required": [], "optional": []},
                "followup_1": {"subject": "C", "body": "D", "required": [], "optional": []},
            }
        }
        acme = {
            "client": "acme",
            "templates": {
                "initial": {"subject": "ACME", "body": "B", "required": [], "optional": []},
                "nda": {"subject": "NDA", "body": "X", "required": [], "optional": []},
            }
        }
        (self.dir / 'default.json').write_text(json.dumps(default))
        (self.dir / 'acme.json').write_text(json.dumps(acme))
        self.reg = TemplateRegistry(self.dir)

    def tearDown(self):
        self.tmp.cleanup()

    def test_list_merges_default_and_client(self):
        templates = self.reg.list_templates('acme')
        kinds = [t.kind for t in templates]
        self.assertIn('initial', kinds)
        self.assertIn('followup_1', kinds)  # from default
        self.assertIn('nda', kinds)  # from acme
        # initial should be acme's override
        initial = next(t for t in templates if t.kind == 'initial')
        self.assertEqual(initial.client, 'acme')


if __name__ == '__main__':
    unittest.main()
