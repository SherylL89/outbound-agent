import json, tempfile, unittest
from pathlib import Path
from pilot import Pilot
NOW = '2026-09-24T14:00:00+00:00'

class ProductionTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.c = json.loads(Path(__file__).with_name('config.json').read_text())
        self.c.update(workflow='production', mode='production', activated_at=NOW, trial_creators=['P1'], allowed_recipients=['creator@example.com'], registered_threads={'P1': {'email': 'creator@example.com', 'thread_id': 'thread1', 'message_ids': ['old1'], 'reply_subject': 'Re: Reconnecting'}})
        self.p = Pilot(Path(self.tmp.name) / 'db', self.c)
        self.owner = list(self.c['owners'])[0]
        with self.p.tx():
            self.p.db.execute('INSERT INTO creators(id,name,email,batch,owner,gmail_thread) VALUES(?,?,?,?,?,?)', ('P1', 'Creator', 'creator@example.com', 'production', self.owner, 'thread1'))
        self.payload = {'from': self.c['mailbox'], 'to': 'creator@example.com', 'subject': 'Re: Reconnecting', 'body': 'Hello', 'reply_message_id': 'old1'}

    def tearDown(self):
        self.p.db.close()
        self.tmp.cleanup()

    def action(self):
        a = self.p.propose('P1', 'initial', self.payload, NOW)
        self.p.publish(a['id'], '100')
        return a

    def approve(self, a):

        def event(ts, cmd):
            return {'id': ts, 'actor': self.owner, 'channel': self.c['slack_channel'], 'thread_ts': '100', 'at': NOW, 'text': f"{cmd} {a['id']} v1 {a['hash'][:12]}"}
        self.p.owner_review(a['id'], event('101', 'APPROVE'))
        self.p.publish_final(a['id'], '102')
        self.p.confirm(a['id'], event('103', 'CONFIRM'))

    def inbound(self, **kw):
        e = dict(id='new', thread_id='thread1', subject='Re: Reconnecting', received_at=NOW, **{'from': 'creator@example.com'}, labels=['interested'], confidence=1, evidence='Interested')
        e.update(kw)
        return self.p.ingest(e)

    def test_opt_out_invalidates_approved_message_and_blocks_dispatch(self):
        from eval_runner import _default_classifier
        action = self.action()
        self.approve(action)
        reply = "The rate was fine, but please remove me from your contact list."
        label = _default_classifier(reply)
        self.assertEqual(label, 'unsubscribe')
        self.inbound(labels=[label], evidence=reply)
        self.assertEqual(self.p.creator('P1')['stage'], 'closed')
        self.assertEqual(self.p.action(action['id'])['status'], 'stale')
        with self.assertRaisesRegex(ValueError, 'Dispatch disabled'):
            self.p.claim(action['id'], self.c['mailbox'], NOW, NOW)

    def test_explicit_cc_sends_and_reply_maps_to_same_creator(self):
        self.c['registered_threads']['P1']['authorized_cc'] = ['manager@example.com']
        self.payload['cc'] = 'manager@example.com'
        a = self.action()
        self.approve(a)
        self.assertEqual(self.p.claim(a['id'], self.c['mailbox'], NOW, NOW)['payload']['cc'], 'manager@example.com')
        result = self.inbound(**{'from': 'Manager@Example.com'})
        self.assertEqual(result['creator'], 'P1')
        self.assertTrue(result['paused'])

    def test_cc_permission_is_scoped_and_bcc_remains_blocked(self):
        self.c['registered_threads']['P1']['authorized_cc'] = ['manager@example.com']
        for field, value in [('cc', 'stranger@example.com'), ('cc', 'manager@example.com, stranger@example.com'), ('bcc', 'manager@example.com')]:
            self.payload.pop('cc', None)
            self.payload.pop('bcc', None)
            self.payload[field] = value
            with self.assertRaises(ValueError):
                self.action()

    def test_registered_historical_thread_reply_stops_current_sequence(self):
        self.c['registered_threads']['P1']['additional_monitor_thread_ids'] = ['historical-thread']
        a = self.action()
        self.approve(a)
        self.assertTrue(self.inbound(thread_id='historical-thread')['paused'])
        self.assertEqual(self.p.action(a['id'])['status'], 'stale')
        self.assertEqual(self.p.creator('P1')['stage'], 'reply_received')
        self.assertIn('ignored', self.inbound(id='other', thread_id='unknown-thread'))

    def test_non_campaign_reply_pauses_and_invalidates(self):
        a = self.action()
        self.approve(a)
        self.inbound()
        self.assertEqual(self.p.action(a['id'])['status'], 'stale')
        self.assertEqual(self.p.creator('P1')['paused'], 1)

    def test_wrong_thread_and_sender_ignored(self):
        self.assertIn('ignored', self.inbound(thread_id='other'))
        self.assertIn('ignored', self.inbound(**{'from': 'other@example.com'}))

    def test_wrong_reply_target_rejected(self):
        self.payload['reply_message_id'] = 'foreign'
        with self.assertRaises(ValueError):
            self.action()

    def test_automatic_authorization_disabled(self):
        a = self.action()
        with self.assertRaises(ValueError):
            self.p.authorize_sequence(a['id'])

    def test_confirmation_required(self):
        a = self.action()
        with self.assertRaises(ValueError):
            self.p.claim(a['id'], self.c['mailbox'], NOW, NOW)

    def test_send_schedule_and_duplicate(self):
        a = self.action()
        self.approve(a)
        x = self.p.claim(a['id'], self.c['mailbox'], NOW, NOW)
        self.p.commit(a['id'], x['claim_token'], 'sent1', 'thread1', NOW)
        self.assertTrue(self.p.creator('P1')['next_due'].startswith('2026-09-29'))
        with self.assertRaises(ValueError):
            self.p.claim(a['id'], self.c['mailbox'], NOW, NOW)

    def test_unreleased_or_paused_blocked(self):
        a = self.action()
        self.approve(a)
        self.c['trial_creators'] = []
        with self.assertRaises(ValueError):
            self.p.claim(a['id'], self.c['mailbox'], NOW, NOW)
        self.c['trial_creators'] = ['P1']
        self.c['mode'] = 'paused'
        with self.assertRaises(ValueError):
            self.p.claim(a['id'], self.c['mailbox'], NOW, NOW)

    def test_temporary_owner_coverage(self):
        self.c['owner_coverage'] = {self.owner: {'user': self.c['escalation_user'], 'starts_at': '2026-09-23T00:00:00Z', 'ends_at': '2026-09-28T00:00:00-04:00'}}
        c = self.p.creator('P1')
        self.assertEqual(self.p.review_owner(c, NOW), self.c['escalation_user'])
        self.assertEqual(self.p.review_owner(c, '2026-09-28T04:00:00Z'), self.owner)
        a = self.action()
        self.p.owner_review(a['id'], {'id': '101', 'actor': self.c['escalation_user'], 'channel': self.c['slack_channel'], 'thread_ts': '100', 'at': NOW, 'text': f"APPROVE {a['id']} v1 {a['hash'][:12]}"})
        self.assertEqual(self.p.action(a['id'])['status'], 'reviewed')

    def test_extended_sending_hours(self):
        self.c['send_hours'] = {'start': 9, 'end': 20}
        a = self.action()
        self.approve(a)
        for when in ['2026-09-24T12:59:00+00:00', '2026-09-25T00:00:00+00:00', '2026-09-26T23:00:00+00:00']:
            with self.assertRaises(ValueError):
                self.p.claim(a['id'], self.c['mailbox'], when, when)
        when = '2026-09-24T23:59:00+00:00'
        self.assertEqual(self.p.claim(a['id'], self.c['mailbox'], when, when)['action'], a['id'])

    def test_wrong_receipt_thread_rejected(self):
        a = self.action()
        self.approve(a)
        x = self.p.claim(a['id'], self.c['mailbox'], NOW, NOW)
        with self.assertRaises(ValueError):
            self.p.commit(a['id'], x['claim_token'], 'sent1', 'wrong', NOW)

    def test_explicit_new_thread_binds_on_commit_and_tracks_reply(self):
        self.c['registered_threads']['P1'].update(thread_id=None, message_ids=[], new_thread_authorized=True)
        with self.p.tx():
            self.p.db.execute("UPDATE creators SET gmail_thread=NULL WHERE id='P1'")
        self.payload.pop('reply_message_id')
        a = self.action()
        self.approve(a)
        x = self.p.claim(a['id'], self.c['mailbox'], NOW, NOW)
        self.p.commit(a['id'], x['claim_token'], 'sent-new', 'new-thread', NOW)
        self.assertEqual(self.p.creator('P1')['gmail_thread'], 'new-thread')
        self.assertTrue(self.inbound(thread_id='new-thread')['paused'])

    def test_new_thread_permission_does_not_allow_foreign_reply(self):
        self.c['registered_threads']['P1'].update(thread_id=None, new_thread_authorized=True)
        with self.p.tx():
            self.p.db.execute("UPDATE creators SET gmail_thread=NULL WHERE id='P1'")
        with self.assertRaises(ValueError):
            self.action()
if __name__ == '__main__':
    unittest.main()
