"""Tests for ContractManager: lifecycle, NDA gate, nudge counter, PDF fallback."""
import tempfile
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pilot import Pilot
from contracts import ContractManager

TEST_CONFIG = {
    'mode': 'pilot',
    'timezone': 'America/New_York',
    'mailbox': 'test@example.com',
    'approvers': ['admin'],
    'holidays': [],
    'check_hours': [9, 15],
    'followup_business_days': 3,
    'allowed_recipients': ['creator@example.com'],
    'connections': {'gmail': True, 'slack': True},
    'slack_channel': 'C-test',
}


def _make(tmp):
    p = Pilot(str(Path(tmp) / 'test.db'), TEST_CONFIG)
    p.db.execute(
        "INSERT INTO creators(id,name,email,batch) VALUES(?,?,?,?)",
        ('C-001', 'Test Creator', 'creator@example.com', 'test')
    )
    p.db.commit()
    return ContractManager(p)


def _with_verified_nda(cm):
    """Helper: draft, send, sign, verify an NDA."""
    nda = cm.draft('C-001', 'nda')
    cm.send(nda['id'])
    cm.record_signature(nda['id'])
    cm.verify(nda['id'], 'admin')
    return nda['id']


class TestContractLifecycle(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cm = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_nda_full_lifecycle(self):
        c = self.cm.draft('C-001', 'nda')
        self.assertEqual(c['status'], 'draft')
        self.assertEqual(c['kind'], 'nda')
        cid = c['id']

        c = self.cm.send(cid)
        self.assertEqual(c['status'], 'sent')

        c = self.cm.record_view(cid)
        self.assertEqual(c['status'], 'viewed')

        c = self.cm.record_signature(cid)
        self.assertEqual(c['status'], 'signed')

        c = self.cm.verify(cid, 'admin', 'Reviewed signed PDF')
        self.assertEqual(c['status'], 'verified')

    def test_contract_full_lifecycle(self):
        # First get NDA verified
        _with_verified_nda(self.cm)

        c = self.cm.draft('C-001', 'contract', amount=5000, currency='USD',
                          terms={'deliverables': '2 reels'})
        cid = c['id']
        c = self.cm.send(cid)
        self.assertEqual(c['status'], 'sent')
        c = self.cm.record_signature(cid, method='email_return')
        self.assertEqual(c['status'], 'signed')
        c = self.cm.verify(cid, 'admin')
        self.assertEqual(c['status'], 'verified')

    def test_invalid_kind(self):
        with self.assertRaises(ValueError):
            self.cm.draft('C-001', 'invoice')


class TestNDAGate(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cm = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_contract_requires_verified_nda(self):
        c = self.cm.draft('C-001', 'contract', amount=5000)
        with self.assertRaises(ValueError) as ctx:
            self.cm.send(c['id'])
        self.assertIn('NDA', str(ctx.exception))

    def test_signed_but_unverified_nda_insufficient(self):
        nda = self.cm.draft('C-001', 'nda')
        self.cm.send(nda['id'])
        self.cm.record_signature(nda['id'])
        # NDA is signed but not verified
        c = self.cm.draft('C-001', 'contract', amount=5000)
        with self.assertRaises(ValueError):
            self.cm.send(c['id'])

    def test_nda_not_gated(self):
        """NDA itself doesn't require another NDA."""
        nda = self.cm.draft('C-001', 'nda')
        c = self.cm.send(nda['id'])
        self.assertEqual(c['status'], 'sent')


class TestNudge(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cm = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_nudge_sent(self):
        nda = self.cm.draft('C-001', 'nda')
        self.cm.send(nda['id'])
        c = self.cm.nudge(nda['id'])
        self.assertEqual(c['nudge_count'], 1)

    def test_nudge_viewed(self):
        nda = self.cm.draft('C-001', 'nda')
        self.cm.send(nda['id'])
        self.cm.record_view(nda['id'])
        c = self.cm.nudge(nda['id'])
        self.assertEqual(c['nudge_count'], 1)

    def test_max_nudge(self):
        nda = self.cm.draft('C-001', 'nda')
        self.cm.send(nda['id'])
        for _ in range(3):
            self.cm.nudge(nda['id'])
        with self.assertRaises(ValueError):
            self.cm.nudge(nda['id'])

    def test_cannot_nudge_draft(self):
        nda = self.cm.draft('C-001', 'nda')
        with self.assertRaises(ValueError):
            self.cm.nudge(nda['id'])

    def test_cannot_nudge_signed(self):
        nda = self.cm.draft('C-001', 'nda')
        self.cm.send(nda['id'])
        self.cm.record_signature(nda['id'])
        with self.assertRaises(ValueError):
            self.cm.nudge(nda['id'])


class TestExpire(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cm = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_expire_sent(self):
        nda = self.cm.draft('C-001', 'nda')
        self.cm.send(nda['id'])
        c = self.cm.expire(nda['id'], 'No response after 30 days')
        self.assertEqual(c['status'], 'expired')

    def test_cannot_expire_verified(self):
        nda = self.cm.draft('C-001', 'nda')
        self.cm.send(nda['id'])
        self.cm.record_signature(nda['id'])
        self.cm.verify(nda['id'], 'admin')
        with self.assertRaises(ValueError):
            self.cm.expire(nda['id'])


class TestMilestoneIntegration(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cm = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_nda_verified_writes_milestone(self):
        nda = self.cm.draft('C-001', 'nda')
        self.cm.send(nda['id'])
        self.cm.record_signature(nda['id'])
        self.cm.verify(nda['id'], 'admin')
        m = self.cm.p.db.execute(
            "SELECT * FROM milestones WHERE creator='C-001' AND name='nda_signed'"
        ).fetchone()
        self.assertIsNotNone(m)
        self.assertEqual(m['status'], 'verified')

    def test_contract_verified_writes_milestone(self):
        _with_verified_nda(self.cm)
        c = self.cm.draft('C-001', 'contract', amount=5000)
        self.cm.send(c['id'])
        self.cm.record_signature(c['id'])
        self.cm.verify(c['id'], 'admin')
        m = self.cm.p.db.execute(
            "SELECT * FROM milestones WHERE creator='C-001' AND name='contract_signed'"
        ).fetchone()
        self.assertIsNotNone(m)

    def test_lifecycle_query(self):
        _with_verified_nda(self.cm)
        self.cm.draft('C-001', 'contract', amount=5000)
        docs = self.cm.lifecycle('C-001')
        self.assertEqual(len(docs), 2)
        self.assertEqual(docs[0]['kind'], 'nda')
        self.assertEqual(docs[1]['kind'], 'contract')


class TestPDFFallback(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cm = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pdf_returns_none_without_weasyprint(self):
        nda = self.cm.draft('C-001', 'nda', terms={'clause': 'standard'})
        result = self.cm.generate_pdf(nda['id'])
        # weasyprint likely not installed in test env
        # This just verifies the import guard doesn't crash
        self.assertTrue(result is None or isinstance(result, str))

    def test_unknown_creator(self):
        with self.assertRaises(ValueError):
            self.cm.draft('FAKE', 'nda')


if __name__ == '__main__':
    unittest.main()
