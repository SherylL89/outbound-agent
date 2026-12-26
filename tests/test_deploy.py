"""Tests for deploy.py: config validation, DB init, and eval running."""
import json
import tempfile
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from deploy import validate_config, init_db

VALID_CONFIG = {
    "mode": "pilot",
    "timezone": "America/New_York",
    "mailbox": "test@example.com",
    "approvers": ["admin"],
    "holidays": [],
    "check_hours": [9, 15],
    "followup_business_days": 3,
    "allowed_recipients": ["creator@example.com"],
    "connections": {"gmail": True, "slack": True},
    "slack_channel": "C-test",
}


class TestValidateConfig(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, config):
        path = self.dir / 'config.json'
        path.write_text(json.dumps(config))
        return str(path)

    def test_valid_config(self):
        errors = validate_config(self._write(VALID_CONFIG))
        self.assertEqual(errors, [])

    def test_missing_key(self):
        config = dict(VALID_CONFIG)
        del config['mailbox']
        errors = validate_config(self._write(config))
        self.assertTrue(any('mailbox' in e for e in errors))

    def test_wrong_type(self):
        config = dict(VALID_CONFIG)
        config['approvers'] = 'not-a-list'
        errors = validate_config(self._write(config))
        self.assertTrue(any('approvers' in e for e in errors))

    def test_invalid_mode(self):
        config = dict(VALID_CONFIG)
        config['mode'] = 'debug'
        errors = validate_config(self._write(config))
        self.assertTrue(any('mode' in e.lower() for e in errors))

    def test_nonexistent_file(self):
        errors = validate_config('/tmp/nonexistent_config_12345.json')
        self.assertTrue(any('not found' in e for e in errors))

    def test_invalid_json(self):
        path = self.dir / 'bad.json'
        path.write_text('{invalid json}')
        errors = validate_config(str(path))
        self.assertTrue(any('JSON' in e for e in errors))

    def test_connection_not_boolean(self):
        config = dict(VALID_CONFIG)
        config['connections'] = {'gmail': 'yes'}
        errors = validate_config(self._write(config))
        self.assertTrue(any('boolean' in e for e in errors))


class TestInitDB(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.config_path = self.dir / 'config.json'
        self.config_path.write_text(json.dumps(VALID_CONFIG))

    def tearDown(self):
        self.tmp.cleanup()

    def test_creates_all_tables(self):
        db_path = str(self.dir / 'test.db')
        result = init_db(db_path, str(self.config_path))
        # Pilot: creators, events, actions, approvals, milestones, runs, audit
        # Tracker: tracker_records, tracker_reports
        # Negotiator: negotiations, negotiation_rounds
        # Meetings: meetings, meeting_slots
        # Contracts: contracts
        self.assertGreaterEqual(result['count'], 12)
        self.assertIn('creators', result['tables'])
        self.assertIn('negotiations', result['tables'])
        self.assertIn('meetings', result['tables'])
        self.assertIn('contracts', result['tables'])
        self.assertIn('tracker_records', result['tables'])

    def test_idempotent(self):
        db_path = str(self.dir / 'test.db')
        r1 = init_db(db_path, str(self.config_path))
        r2 = init_db(db_path, str(self.config_path))
        self.assertEqual(r1['count'], r2['count'])


if __name__ == '__main__':
    unittest.main()
