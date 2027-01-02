"""Multi-round negotiation state machine persisted in SQLite.

Wraps Pilot via composition. Each negotiation tracks budget limits,
auto-approve/escalate thresholds, and a sequence of rounds.
"""
import json
import uuid
from datetime import timezone, datetime
from typing import Optional

from pilot import Pilot, stamp

NEGOTIATION_STATES = frozenset({
    'open', 'quote_received', 'counter_sent', 'revised_received',
    'agreed', 'escalated', 'closed',
})

ROUND_STATES = frozenset({
    'quote', 'counter', 'revised', 'agreed', 'escalated', 'closed',
})


class Negotiator:
    """Multi-round negotiation lifecycle wrapping Pilot."""

    def __init__(self, pilot: Pilot):
        self.p = pilot
        self.p.db.executescript("""
          CREATE TABLE IF NOT EXISTS negotiations(
            id TEXT PRIMARY KEY,
            creator TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            budget_limit REAL,
            budget_currency TEXT DEFAULT 'USD',
            auto_approve_pct REAL DEFAULT 1.0,
            escalation_pct REAL DEFAULT 2.0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
          );
          CREATE TABLE IF NOT EXISTS negotiation_rounds(
            id TEXT PRIMARY KEY,
            negotiation TEXT NOT NULL REFERENCES negotiations(id),
            seq INTEGER NOT NULL,
            state TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            actor TEXT NOT NULL,
            notes TEXT,
            evidence TEXT,
            created_at TEXT NOT NULL
          );
        """)
        self.p.db.commit()

    def open(self, creator: str, budget_limit: float,
             budget_currency: str = 'USD',
             auto_approve_pct: float = 1.0,
             escalation_pct: float = 2.0) -> dict:
        """Open a new negotiation for a creator."""
        with self.p.tx():
            self.p.creator(creator)  # validate exists
            existing = self.p.db.execute(
                "SELECT id FROM negotiations WHERE creator=? AND status NOT IN ('agreed','escalated','closed')",
                (creator,)
            ).fetchone()
            if existing:
                raise ValueError(f'Active negotiation already exists: {existing["id"]}')
            nid = 'NEG-' + uuid.uuid4().hex[:12]
            now = stamp().isoformat()
            self.p.db.execute(
                'INSERT INTO negotiations VALUES(?,?,?,?,?,?,?,?,?)',
                (nid, creator, 'open', budget_limit, budget_currency,
                 auto_approve_pct, escalation_pct, now, now)
            )
            self.p.audit('negotiation_opened', {'negotiation': nid, 'creator': creator})
        return self._get(nid)

    def record_quote(self, negotiation_id: str, amount: float,
                     currency: str, actor: str,
                     notes: str = '', evidence: str = '') -> dict:
        """Record a creator's pricing quote."""
        with self.p.tx():
            neg = self._get(negotiation_id)
            if neg['status'] not in ('open', 'counter_sent'):
                raise ValueError(f'Cannot record quote in state: {neg["status"]}')
            seq = self._next_seq(negotiation_id)
            rid = 'RND-' + uuid.uuid4().hex[:12]
            now = stamp().isoformat()
            self.p.db.execute(
                'INSERT INTO negotiation_rounds VALUES(?,?,?,?,?,?,?,?,?,?)',
                (rid, negotiation_id, seq, 'quote', amount, currency, actor, notes, evidence, now)
            )
            # Auto-decision based on budget
            new_status = self._auto_decide(neg, amount, currency)
            self.p.db.execute(
                'UPDATE negotiations SET status=?,updated_at=? WHERE id=?',
                (new_status, now, negotiation_id)
            )
            self.p.audit('quote_recorded', {
                'negotiation': negotiation_id, 'amount': amount,
                'currency': currency, 'decision': new_status,
            })
        return self._get(negotiation_id)

    def send_counter(self, negotiation_id: str, amount: float,
                     currency: str, actor: str,
                     notes: str = '') -> dict:
        """Send a counter-offer."""
        with self.p.tx():
            neg = self._get(negotiation_id)
            if neg['status'] != 'quote_received':
                raise ValueError(f'Cannot counter in state: {neg["status"]}')
            seq = self._next_seq(negotiation_id)
            rid = 'RND-' + uuid.uuid4().hex[:12]
            now = stamp().isoformat()
            self.p.db.execute(
                'INSERT INTO negotiation_rounds VALUES(?,?,?,?,?,?,?,?,?,?)',
                (rid, negotiation_id, seq, 'counter', amount, currency, actor, notes, None, now)
            )
            self.p.db.execute(
                'UPDATE negotiations SET status=?,updated_at=? WHERE id=?',
                ('counter_sent', now, negotiation_id)
            )
            self.p.audit('counter_sent', {'negotiation': negotiation_id, 'amount': amount})
        return self._get(negotiation_id)

    def record_revised(self, negotiation_id: str, amount: float,
                       currency: str, actor: str,
                       notes: str = '', evidence: str = '') -> dict:
        """Record a revised quote from the creator."""
        with self.p.tx():
            neg = self._get(negotiation_id)
            if neg['status'] != 'counter_sent':
                raise ValueError(f'Cannot record revision in state: {neg["status"]}')
            seq = self._next_seq(negotiation_id)
            rid = 'RND-' + uuid.uuid4().hex[:12]
            now = stamp().isoformat()
            self.p.db.execute(
                'INSERT INTO negotiation_rounds VALUES(?,?,?,?,?,?,?,?,?,?)',
                (rid, negotiation_id, seq, 'revised', amount, currency, actor, notes, evidence, now)
            )
            new_status = self._auto_decide(neg, amount, currency)
            self.p.db.execute(
                'UPDATE negotiations SET status=?,updated_at=? WHERE id=?',
                (new_status, now, negotiation_id)
            )
            self.p.audit('revised_recorded', {
                'negotiation': negotiation_id, 'amount': amount, 'decision': new_status,
            })
        return self._get(negotiation_id)

    def agree(self, negotiation_id: str, actor: str, evidence: str = '') -> dict:
        """Manually agree to current terms by marking the last round as agreed."""
        with self.p.tx():
            neg = self._get(negotiation_id)
            if neg['status'] in ('agreed', 'closed'):
                raise ValueError(f'Already {neg["status"]}')
            now = stamp().isoformat()
            last_round = self._last_round(negotiation_id)
            if last_round:
                # Mark the existing last round as agreed rather than adding a duplicate round
                self.p.db.execute(
                    'UPDATE negotiation_rounds SET state=? WHERE id=?',
                    ('agreed', last_round['id'])
                )
            else:
                # No rounds yet — create a single agreed round
                rid = 'RND-' + uuid.uuid4().hex[:12]
                seq = self._next_seq(negotiation_id)
                self.p.db.execute(
                    'INSERT INTO negotiation_rounds VALUES(?,?,?,?,?,?,?,?,?,?)',
                    (rid, negotiation_id, seq, 'agreed', 0,
                     neg['budget_currency'], actor, 'Manual agreement', evidence, now)
                )
            self.p.db.execute(
                'UPDATE negotiations SET status=?,updated_at=? WHERE id=?',
                ('agreed', now, negotiation_id)
            )
            self.p.db.execute(
                'INSERT OR REPLACE INTO milestones VALUES(?,?,?,?,?)',
                (neg['creator'], 'campaign', 'terms_confirmed', 'verified', evidence or negotiation_id)
            )
            self.p.audit('negotiation_agreed', {'negotiation': negotiation_id, 'actor': actor})
        return self._get(negotiation_id)

    def escalate(self, negotiation_id: str, actor: str, reason: str = '') -> dict:
        """Escalate negotiation for human review."""
        with self.p.tx():
            neg = self._get(negotiation_id)
            if neg['status'] in ('agreed', 'escalated', 'closed'):
                raise ValueError(f'Cannot escalate from {neg["status"]}')
            now = stamp().isoformat()
            seq = self._next_seq(negotiation_id)
            last_round = self._last_round(negotiation_id)
            amount = last_round['amount'] if last_round else 0
            currency = last_round['currency'] if last_round else neg['budget_currency']
            rid = 'RND-' + uuid.uuid4().hex[:12]
            self.p.db.execute(
                'INSERT INTO negotiation_rounds VALUES(?,?,?,?,?,?,?,?,?,?)',
                (rid, negotiation_id, seq, 'escalated', amount, currency, actor, reason, None, now)
            )
            self.p.db.execute(
                'UPDATE negotiations SET status=?,updated_at=? WHERE id=?',
                ('escalated', now, negotiation_id)
            )
            self.p.audit('negotiation_escalated', {'negotiation': negotiation_id, 'reason': reason})
        return self._get(negotiation_id)

    def close(self, negotiation_id: str, actor: str, reason: str = '') -> dict:
        """Close a negotiation without agreement."""
        with self.p.tx():
            neg = self._get(negotiation_id)
            if neg['status'] == 'closed':
                raise ValueError('Already closed')
            now = stamp().isoformat()
            self.p.db.execute(
                'UPDATE negotiations SET status=?,updated_at=? WHERE id=?',
                ('closed', now, negotiation_id)
            )
            self.p.audit('negotiation_closed', {'negotiation': negotiation_id, 'reason': reason})
        return self._get(negotiation_id)

    def status(self, negotiation_id: str) -> dict:
        """Get full negotiation status with rounds."""
        neg = self._get(negotiation_id)
        rounds = [dict(r) for r in self.p.db.execute(
            'SELECT * FROM negotiation_rounds WHERE negotiation=? ORDER BY seq',
            (negotiation_id,)
        )]
        neg['rounds'] = rounds
        return neg

    def active_for_creator(self, creator: str) -> Optional[dict]:
        """Get the active negotiation for a creator, if any."""
        row = self.p.db.execute(
            "SELECT * FROM negotiations WHERE creator=? AND status NOT IN ('agreed','escalated','closed') ORDER BY created_at DESC LIMIT 1",
            (creator,)
        ).fetchone()
        return dict(row) if row else None

    def _get(self, negotiation_id: str) -> dict:
        row = self.p.db.execute(
            'SELECT * FROM negotiations WHERE id=?', (negotiation_id,)
        ).fetchone()
        if not row:
            raise ValueError(f'Unknown negotiation: {negotiation_id}')
        return dict(row)

    def _next_seq(self, negotiation_id: str) -> int:
        row = self.p.db.execute(
            'SELECT MAX(seq) as m FROM negotiation_rounds WHERE negotiation=?',
            (negotiation_id,)
        ).fetchone()
        return (row['m'] or 0) + 1

    def _last_round(self, negotiation_id: str) -> Optional[dict]:
        row = self.p.db.execute(
            'SELECT * FROM negotiation_rounds WHERE negotiation=? ORDER BY seq DESC LIMIT 1',
            (negotiation_id,)
        ).fetchone()
        return dict(row) if row else None

    def _auto_decide(self, neg: dict, amount: float, currency: str) -> str:
        """Auto-decide based on budget guardrails.

        - quote <= budget * auto_approve_pct -> agreed (auto)
        - quote > budget * escalation_pct -> escalated (auto)
        - otherwise -> quote_received (needs counter or manual decision)
        """
        if neg['budget_limit'] is None:
            return 'quote_received'
        if currency != neg['budget_currency']:
            return 'quote_received'  # Can't compare cross-currency automatically
        if amount <= neg['budget_limit'] * neg['auto_approve_pct']:
            # Auto-write milestone
            now = stamp().isoformat()
            self.p.db.execute(
                'INSERT OR REPLACE INTO milestones VALUES(?,?,?,?,?)',
                (neg['creator'], 'campaign', 'terms_confirmed', 'verified', neg['id'])
            )
            return 'agreed'
        if amount > neg['budget_limit'] * neg['escalation_pct']:
            return 'escalated'
        return 'quote_received'
