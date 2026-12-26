import json, tempfile, unittest
from pathlib import Path
from pilot import Pilot, ROOT
from tracker import Tracker
AT = '2026-09-21T20:00:00Z'

class TrackerTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = Pilot(str(Path(self.tmp.name) / 'test.db'), json.loads((ROOT / 'tests' / 'config.json').read_text()))
        self.p.seed()
        self.t = Tracker(self.p)

    def tearDown(self):
        self.p.db.close()
        self.tmp.cleanup()

    def put(self, kind, rows, at=AT):
        return self.t.import_rows(kind, rows, 'test source', at, True)

    def test_upsert_and_blank_preserve_zero(self):
        r = {'profile_id': 'ig1', 'creator_id': 'TEST-1', 'platform': 'Instagram', 'followers': 123}
        self.put('profiles', [r])
        self.put('profiles', [dict(r, followers='')])
        self.assertEqual(self.t.rows('profiles')[0]['followers'], 123)
        self.put('profiles', [dict(r, followers=0)])
        self.assertEqual(self.t.rows('profiles')[0]['followers'], 0)

    def test_older_import_rejected(self):
        r = {'creator_id': 'TEST-1', 'region': 'US'}
        self.put('creator_data', [r])
        with self.assertRaises(ValueError):
            self.put('creator_data', [r], '2026-09-20T20:00:00Z')

    def test_duplicate_ids_atomic(self):
        r = {'creator_id': 'TEST-1'}
        with self.assertRaises(ValueError):
            self.put('creator_data', [r, r])
        self.assertEqual(self.t.rows('creator_data'), [])

    def test_unknown_creator_and_protected_fields(self):
        with self.assertRaises(ValueError):
            self.put('creator_data', [{'creator_id': 'real-1'}])
        with self.assertRaises(ValueError):
            self.put('creator_data', [{'creator_id': 'TEST-1', 'stage': 'approved'}])

    def test_shipping_only_launch(self):
        with self.assertRaises(ValueError):
            self.put('shipments', [{'shipment_id': 's', 'creator_id': 'TEST-1', 'video': 'prelaunch'}])

    def test_receipt_gate(self):
        r = {'shipment_id': 's', 'creator_id': 'TEST-1', 'video': 'launch', 'tracking_number': '001234', 'receipt_status': 'reported_received'}
        with self.assertRaises(ValueError):
            self.put('shipments', [r])
        self.p.assign_owner('TEST-1', 'reviewer-a')
        self.p.verify('TEST-1', 'campaign', 'contract_signed', 'reviewer-a', 'test evidence')
        self.put('shipments', [r])
        self.assertEqual(self.t.rows('shipments')[0]['tracking_number'], '001234')

    def test_client_export_excludes_internal_cost_and_tests(self):
        self.t.seed_pilot()
        r = self.t.rows('packages')[0]
        self.put('packages', [dict(r, internal_price=9999)], '2099-01-01T00:00:00Z')
        self.assertEqual(self.t.client_rows(), [])
        self.assertNotIn('9999', json.dumps(self.t.client_rows(True)))

    def test_multiple_platforms_package_price_once(self):
        self.put('packages', [{'package_id': 'p', 'creator_id': 'TEST-1', 'client_price': 2000}])
        self.put('placements', [{'placement_id': x, 'creator_id': 'TEST-1', 'package_id': 'p', 'video': 'launch', 'platform': x} for x in ['Instagram', 'TikTok']])
        rows = self.t.client_rows(True)
        self.assertEqual(sum((r[13] or 0 for r in rows)), 2000)

    def test_configured_buffer_tracks_price_changes_and_missing_values(self):
        self.p.config['client_price_multiplier'] = 1.05
        self.put('packages', [{'package_id': 'p', 'creator_id': 'TEST-1', 'internal_price': 100.1, 'internal_currency': 'USD', 'paid_usage': '30 days included'}])
        r = self.t.rows('packages')[0]
        self.assertEqual(r['client_price'], 105.11)
        self.assertEqual(r['client_currency'], 'USD')
        self.put('packages', [{'package_id': 'p', 'creator_id': 'TEST-1', 'internal_price': 0}])
        self.assertEqual(self.t.rows('packages')[0]['client_price'], 0)
        self.put('packages', [{'package_id': 'q', 'creator_id': 'TEST-2'}])
        self.assertIsNone(self.t.rows('packages')[1]['client_price'])
        self.p.assign_owner('TEST-1', 'reviewer-a')
        table = self.t.internal_tables()['Packages']
        self.assertEqual(table['headers'][3], 'Owner')
        self.assertEqual(table['rows'][0][3], 'Reviewer A')
        self.assertEqual(table['rows'][0][5], '30 days included')
        self.put('placements', [{'placement_id': 'x', 'creator_id': 'TEST-1', 'package_id': 'p', 'video': 'launch'}])
        self.assertEqual(self.t.client_rows(True)[0][13], 0)

    def test_dry_run(self):
        self.t.import_rows('creator_data', [{'creator_id': 'TEST-1', 'region': 'US'}], 'test', AT)
        self.assertEqual(self.t.rows('creator_data'), [])

    def test_summary_unique_and_conservative(self):
        self.t.seed_pilot()
        self.p.assign_owner('TEST-1', 'reviewer-a')
        self.p.verify('TEST-1', 'campaign', 'contract_signed', 'reviewer-a', 'test evidence')
        self.p.db.execute("UPDATE creators SET roster=1 WHERE id='TEST-1'")
        self.p.db.commit()
        self.assertEqual(self.t.client_summary(True)['creators'][0][2], 'NDA / 合同签署')
        self.p.verify('TEST-1', 'campaign', 'nda_signed', 'reviewer-a', 'test evidence')
        self.p.verify('TEST-1', 'prelaunch', 'script_approved', 'reviewer-a', 'test evidence')
        q = self.t.client_summary(True)
        self.assertEqual(q['total'], 3)
        self.assertEqual(sum((n for _, n in q['stages'])), 3)
        self.assertEqual(q['creators'][0][2], 'Concept 阶段')
        self.assertEqual(self.t.client_summary()['total'], 0)

    def test_summary_client_issues_explicit_only(self):
        r = {'issue_id': 'i', 'creator_id': 'TEST-1', 'kind': 'risk', 'status': 'open', 'client_ready': 'no', 'discussion': 'Late'}
        self.put('client_issues', [r])
        self.assertEqual(self.t.client_summary(True)['issues'], [])
        r.update(client_ready='yes', recommendation='Agree revised date', decision_needed='Confirm date', due_date='2026-09-25')
        self.put('client_issues', [r])
        self.assertEqual(len(self.t.client_summary(True)['issues']), 1)
        self.put('client_issues', [dict(r, status='resolved')])
        self.assertEqual(self.t.client_summary(True)['issues'], [])
if __name__ == '__main__':
    unittest.main()
