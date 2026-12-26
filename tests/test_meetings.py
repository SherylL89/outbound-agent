"""Tests for MeetingTracker: lifecycle, reschedule, invalid transitions."""
import tempfile
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pilot import Pilot
from meetings import MeetingTracker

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

SLOT_1 = '2026-10-15T14:00:00+00:00'
SLOT_2 = '2026-10-16T14:00:00+00:00'
SLOT_3 = '2026-10-17T14:00:00+00:00'


def _make(tmp):
    p = Pilot(str(Path(tmp) / 'test.db'), TEST_CONFIG)
    p.db.execute(
        "INSERT INTO creators(id,name,email,batch) VALUES(?,?,?,?)",
        ('C-001', 'Test Creator', 'creator@example.com', 'test')
    )
    p.db.commit()
    return MeetingTracker(p)


class TestMeetingLifecycle(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mt = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_full_lifecycle(self):
        m = self.mt.propose('C-001', [SLOT_1, SLOT_2])
        self.assertEqual(m['status'], 'proposed')
        mid = m['id']

        m = self.mt.confirm(mid, SLOT_1)
        self.assertEqual(m['status'], 'confirmed')
        self.assertEqual(m['confirmed_slot'], SLOT_1)

        m = self.mt.complete(mid, outcome='Agreed on rate')
        self.assertEqual(m['status'], 'completed')
        self.assertIsNotNone(m['completed_at'])

    def test_propose_no_slots_rejected(self):
        with self.assertRaises(ValueError):
            self.mt.propose('C-001', [])

    def test_propose_invalid_slot_rejected(self):
        with self.assertRaises(ValueError):
            self.mt.propose('C-001', ['not-a-timestamp'])

    def test_confirm_invalid_slot_rejected(self):
        m = self.mt.propose('C-001', [SLOT_1])
        with self.assertRaises(ValueError):
            self.mt.confirm(m['id'], SLOT_2)

    def test_no_show(self):
        m = self.mt.propose('C-001', [SLOT_1])
        self.mt.confirm(m['id'], SLOT_1)
        m = self.mt.no_show(m['id'], actor='creator')
        self.assertEqual(m['status'], 'no_show')

    def test_cancel(self):
        m = self.mt.propose('C-001', [SLOT_1])
        m = self.mt.cancel(m['id'], reason='Schedule conflict')
        self.assertEqual(m['status'], 'cancelled')

    def test_cannot_complete_proposed(self):
        m = self.mt.propose('C-001', [SLOT_1])
        with self.assertRaises(ValueError):
            self.mt.complete(m['id'])

    def test_cannot_cancel_completed(self):
        m = self.mt.propose('C-001', [SLOT_1])
        self.mt.confirm(m['id'], SLOT_1)
        self.mt.complete(m['id'])
        with self.assertRaises(ValueError):
            self.mt.cancel(m['id'])


class TestReschedule(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mt = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_reschedule_proposed(self):
        m = self.mt.propose('C-001', [SLOT_1])
        m = self.mt.reschedule(m['id'], [SLOT_2, SLOT_3])
        self.assertEqual(m['status'], 'proposed')
        self.assertEqual(m['reschedule_count'], 1)

    def test_reschedule_confirmed(self):
        m = self.mt.propose('C-001', [SLOT_1])
        self.mt.confirm(m['id'], SLOT_1)
        m = self.mt.reschedule(m['id'], [SLOT_2])
        self.assertEqual(m['status'], 'proposed')
        self.assertIsNone(m['confirmed_slot'])

    def test_reschedule_after_no_show(self):
        m = self.mt.propose('C-001', [SLOT_1])
        self.mt.confirm(m['id'], SLOT_1)
        self.mt.no_show(m['id'])
        m = self.mt.reschedule(m['id'], [SLOT_2])
        self.assertEqual(m['status'], 'proposed')

    def test_max_reschedule(self):
        m = self.mt.propose('C-001', [SLOT_1])
        mid = m['id']
        for i in range(3):
            self.mt.reschedule(mid, [SLOT_2])
        with self.assertRaises(ValueError):
            self.mt.reschedule(mid, [SLOT_3])

    def test_cannot_reschedule_completed(self):
        m = self.mt.propose('C-001', [SLOT_1])
        self.mt.confirm(m['id'], SLOT_1)
        self.mt.complete(m['id'])
        with self.assertRaises(ValueError):
            self.mt.reschedule(m['id'], [SLOT_2])


class TestMeetingQueries(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mt = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_for_creator(self):
        self.mt.propose('C-001', [SLOT_1])
        self.mt.propose('C-001', [SLOT_2])
        meetings = self.mt.for_creator('C-001')
        self.assertEqual(len(meetings), 2)

    def test_pending(self):
        m1 = self.mt.propose('C-001', [SLOT_1])
        m2 = self.mt.propose('C-001', [SLOT_2])
        self.mt.confirm(m2['id'], SLOT_2)
        pending = self.mt.pending()
        self.assertEqual(len(pending), 2)  # proposed + confirmed

    def test_pending_excludes_completed(self):
        m = self.mt.propose('C-001', [SLOT_1])
        self.mt.confirm(m['id'], SLOT_1)
        self.mt.complete(m['id'])
        self.assertEqual(len(self.mt.pending()), 0)


class TestMilestonIntegration(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mt = _make(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_complete_with_agreed_terms(self):
        m = self.mt.propose('C-001', [SLOT_1])
        self.mt.confirm(m['id'], SLOT_1)
        self.mt.complete(m['id'], pricing_discussed=True,
                         agreed_terms={'rate': 5000, 'currency': 'USD'})
        milestone = self.mt.p.db.execute(
            "SELECT * FROM milestones WHERE creator='C-001' AND name='terms_confirmed'"
        ).fetchone()
        self.assertIsNotNone(milestone)
        self.assertEqual(milestone['status'], 'verified')

    def test_complete_without_terms_no_milestone(self):
        m = self.mt.propose('C-001', [SLOT_1])
        self.mt.confirm(m['id'], SLOT_1)
        self.mt.complete(m['id'], outcome='Just a chat')
        milestone = self.mt.p.db.execute(
            "SELECT * FROM milestones WHERE creator='C-001' AND name='terms_confirmed'"
        ).fetchone()
        self.assertIsNone(milestone)

    def test_unknown_creator(self):
        with self.assertRaises(ValueError):
            self.mt.propose('FAKE', [SLOT_1])


if __name__ == '__main__':
    unittest.main()
