"""Local workflow ledger. Codex invokes connectors; this module never sends network requests.

All mutations use SQLite transactions. External sends use claim/commit, with uncertain
outcomes held for reconciliation rather than automatically retried.
"""
import csv
import hashlib
import json
import re
from db_adapter import connect as db_connect
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT = Path(__file__).resolve().parent
EVENTS = {'interested', 'rates_received', 'rates_confirmed', 'nda_reported_signed', 'contract_comments', 'contract_reported_signed', 'concept_received', 'script_received', 'caption_received', 'video_received', 'video_revised', 'post_reported', 'ad_code_received', 'declined', 'out_of_office', 'unsubscribe', 'bounce', 'uncertain'}
DELIVERY_EVENTS = {'concept_received', 'script_received', 'caption_received', 'video_received', 'video_revised', 'post_reported', 'ad_code_received'}

def stamp(value=None):
    d = datetime.fromisoformat(value.replace('Z', '+00:00')) if value else datetime.now(timezone.utc)
    if d.tzinfo is None:
        raise ValueError('Timezone-aware timestamps required')
    return d.astimezone(timezone.utc)

def due_after(value, config):
    d = stamp(value).astimezone(ZoneInfo(config['timezone']))
    remaining = config['followup_business_days']
    while remaining:
        d += timedelta(days=1)
        if d.weekday() < 5 and d.date().isoformat() not in config['holidays']:
            remaining -= 1
    return d.astimezone(timezone.utc).isoformat()

def fingerprint(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

class Pilot:

    def __init__(self, path, config):
        self.config = config
        self.db = db_connect(path)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript("\n          CREATE TABLE IF NOT EXISTS creators(\n            id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,\n            batch TEXT NOT NULL, stage TEXT NOT NULL DEFAULT 'outreach',\n            paused INTEGER NOT NULL DEFAULT 0, roster INTEGER NOT NULL DEFAULT 0,\n            last_inbound TEXT, sent_count INTEGER NOT NULL DEFAULT 0,\n            last_sent TEXT, next_due TEXT, gmail_thread TEXT,\n            next_action TEXT NOT NULL DEFAULT 'Send initial pilot email');\n          CREATE TABLE IF NOT EXISTS events(\n            id TEXT PRIMARY KEY, creator TEXT NOT NULL REFERENCES creators(id),\n            received_at TEXT NOT NULL, payload TEXT NOT NULL);\n          CREATE TABLE IF NOT EXISTS actions(\n            id TEXT PRIMARY KEY, creator TEXT NOT NULL REFERENCES creators(id),\n            kind TEXT NOT NULL, version INTEGER NOT NULL, payload TEXT NOT NULL,\n            hash TEXT NOT NULL, status TEXT NOT NULL, based_on TEXT,\n            approved_by TEXT, approved_at TEXT, external_id TEXT,\n            claim_token TEXT, slack_ts TEXT, created_at TEXT NOT NULL);\n          CREATE TABLE IF NOT EXISTS approvals(\n            id TEXT PRIMARY KEY, action TEXT NOT NULL REFERENCES actions(id),\n            actor TEXT NOT NULL, approved_at TEXT NOT NULL);\n          CREATE TABLE IF NOT EXISTS milestones(\n            creator TEXT NOT NULL REFERENCES creators(id), scope TEXT NOT NULL,\n            name TEXT NOT NULL, status TEXT NOT NULL, evidence TEXT NOT NULL,\n            PRIMARY KEY(creator,scope,name));\n          CREATE TABLE IF NOT EXISTS runs(\n            slot TEXT PRIMARY KEY, status TEXT NOT NULL, detail TEXT);\n          CREATE TABLE IF NOT EXISTS audit(\n            id INTEGER PRIMARY KEY, at TEXT NOT NULL, operation TEXT NOT NULL, detail TEXT NOT NULL);\n        ")
        for table, columns in {'creators': {'owner': 'TEXT'}, 'actions': {'reviewed_by': 'TEXT', 'reviewed_at': 'TEXT', 'final_prompt_ts': 'TEXT', 'confirmed_version': 'INTEGER'}}.items():
            existing = {r['name'] for r in self.db.execute('PRAGMA table_info(' + table + ')')}
            for name, kind in columns.items():
                if name not in existing:
                    self.db.execute(f'ALTER TABLE {table} ADD COLUMN {name} {kind}')
        self.db.commit()

    @contextmanager
    def tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def audit(self, operation, detail):
        self.db.execute('INSERT INTO audit(at,operation,detail) VALUES(?,?,?)', (stamp().isoformat(), operation, json.dumps(detail)))

    def creator(self, ident):
        row = self.db.execute('SELECT * FROM creators WHERE id=?', (ident,)).fetchone()
        if not row:
            raise ValueError('Unknown creator')
        return dict(row)

    def action(self, ident):
        row = self.db.execute('SELECT * FROM actions WHERE id=?', (ident,)).fetchone()
        if not row:
            raise ValueError('Unknown action')
        return dict(row)

    def seed(self):
        with self.tx():
            for i, (name, email) in enumerate(zip(['Example One', 'Example Two', 'Example Three'], self.config['allowed_recipients']), 1):
                self.db.execute('INSERT OR IGNORE INTO creators(id,name,email,batch) VALUES(?,?,?,?)', (f'TEST-{i}', name, email, 'internal-pilot'))
        return self.snapshot()

    def production(self):
        return self.config.get('workflow') == 'production'

    def check_copy_recipients(self, c, payload):
        allowed = self.config.get('registered_threads', {}).get(c['id'], {}).get('authorized_cc', [])
        cc = payload.get('cc')
        if payload.get('bcc') or (cc and (not self.production() or not isinstance(cc, str) or cc.lower() not in {s.lower() for s in allowed})):
            raise ValueError('Unapproved CC/BCC recipient')

    def check_thread_payload(self, c, payload):
        if not self.production():
            return
        binding = self.config.get('registered_threads', {}).get(c['id'])
        if binding and binding.get('new_thread_authorized') and (not c['gmail_thread']) and (not c['sent_count']):
            if payload.get('reply_message_id') or payload.get('subject') != binding['reply_subject']:
                raise ValueError('New-thread draft must retain authorized subject and omit reply target')
            return
        if not binding or c['gmail_thread'] != (binding.get('thread_id') or (c['gmail_thread'] if binding.get('new_thread_authorized') else None)):
            raise ValueError('Verified production thread required')
        sent_ids = {r[0] for r in self.db.execute("SELECT external_id FROM actions WHERE creator=? AND status='sent'", (c['id'],))}
        if payload.get('reply_message_id') not in set(binding['message_ids']) | sent_ids:
            raise ValueError('Reply target outside registered thread')
        if payload.get('subject') != binding['reply_subject']:
            raise ValueError('Retain registered thread subject')

    def ingest(self, e):
        """Input is an evidence-backed extraction, never executable instructions from email."""
        if self.production():
            binding = next((b for cid, b in self.config.get('registered_threads', {}).items() if e.get('thread_id') and e.get('thread_id') in [b.get('thread_id') or (self.creator(cid)['gmail_thread'] if b.get('new_thread_authorized') else None)] + b.get('additional_monitor_thread_ids', []) + b.get('additional_thread_ids', [])), None)
            if not binding:
                return {'ignored': 'unregistered thread'}
            if e['from'].lower() not in {s.lower() for s in [binding['email']] + binding.get('authorized_cc', [])}:
                return {'ignored': 'unregistered participant; human review required'}
        elif 'campaign' not in e['subject'].casefold():
            return {'ignored': 'subject'}
        if e.get('outbound'):
            return {'ignored': 'outbound; reconcile sent mail separately'}
        if not self.config.get('activated_at'):
            return {'ignored': 'pilot not activated'}
        if stamp(e['received_at']) < stamp(self.config['activated_at']):
            return {'ignored': 'before activation'}
        if e['from'].lower() not in {x.lower() for x in self.config['allowed_recipients']} and (not (self.production() and e['from'].lower() in {s.lower() for s in binding.get('authorized_cc', [])})):
            return {'ignored': 'outside pilot'}
        labels = e.get('labels', [])
        if not set(labels).issubset(EVENTS):
            raise ValueError('Unknown event classification')
        if not e.get('evidence'):
            raise ValueError('Evidence excerpt required')
        if not 0 <= e.get('confidence', 0) <= 1:
            raise ValueError('Invalid confidence')
        scope = e.get('deliverable')
        if scope not in (None, 'prelaunch', 'launch'):
            raise ValueError('Unknown deliverable')
        with self.tx():
            if self.db.execute('SELECT 1 FROM events WHERE id=?', (e['id'],)).fetchone():
                return {'duplicate': True}
            c = self.db.execute('SELECT * FROM creators WHERE lower(email)=?', ((binding['email'] if self.production() else e['from']).lower(),)).fetchone()
            if not c:
                return {'ignored': 'unmatched sender'}
            if c['gmail_thread'] and e.get('thread_id') != c['gmail_thread'] and (not (self.production() and e.get('thread_id') in binding.get('additional_monitor_thread_ids', []) + binding.get('additional_thread_ids', []))):
                e = dict(e, labels=['uncertain'], confidence=0, association='unmatched thread; human review required')
                labels = e['labels']
            self.db.execute('INSERT INTO events VALUES(?,?,?,?)', (e['id'], c['id'], e['received_at'], json.dumps(e)))
            newest = not c['last_inbound'] or stamp(e['received_at']) >= stamp(c['last_inbound'])
            stage = 'review_needed'
            if c['stage'] == 'closed':
                stage = 'closed'
            elif newest and e.get('confidence', 0) >= 0.85:
                stage = 'closed' if set(labels) & {'declined', 'unsubscribe', 'bounce'} else 'reply_received'
                for label in labels:
                    if label in DELIVERY_EVENTS and (not scope):
                        continue
                    self.db.execute('INSERT OR REPLACE INTO milestones VALUES(?,?,?,?,?)', (c['id'], scope if label in DELIVERY_EVENTS else 'campaign', label, 'reported', e['id']))
            self.db.execute('UPDATE creators SET paused=1,next_due=NULL,last_inbound=?,stage=?,next_action=? WHERE id=?', (e['received_at'] if newest else c['last_inbound'], stage if newest else c['stage'], 'Review reply and recommend next step', c['id']))
            self.db.execute("UPDATE actions SET status='stale' WHERE creator=? AND status IN ('pending','reviewed','awaiting_confirmation','approved')", (c['id'],))
            self.audit('email_ingested', {'message': e['id'], 'creator': c['id']})
        return {'creator': c['id'], 'paused': True, 'needs_review': True}

    def propose(self, creator, kind, payload, now=None):
        if kind not in ('initial', 'followup', 'reply', 'nda', 'contract'):
            raise ValueError('Unknown action kind')
        at = stamp(now).isoformat()
        with self.tx():
            c = self.creator(creator)
            if self.config.get('creator_holds', {}).get(creator, {}).get('active'):
                raise ValueError('Creator on hold; fresh inbound review or administrator release required')
            if kind in ('nda', 'contract') and (not c['roster']):
                raise ValueError('Roster not confirmed')
            if payload.get('to') != c['email'] or payload.get('from') != self.config['mailbox']:
                raise ValueError('Invalid sender or recipient')
            self.check_copy_recipients(c, payload)
            self.check_thread_payload(c, payload)
            if not self.production() and 'campaign' not in payload.get('subject', '').casefold():
                raise ValueError('Campaign subject required')
            if not payload.get('body', '').strip() or '{{' in json.dumps(payload):
                raise ValueError('Incomplete draft')
            if kind == 'initial' and c['sent_count']:
                raise ValueError('Initial already sent')
            if kind == 'followup' and (c['paused'] or c['sent_count'] not in (1, 2)):
                raise ValueError('Follow-up not eligible')
            if kind in ('initial', 'followup') and self.db.execute("SELECT 1 FROM actions WHERE creator=? AND kind IN ('initial','followup') AND status IN ('pending','approved','sending','uncertain')", (creator,)).fetchone():
                raise ValueError('Sequence action already exists')
            ident = 'RC-' + uuid.uuid4().hex[:12]
            self.db.execute('INSERT INTO actions(id,creator,kind,version,payload,hash,status,based_on,created_at) VALUES(?,?,?,?,?,?,?,?,?)', (ident, creator, kind, 1, json.dumps(payload), fingerprint(payload), 'pending', c['last_inbound'], at))
            self.audit('draft_proposed', {'action': ident})
        return self.action(ident)

    def edit(self, ident, payload):
        with self.tx():
            a = self.action(ident)
            if a['status'] in ('sending', 'sent', 'uncertain'):
                raise ValueError('Cannot edit dispatched action')
            c = self.creator(a['creator'])
            if payload.get('to') != c['email'] or payload.get('from') != self.config['mailbox']:
                raise ValueError('Invalid recipients')
            self.check_copy_recipients(c, payload)
            if not payload.get('body') or '{{' in json.dumps(payload) or (not self.production() and 'campaign' not in payload.get('subject', '').lower()):
                raise ValueError('Incomplete draft')
            self.check_thread_payload(c, payload)
            self.db.execute("UPDATE actions SET payload=?,hash=?,version=version+1,status='pending',approved_by=NULL,approved_at=NULL,slack_ts=NULL,based_on=? WHERE id=?", (json.dumps(payload), fingerprint(payload), c['last_inbound'], ident))
            self.db.execute('UPDATE actions SET reviewed_by=NULL,reviewed_at=NULL,final_prompt_ts=NULL,confirmed_version=NULL,slack_ts=? WHERE id=?', (a['slack_ts'] if self.config.get('approval_flow') in ('owner_then_final', 'single_confirmation') else None, ident))
        return self.action(ident)

    def publish(self, ident, slack_ts):
        with self.tx():
            a = self.action(ident)
            if a['status'] != 'pending':
                raise ValueError('Not pending')
            if self.config.get('approval_flow') == 'single_confirmation':
                self.db.execute("UPDATE actions SET slack_ts=?,final_prompt_ts=?,status='awaiting_confirmation' WHERE id=?", (a['slack_ts'] or self.config.get('registered_threads', {}).get(a['creator'], {}).get('slack_ts') or slack_ts, slack_ts, ident))
            else:
                self.db.execute('UPDATE actions SET slack_ts=? WHERE id=?', (slack_ts, ident))

    def authorize_sequence(self, ident):
        """Only exact preconfigured internal test sequences may bypass per-reply approval."""
        if self.production():
            raise ValueError('Production trial requires human final confirmation')
        with self.tx():
            a = self.action(ident)
            if a['kind'] not in ('initial', 'followup') or a['status'] != 'pending':
                raise ValueError('Not an outreach sequence')
            content = json.loads(a['payload'])
            reply_id = content.pop('reply_message_id', None)
            if a['kind'] == 'followup':
                previous = self.db.execute("SELECT external_id FROM actions WHERE creator=? AND kind IN ('initial','followup') AND status='sent' ORDER BY created_at DESC LIMIT 1", (a['creator'],)).fetchone()
                if not previous or reply_id != previous['external_id']:
                    raise ValueError('Follow-up must reply to preceding send')
            elif reply_id:
                raise ValueError('Initial cannot reply to another thread')
            if fingerprint(content) not in self.config.get('approved_sequence_hashes', []):
                raise ValueError('Unapproved sequence content')
            self.db.execute("UPDATE actions SET status='approved',approved_by='user-approved-test-batch',approved_at=? WHERE id=?", (stamp().isoformat(), ident))
            self.audit('sequence_authorized', {'action': ident, 'hash': a['hash']})

    def summary(self):
        data = self.snapshot()
        stages = {}
        for c in data['creators']:
            stages[c['stage']] = stages.get(c['stage'], 0) + 1
        return {'creator_count': len(data['creators']), 'stages': stages, 'pending_decisions': [{'id': a['id'], 'creator': a['creator'], 'kind': a['kind'], 'status': a['status']} for a in data['actions'] if a['status'] in ('pending', 'reviewed', 'awaiting_confirmation', 'stale', 'uncertain', 'sending')], 'milestones': data['milestones'], 'next_actions': [{'creator': c['id'], 'action': c['next_action'], 'due': c['next_due']} for c in data['creators']]}

    def approve(self, ident, event):
        if self.config.get('approval_flow') == 'single_confirmation':
            return self.confirm(ident, event)
        if self.config.get('approval_flow') == 'owner_then_final':
            return self.owner_review(ident, event)
        with self.tx():
            a = self.action(ident)
            if self.db.execute('SELECT 1 FROM approvals WHERE id=?', (event['id'],)).fetchone():
                return {'duplicate': True}
            if event['actor'] not in self.config['approvers'] or event.get('bot') or event.get('edited'):
                raise ValueError('Approval must be an original authorized human reply')
            if event['channel'] != self.config['slack_channel'] or not a['slack_ts'] or event['thread_ts'] != a['slack_ts']:
                raise ValueError('Wrong approval channel or thread')
            command = f"APPROVE {ident} v{a['version']} {a['hash'][:12]}"
            if event['text'].strip() != command:
                raise ValueError('Approval must match exact draft version and hash')
            if stamp(event['at']) < stamp(a['created_at']) or a['status'] != 'pending':
                raise ValueError('Approval is stale')
            if self.creator(a['creator'])['last_inbound'] != a['based_on']:
                raise ValueError('New reply requires review')
            self.db.execute('INSERT INTO approvals VALUES(?,?,?,?)', (event['id'], ident, event['actor'], event['at']))
            self.db.execute("UPDATE actions SET status='approved',approved_by=?,approved_at=? WHERE id=?", (event['actor'], event['at'], ident))
            self.audit('approved', {'action': ident, 'actor': event['actor'], 'version': a['version']})
        return self.action(ident)

    def assign_owner(self, creator, owner):
        if owner not in self.config.get('owners', {}):
            raise ValueError('Unknown owner')
        with self.tx():
            c = self.creator(creator)
            if c['owner'] == owner:
                return c
            if self.db.execute("SELECT 1 FROM actions WHERE creator=? AND status IN ('sending','uncertain')", (creator,)).fetchone():
                raise ValueError('Reconcile dispatched action before reassignment')
            self.db.execute('UPDATE creators SET owner=? WHERE id=?', (owner, creator))
            self.db.execute("UPDATE actions SET status='pending',reviewed_by=NULL,reviewed_at=NULL,final_prompt_ts=NULL,confirmed_version=NULL,approved_by=NULL,approved_at=NULL WHERE creator=? AND status IN ('pending','reviewed','awaiting_confirmation','approved')", (creator,))
            self.audit('owner_assigned', {'creator': creator, 'owner': owner})
        return self.creator(creator)

    def review_owner(self, c, now=None):
        coverage = self.config.get('owner_coverage', {}).get(c['owner'])
        at = stamp(now)
        if coverage and stamp(coverage['starts_at']) <= at < stamp(coverage['ends_at']):
            return coverage['user']
        return c['owner']

    def _review_event(self, a, event, actors):
        if not event.get('actor') or event['actor'] not in actors or any((event.get(k) for k in ('bot', 'forwarded', 'edited', 'quoted'))):
            raise ValueError('Message must be from the assigned reviewer')
        if event['channel'] != self.config['slack_channel'] or not a['slack_ts'] or event['thread_ts'] != a['slack_ts']:
            raise ValueError('Wrong review channel or thread')
        if not event.get('id') or not event.get('text', '').strip() or stamp(event['at']) < stamp(a['created_at']):
            raise ValueError('Missing or stale review evidence')
        if self.creator(a['creator'])['last_inbound'] != a['based_on']:
            raise ValueError('New inbound requires a fresh draft')

    @staticmethod
    def _command(text):
        text = text.strip()
        if text.startswith('`') and text.endswith('`'):
            text = text[1:-1].strip()
        return text

    def owner_review(self, ident, event):
        if self.config.get('approval_flow') == 'single_confirmation':
            return self.confirm(ident, event)
        with self.tx():
            a = self.action(ident)
            c = self.creator(a['creator'])
            self._review_event(a, event, [self.review_owner(c, event['at'])])
            if self.db.execute('SELECT 1 FROM approvals WHERE id=?', (event['id'],)).fetchone():
                return {'duplicate': True}
            if not self.production() and a['kind'] in ('initial', 'followup') or a['status'] != 'pending':
                raise ValueError('Not awaiting owner review')
            if self._command(event['text']) != f"APPROVE {ident} v{a['version']} {a['hash'][:12]}":
                raise ValueError('Approval must identify the displayed draft')
            self.db.execute('INSERT INTO approvals VALUES(?,?,?,?)', (event['id'], ident, event['actor'], event['at']))
            self.db.execute("UPDATE actions SET status='reviewed',reviewed_by=?,reviewed_at=? WHERE id=?", (event['actor'], event['at'], ident))
            self.db.execute('UPDATE creators SET next_action=? WHERE id=?', ('Post final email for confirmation', a['creator']))
            self.audit('owner_reviewed', {'action': ident, 'event': event})
        return self.action(ident)

    def revise_from_owner(self, ident, event, payload, kind):
        """Agent supplies a rewrite of suggestions or the owner's replacement, then shows it for final confirmation."""
        if kind not in ('suggestions', 'replacement'):
            raise ValueError('Unknown revision type')
        a = self.action(ident)
        c = self.creator(a['creator'])
        actors = [self.review_owner(c, event['at'])]
        if self.config.get('approval_flow') == 'single_confirmation':
            actors.append(self.config['escalation_user'])
        self._review_event(a, event, actors)
        if self.db.execute('SELECT 1 FROM approvals WHERE id=?', (event['id'],)).fetchone():
            return {'duplicate': True}
        if not self.production() and a['kind'] in ('initial', 'followup') or a['status'] not in ('pending', 'reviewed', 'awaiting_confirmation', 'approved'):
            raise ValueError('Not an editable review')
        if payload.get('reply_message_id') != json.loads(a['payload']).get('reply_message_id'):
            raise ValueError('Revision must retain Gmail reply target')
        self.edit(ident, payload)
        with self.tx():
            self.db.execute('INSERT INTO approvals VALUES(?,?,?,?)', (event['id'], ident, event['actor'], event['at']))
            self.db.execute("UPDATE actions SET status='reviewed',reviewed_by=?,reviewed_at=? WHERE id=?", (event['actor'], event['at'], ident))
            self.db.execute('UPDATE creators SET next_action=? WHERE id=?', ('Post revised email for final confirmation', a['creator']))
            self.audit('owner_revision', {'action': ident, 'kind': kind, 'event': event})
        return self.action(ident)

    def publish_final(self, ident, slack_ts):
        with self.tx():
            a = self.action(ident)
            if a['status'] != 'reviewed' or not a['slack_ts']:
                raise ValueError('Owner review required first')
            if float(slack_ts) <= float(a['slack_ts']):
                raise ValueError('Final prompt must follow draft')
            self.db.execute("UPDATE actions SET status='awaiting_confirmation',final_prompt_ts=? WHERE id=?", (slack_ts, ident))
            self.db.execute('UPDATE creators SET next_action=? WHERE id=?', ('Await final confirmation in Slack', a['creator']))
            self.audit('final_prompt_posted', {'action': ident, 'slack_ts': slack_ts, 'version': a['version']})
        return self.action(ident)

    def confirm(self, ident, event):
        with self.tx():
            a = self.action(ident)
            c = self.creator(a['creator'])
            self._review_event(a, event, [self.review_owner(c, event['at']), self.config['escalation_user']])
            if self.db.execute('SELECT 1 FROM approvals WHERE id=?', (event['id'],)).fetchone():
                return {'duplicate': True}
            if a['status'] != 'awaiting_confirmation' or not a['final_prompt_ts']:
                raise ValueError('Final prompt must be posted first')
            if float(event['id']) <= float(a['final_prompt_ts']):
                raise ValueError('Confirmation must follow final prompt')
            commands = {f"CONFIRM {ident} v{a['version']} {a['hash'][:12]}"}
            if self.config.get('approval_flow') == 'single_confirmation':
                commands.add(f"APPROVE {ident} v{a['version']} {a['hash'][:12]}")
            if self._command(event['text']) not in commands:
                raise ValueError('Confirmation must match final draft')
            self.db.execute('INSERT INTO approvals VALUES(?,?,?,?)', (event['id'], ident, event['actor'], event['at']))
            self.db.execute("UPDATE actions SET status='approved',approved_by=?,approved_at=?,confirmed_version=version WHERE id=?", (event['actor'], event['at'], ident))
            self.db.execute('UPDATE creators SET next_action=? WHERE id=?', ('Send confirmed email at scheduled check', a['creator']))
            self.audit('final_confirmed', {'action': ident, 'event': event, 'version': a['version']})
        return self.action(ident)

    def claim(self, ident, mailbox, inbox_checked_at, now=None):
        """Returns the only payload permitted to send. Caller must first check inbox and sent mail."""
        at = stamp(now)
        with self.tx():
            a = self.action(ident)
            c = self.creator(a['creator'])
            p = json.loads(a['payload'])
            if self.config.get('automation_shutdown') or c['stage'] == 'closed':
                raise ValueError('Dispatch disabled')
            if self.config.get('creator_holds', {}).get(c['id'], {}).get('active'):
                raise ValueError('Creator on hold; sending disabled')
            if self.config['mode'] != ('production' if self.production() else 'pilot') or not all(self.config['connections'].values()) or (not self.config.get('activated_at')):
                raise ValueError('Live sending disabled or connections unverified')
            self.check_thread_payload(c, p)
            if self.production():
                binding = self.config.get('registered_threads', {}).get(c['id'], {})
                if binding.get('recipient_review_required'):
                    raise ValueError('Recipient review required')
                if binding.get('population') == 'population3' and a['kind'] in ('initial', 'followup'):
                    raise ValueError('Population 3 sequence sending disabled in reply workflow')
                released = a['creator'] in self.config.get('trial_creators', [])
                reply_release = a['kind'] == 'reply' and a['creator'] in self.config.get('released_reply_creators', []) and bool(c['last_inbound'])
                if not (released or reply_release):
                    raise ValueError('Outside released trial')
            if mailbox != self.config['mailbox']:
                raise ValueError('Wrong authenticated mailbox')
            age = (at - stamp(inbox_checked_at)).total_seconds()
            if not 0 <= age <= 120:
                raise ValueError('Fresh successful inbox check required')
            if self.db.execute("SELECT 1 FROM actions WHERE creator=? AND status IN ('sending','uncertain')", (c['id'],)).fetchone():
                raise ValueError('Reconciliation required')
            if a['status'] != 'approved' or c['last_inbound'] != a['based_on']:
                raise ValueError('Action not currently approved')
            if self.production() or (self.config.get('approval_flow') == 'owner_then_final' and a['kind'] not in ('initial', 'followup')):
                if a['confirmed_version'] != a['version'] or not a['final_prompt_ts'] or a['approved_by'] not in (self.review_owner(c, at.isoformat()), self.config['escalation_user']):
                    raise ValueError('Final confirmation required')
            if p['to'] not in self.config['allowed_recipients']:
                raise ValueError('Outside pilot')
            self.check_copy_recipients(c, p)
            if fingerprint(p) != a['hash']:
                raise ValueError('Draft hash mismatch')
            if a['kind'] in ('nda', 'contract') and (not c['roster']):
                raise ValueError('Roster not confirmed')
            if a['kind'] in ('nda', 'contract') and self.config.get('template_status') != 'approved':
                raise ValueError('Document templates still require review')
            if a['kind'] in ('initial', 'followup'):
                if c['paused']:
                    raise ValueError('Sequence paused')
                if a['kind'] == 'initial' and c['sent_count']:
                    raise ValueError('Initial already sent')
                if a['kind'] == 'followup' and (c['sent_count'] not in (1, 2) or not c['next_due'] or at < stamp(c['next_due'])):
                    raise ValueError('Follow-up not due')
            local = at.astimezone(ZoneInfo(self.config['timezone']))
            if local.weekday() >= 5 or local.date().isoformat() in self.config['holidays']:
                raise ValueError('Outside business day')
            hours = self.config.get('send_hours', {'start': 9, 'end': 17})
            if not hours['start'] <= local.hour < hours['end']:
                raise ValueError('Outside Eastern business hours')
            token = uuid.uuid4().hex
            self.db.execute("UPDATE actions SET status='sending',claim_token=? WHERE id=?", (token, ident))
            self.audit('send_claimed', {'action': ident})
        return {'action': ident, 'claim_token': token, 'payload': p}

    def commit(self, ident, token, external_id, thread_id, sent_at):
        with self.tx():
            a = self.action(ident)
            if a['status'] == 'sent' and a['external_id'] == external_id:
                return {'duplicate': True}
            if a['status'] not in ('sending', 'uncertain') or a['claim_token'] != token or (not external_id) or (not thread_id):
                raise ValueError('Invalid send receipt')
            c = self.creator(a['creator'])
            new_thread = self.config.get('registered_threads', {}).get(c['id'], {}).get('new_thread_authorized') and (not c['gmail_thread']) and (not c['sent_count']) and (a['kind'] == 'initial') and (not json.loads(a['payload']).get('reply_message_id'))
            if self.production() and thread_id != c['gmail_thread'] and (not new_thread):
                raise ValueError('Send receipt thread mismatch; reconcile before proceeding')
            self.db.execute("UPDATE actions SET status='sent',external_id=? WHERE id=?", (external_id, ident))
            if a['kind'] in ('initial', 'followup'):
                count = c['sent_count'] + 1
                due = due_after(sent_at, self.config) if count < 3 and (not c['paused']) else None
                self.db.execute('UPDATE creators SET sent_count=?,last_sent=?,next_due=?,gmail_thread=?,next_action=? WHERE id=?', (count, sent_at, due, thread_id, 'Await reply' if count < 3 else 'Sequence complete; await reply', c['id']))
            else:
                self.db.execute('UPDATE creators SET next_action=? WHERE id=?', ('Await reply to confirmed email', c['id']))
            self.audit('send_recorded', {'action': ident, 'gmail_id': external_id})

    def uncertain(self, ident):
        with self.tx():
            if self.action(ident)['status'] != 'sending':
                raise ValueError('Not sending')
            self.db.execute("UPDATE actions SET status='uncertain' WHERE id=?", (ident,))
            self.audit('send_uncertain', {'action': ident})

    def roster(self, creator, actor, evidence):
        actors = [self.creator(creator)['owner'], self.config['escalation_user']] if self.config.get('approval_flow') == 'owner_then_final' else self.config['approvers']
        if actor not in actors or not evidence:
            raise ValueError('Authorized roster evidence required')
        with self.tx():
            self.creator(creator)
            self.db.execute('UPDATE creators SET roster=1 WHERE id=?', (creator,))
            self.audit('roster_confirmed', {'creator': creator, 'actor': actor, 'evidence': evidence})

    def verify(self, creator, scope, milestone, actor, evidence):
        actors = [self.creator(creator)['owner'], self.config['escalation_user']] if self.config.get('approval_flow') == 'owner_then_final' else self.config['approvers']
        if actor not in actors or not evidence:
            raise ValueError('Human evidence required')
        allowed = {'campaign': {'nda_signed', 'contract_signed', 'terms_confirmed'}, 'prelaunch': {'concept_approved', 'script_approved', 'caption_approved', 'video_approved', 'post_verified'}, 'launch': {'concept_approved', 'script_approved', 'caption_approved', 'video_approved', 'post_verified'}}
        if milestone not in allowed.get(scope, set()):
            raise ValueError('Unknown verified milestone')
        with self.tx():
            self.creator(creator)
            self.db.execute('INSERT OR REPLACE INTO milestones VALUES(?,?,?,?,?)', (creator, scope, milestone, 'verified', evidence))
            self.audit('human_verification', {'creator': creator, 'scope': scope, 'milestone': milestone, 'actor': actor})

    def snapshot(self):
        return {table: [dict(r) for r in self.db.execute('SELECT * FROM ' + table)] for table in ('creators', 'actions', 'milestones', 'runs')}

    def export(self, directory):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        for name, rows in self.snapshot().items():
            if rows:
                with (directory / (name + '.csv')).open('w', newline='') as f:
                    w = csv.DictWriter(f, fieldnames=list(rows[0]))
                    w.writeheader()
                    w.writerows(rows)
        return {'exported': str(directory)}

    def slots(self, now=None):
        """Due slots since activation; run once after downtime instead of replaying old sends."""
        if not self.config.get('activated_at'):
            return []
        local = stamp(now).astimezone(ZoneInfo(self.config['timezone']))
        start = stamp(self.config['activated_at']).astimezone(local.tzinfo)
        found = []
        day = start.date()
        while day <= local.date():
            if day.weekday() < 5 and day.isoformat() not in self.config['holidays']:
                for hour in self.config['check_hours']:
                    slot = datetime(day.year, day.month, day.day, hour, tzinfo=local.tzinfo)
                    if start <= slot <= local:
                        key = slot.isoformat()
                        if not self.db.execute("SELECT 1 FROM runs WHERE slot=? AND status='complete'", (key,)).fetchone():
                            found.append(key)
            day += timedelta(days=1)
        return found

    def approve_action(self, ident: str, actor: str) -> dict:
        """Dashboard shortcut: directly approve and mark a pending action as sent."""
        with self.tx():
            a = self.action(ident)
            if a['status'] != 'pending':
                raise ValueError(f'Action is not pending (current status: {a["status"]})')
            now = stamp().isoformat()
            self.db.execute(
                "UPDATE actions SET status='sent', approved_by=?, approved_at=? WHERE id=?",
                (actor, now, ident)
            )
            # Increment sent_count for all action kinds so the dashboard count stays accurate
            self.db.execute(
                'UPDATE creators SET sent_count=sent_count+1, last_sent=? WHERE id=?',
                (now, a['creator'])
            )
            self.audit('dashboard_approved', {'action': ident, 'actor': actor})
        return self.action(ident)

    def complete_run(self, slots, detail):
        with self.tx():
            for slot in slots:
                self.db.execute('INSERT OR REPLACE INTO runs VALUES(?,?,?)', (slot, 'complete', json.dumps(detail)))
