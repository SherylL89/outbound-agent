import unittest
import test_production

class SingleConfirmationTests(test_production.ProductionTests):

    def setUp(self):
        super().setUp()
        self.c['approval_flow'] = 'single_confirmation'
        self.c['send_hours'] = {'start': 9, 'end': 22}

    def approve(self, a):
        self.p.confirm(a['id'], self.event(a))

    def event(self, a, **changes):
        e = {'id': '103', 'actor': self.owner, 'channel': self.c['slack_channel'], 'thread_ts': '100', 'at': test_production.NOW, 'text': f"CONFIRM {a['id']} v{a['version']} {a['hash'][:12]}"}
        e.update(changes)
        return e

    def test_one_confirmation_claims(self):
        a = self.action()
        self.approve(a)
        self.assertEqual(self.p.claim(a['id'], self.c['mailbox'], test_production.NOW, test_production.NOW)['action'], a['id'])

    def test_temporary_owner_coverage(self):
        self.c['owner_coverage'] = {self.owner: {'user': self.c['escalation_user'], 'starts_at': '2026-09-23T00:00:00Z', 'ends_at': '2026-09-28T00:00:00-04:00'}}
        a = self.action()
        with self.assertRaises(ValueError):
            self.p.confirm(a['id'], self.event(a))
        self.p.confirm(a['id'], self.event(a, actor=self.c['escalation_user']))
        self.assertEqual(self.p.claim(a['id'], self.c['mailbox'], test_production.NOW, test_production.NOW)['action'], a['id'])

    def test_approve_alias_and_admin(self):
        a = self.action()
        self.p.approve(a['id'], self.event(a, actor=self.c['escalation_user'], text=f"APPROVE {a['id']} v1 {a['hash'][:12]}"))
        self.assertEqual(self.p.action(a['id'])['status'], 'approved')

    def test_other_owner_and_stale_version_rejected(self):
        a = self.action()
        for changes in ({'actor': 'unrelated'}, {'text': 'CONFIRM old'}, {'id': '99'}, {'thread_ts': 'wrong'}, {'bot': True}):
            with self.assertRaises(ValueError):
                self.p.confirm(a['id'], self.event(a, **changes))

    def test_edit_requires_display_and_fresh_confirmation(self):
        a = self.action()
        self.approve(a)
        b = self.p.edit(a['id'], dict(self.payload, body='Changed terms'))
        with self.assertRaises(ValueError):
            self.p.confirm(b['id'], self.event(b, id='104'))
        self.p.publish(b['id'], '105')
        self.p.confirm(b['id'], self.event(b, id='106'))
        self.assertEqual(self.p.action(b['id'])['status'], 'approved')

    def test_admin_suggestions_require_confirmation_of_revised_copy(self):
        a = self.action()
        b = self.p.revise_from_owner(a['id'], self.event(a, actor=self.c['escalation_user'], text='Change the terms'), dict(self.payload, body='Revised terms'), 'suggestions')
        with self.assertRaises(ValueError):
            self.p.confirm(b['id'], self.event(b, id='104'))
        self.p.publish_final(b['id'], '105')
        self.p.confirm(b['id'], self.event(b, id='106'))
        self.assertEqual(self.p.claim(b['id'], self.c['mailbox'], test_production.NOW, test_production.NOW)['payload']['body'], 'Revised terms')

    def test_late_sending_and_cutoff_across_dst(self):
        a = self.action()
        self.approve(a)
        for at in ('2026-10-29T02:00:00Z', '2026-11-04T03:00:00Z'):
            with self.assertRaises(ValueError):
                self.p.claim(a['id'], self.c['mailbox'], at, at)
        at = '2026-11-04T02:59:00Z'
        self.assertEqual(self.p.claim(a['id'], self.c['mailbox'], at, at)['action'], a['id'])
if __name__ == '__main__':
    unittest.main()
