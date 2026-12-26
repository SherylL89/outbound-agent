from dataclasses import replace
import unittest

from demo import NOW, example, simulate_review
from workflow import claim_reply, jobs_at, owner_for_reply


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.db, action = example()
        self.addCleanup(self.db.db.close)
        self.key = action["id"]
        self.check = simulate_review(self.db, action)

    def test_reconciliation_required(self):
        for change in (dict(sent_clear=False), dict(documents_ready=False),
                       dict(sent_checked_at="2026-11-11T19:57:59Z"),
                       dict(thread="other"), dict(latest_inbound_id="new")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                claim_reply(self.db, self.key, replace(self.check, **change), NOW)
        self.assertEqual(self.db.action(self.key)["status"], "approved")

    def test_shutdown_blocks_approved_reply(self):
        self.db.config["automation_shutdown"] = {"status": "cancelled"}
        with self.assertRaises(ValueError):
            claim_reply(self.db, self.key, self.check, NOW)

    def test_uncertain_requires_matching_receipt(self):
        claim = claim_reply(self.db, self.key, self.check, NOW)
        self.db.uncertain(self.key)
        with self.assertRaises(ValueError):
            claim_reply(self.db, self.key, self.check, NOW)
        self.db.commit(self.key, claim["claim_token"], "out-1", "conversation", NOW)
        self.assertEqual(self.db.action(self.key)["status"], "sent")

    def test_no_promotion_for_automatic_reply(self):
        self.assertEqual(owner_for_reply("automatic", ["a", "b"], 1), (None, 1))
        self.assertEqual(owner_for_reply("substantive", ["a", "b", "b"], 2), ("b", 3))

    def test_routing(self):
        for time in ("2026-07-07T00:00:00Z", "2026-11-10T01:00:00Z"):
            self.assertEqual(jobs_at(time), ("slack",))
        self.assertIn("weekly_report", jobs_at("2026-11-09T20:00:00Z"))
        self.assertNotIn("weekly_report", jobs_at("2026-11-13T20:00:00Z"))
        self.assertEqual(jobs_at("2026-11-14T20:00:00Z"), ())
