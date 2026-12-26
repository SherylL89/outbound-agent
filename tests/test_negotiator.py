"""Tests for Negotiator: lifecycle, auto-escalation, duplicate prevention."""
import tempfile
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pilot import Pilot
from negotiator import Negotiator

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
    """Create Pilot + Negotiator with a seeded creator."""
    p = Pilot(str(Path(tmp) / 'test.db'), TEST_CONFIG)
    p.db.execute(
        "INSERT INTO creators(id,name,email,batch) VALUES(?,?,?,?)",
        ('C-001', 'Test Creator', 'creator@example.com', 'test')
    )
    p.db.commit()
    return Negotiator(p)


class TestNegotiatorLifecycle(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.neg = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_full_lifecycle(self):
        # Open
        n = self.neg.open('C-001', budget_limit=5000)
        self.assertEqual(n['status'], 'open')
        nid = n['id']

        # Record quote
        n = self.neg.record_quote(nid, 6000, 'USD', 'creator')
        self.assertEqual(n['status'], 'quote_received')

        # Send counter
        n = self.neg.send_counter(nid, 4500, 'USD', 'admin')
        self.assertEqual(n['status'], 'counter_sent')

        # Record revised quote
        n = self.neg.record_revised(nid, 5000, 'USD', 'creator')
        self.assertEqual(n['status'], 'agreed')  # Exactly at budget

        # Check rounds: quote + counter + revised (agreed is a status, not a separate round)
        status = self.neg.status(nid)
        self.assertEqual(len(status['rounds']), 3)

    def test_auto_agree_within_budget(self):
        n = self.neg.open('C-001', budget_limit=5000, auto_approve_pct=1.0)
        nid = n['id']
        n = self.neg.record_quote(nid, 4500, 'USD', 'creator')
        self.assertEqual(n['status'], 'agreed')

    def test_auto_escalate_over_budget(self):
        n = self.neg.open('C-001', budget_limit=5000, escalation_pct=2.0)
        nid = n['id']
        n = self.neg.record_quote(nid, 11000, 'USD', 'creator')
        self.assertEqual(n['status'], 'escalated')

    def test_manual_agree(self):
        n = self.neg.open('C-001', budget_limit=5000)
        nid = n['id']
        self.neg.record_quote(nid, 6000, 'USD', 'creator')
        n = self.neg.agree(nid, 'admin', 'Approved after discussion')
        self.assertEqual(n['status'], 'agreed')

    def test_manual_escalate(self):
        n = self.neg.open('C-001', budget_limit=5000)
        nid = n['id']
        n = self.neg.escalate(nid, 'admin', 'Needs VP approval')
        self.assertEqual(n['status'], 'escalated')

    def test_close(self):
        n = self.neg.open('C-001', budget_limit=5000)
        nid = n['id']
        n = self.neg.close(nid, 'admin', 'No agreement reached')
        self.assertEqual(n['status'], 'closed')


class TestNegotiatorGuardrails(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.neg = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_duplicate_open_rejected(self):
        self.neg.open('C-001', budget_limit=5000)
        with self.assertRaises(ValueError):
            self.neg.open('C-001', budget_limit=3000)

    def test_quote_on_closed_rejected(self):
        n = self.neg.open('C-001', budget_limit=5000)
        self.neg.close(n['id'], 'admin')
        with self.assertRaises(ValueError):
            self.neg.record_quote(n['id'], 3000, 'USD', 'creator')

    def test_counter_requires_quote(self):
        n = self.neg.open('C-001', budget_limit=5000)
        with self.assertRaises(ValueError):
            self.neg.send_counter(n['id'], 4000, 'USD', 'admin')

    def test_cross_currency_no_auto(self):
        n = self.neg.open('C-001', budget_limit=5000, budget_currency='USD')
        nid = n['id']
        n = self.neg.record_quote(nid, 3000, 'EUR', 'creator')
        self.assertEqual(n['status'], 'quote_received')  # Not auto-decided

    def test_cannot_agree_already_agreed(self):
        n = self.neg.open('C-001', budget_limit=5000)
        nid = n['id']
        self.neg.record_quote(nid, 4000, 'USD', 'creator')  # auto-agrees
        with self.assertRaises(ValueError):
            self.neg.agree(nid, 'admin')

    def test_active_for_creator(self):
        n = self.neg.open('C-001', budget_limit=5000)
        active = self.neg.active_for_creator('C-001')
        self.assertIsNotNone(active)
        self.assertEqual(active['id'], n['id'])

    def test_no_active_after_close(self):
        n = self.neg.open('C-001', budget_limit=5000)
        self.neg.close(n['id'], 'admin')
        self.assertIsNone(self.neg.active_for_creator('C-001'))

    def test_unknown_creator(self):
        with self.assertRaises(ValueError):
            self.neg.open('FAKE', budget_limit=5000)


class TestMilestoneIntegration(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.neg = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_agreed_writes_milestone(self):
        n = self.neg.open('C-001', budget_limit=5000)
        nid = n['id']
        self.neg.record_quote(nid, 4000, 'USD', 'creator')  # auto-agrees
        milestone = self.neg.p.db.execute(
            "SELECT * FROM milestones WHERE creator='C-001' AND name='terms_confirmed'"
        ).fetchone()
        self.assertIsNotNone(milestone)
        self.assertEqual(milestone['status'], 'verified')

    def test_manual_agree_writes_milestone(self):
        n = self.neg.open('C-001', budget_limit=5000)
        nid = n['id']
        self.neg.record_quote(nid, 7000, 'USD', 'creator')
        self.neg.agree(nid, 'admin', 'Approved')
        milestone = self.neg.p.db.execute(
            "SELECT * FROM milestones WHERE creator='C-001' AND name='terms_confirmed'"
        ).fetchone()
        self.assertIsNotNone(milestone)


if __name__ == '__main__':
    unittest.main()
