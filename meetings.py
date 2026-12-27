"""Meeting lifecycle with Pilot milestone integration.

Wraps Pilot via composition. Tracks meeting proposals, confirmations,
completions, no-shows, reschedules, and cancellations.
"""
import json
import uuid
from typing import Optional

from pilot import Pilot, stamp

MEETING_STATES = frozenset({
    'proposed', 'confirmed', 'completed', 'no_show', 'cancelled',
})


class MeetingTracker:
    """Meeting lifecycle wrapping Pilot."""

    def __init__(self, pilot: Pilot):
        self.p = pilot
        self.p.db.executescript("""
          CREATE TABLE IF NOT EXISTS meetings(
            id TEXT PRIMARY KEY,
            creator TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'proposed',
            proposed_at TEXT NOT NULL,
            confirmed_slot TEXT,
            completed_at TEXT,
            outcome TEXT,
            pricing_discussed INTEGER NOT NULL DEFAULT 0,
            reschedule_count INTEGER NOT NULL DEFAULT 0,
            cancelled_at TEXT
          );
          CREATE TABLE IF NOT EXISTS meeting_slots(
            meeting TEXT NOT NULL REFERENCES meetings(id),
            slot TEXT NOT NULL,
            PRIMARY KEY(meeting, slot)
          );
        """)
        self.p.db.commit()

    def propose(self, creator: str, slots: list[str],
                notes: str = '') -> dict:
        """Propose a meeting with available time slots."""
        if not slots:
            raise ValueError('At least one slot required')
        for slot in slots:
            stamp(slot)  # validate each slot is a valid timestamp
        with self.p.tx():
            self.p.creator(creator)  # validate exists
            mid = 'MTG-' + uuid.uuid4().hex[:12]
            now = stamp().isoformat()
            self.p.db.execute(
                'INSERT INTO meetings(id,creator,status,proposed_at) VALUES(?,?,?,?)',
                (mid, creator, 'proposed', now)
            )
            for slot in slots:
                self.p.db.execute(
                    'INSERT INTO meeting_slots VALUES(?,?)',
                    (mid, slot)
                )
            self.p.audit('meeting_proposed', {'meeting': mid, 'creator': creator, 'slots': slots})
        return self._get(mid)

    def confirm(self, meeting_id: str, slot: str) -> dict:
        """Confirm a meeting at a specific slot."""
        # Validate slot before entering transaction to avoid SQLite transaction errors
        valid_slots = [r['slot'] for r in self.p.db.execute(
            'SELECT slot FROM meeting_slots WHERE meeting=?', (meeting_id,)
        )]
        if slot not in valid_slots:
            raise ValueError(f'Slot not in proposed options: {slot}')
        with self.p.tx():
            mtg = self._get(meeting_id)
            if mtg['status'] != 'proposed':
                raise ValueError(f'Cannot confirm meeting in state: {mtg["status"]}')
            self.p.db.execute(
                'UPDATE meetings SET status=?,confirmed_slot=? WHERE id=?',
                ('confirmed', slot, meeting_id)
            )
            self.p.audit('meeting_confirmed', {'meeting': meeting_id, 'slot': slot})
        return self._get(meeting_id)

    def complete(self, meeting_id: str, outcome: str = '',
                 pricing_discussed: bool = False,
                 agreed_terms: Optional[dict] = None) -> dict:
        """Mark a meeting as completed."""
        with self.p.tx():
            mtg = self._get(meeting_id)
            if mtg['status'] != 'confirmed':
                raise ValueError(f'Cannot complete meeting in state: {mtg["status"]}')
            now = stamp().isoformat()
            self.p.db.execute(
                'UPDATE meetings SET status=?,completed_at=?,outcome=?,pricing_discussed=? WHERE id=?',
                ('completed', now, outcome, 1 if pricing_discussed else 0, meeting_id)
            )
            if agreed_terms:
                self.p.db.execute(
                    'INSERT OR REPLACE INTO milestones VALUES(?,?,?,?,?)',
                    (mtg['creator'], 'campaign', 'terms_confirmed', 'verified',
                     json.dumps(agreed_terms))
                )
            self.p.audit('meeting_completed', {
                'meeting': meeting_id, 'outcome': outcome,
                'pricing_discussed': pricing_discussed,
            })
        return self._get(meeting_id)

    def no_show(self, meeting_id: str, actor: str = '') -> dict:
        """Record a no-show for a confirmed meeting."""
        with self.p.tx():
            mtg = self._get(meeting_id)
            if mtg['status'] != 'confirmed':
                raise ValueError(f'Cannot mark no-show for meeting in state: {mtg["status"]}')
            now = stamp().isoformat()
            self.p.db.execute(
                'UPDATE meetings SET status=?,completed_at=?,outcome=? WHERE id=?',
                ('no_show', now, f'No-show by {actor}' if actor else 'No-show', meeting_id)
            )
            self.p.audit('meeting_no_show', {'meeting': meeting_id, 'actor': actor})
        return self._get(meeting_id)

    def reschedule(self, meeting_id: str, new_slots: list[str]) -> dict:
        """Reschedule a meeting with new proposed slots."""
        if not new_slots:
            raise ValueError('At least one new slot required')
        for slot in new_slots:
            stamp(slot)  # validate
        with self.p.tx():
            mtg = self._get(meeting_id)
            if mtg['status'] not in ('proposed', 'confirmed', 'no_show'):
                raise ValueError(f'Cannot reschedule meeting in state: {mtg["status"]}')
            count = mtg['reschedule_count'] + 1
            if count > 3:
                raise ValueError('Maximum reschedule count exceeded')
            self.p.db.execute(
                'DELETE FROM meeting_slots WHERE meeting=?', (meeting_id,)
            )
            for slot in new_slots:
                self.p.db.execute(
                    'INSERT INTO meeting_slots VALUES(?,?)', (meeting_id, slot)
                )
            self.p.db.execute(
                'UPDATE meetings SET status=?,confirmed_slot=NULL,reschedule_count=? WHERE id=?',
                ('proposed', count, meeting_id)
            )
            self.p.audit('meeting_rescheduled', {
                'meeting': meeting_id, 'count': count, 'new_slots': new_slots,
            })
        return self._get(meeting_id)

    def cancel(self, meeting_id: str, reason: str = '') -> dict:
        """Cancel a meeting."""
        with self.p.tx():
            mtg = self._get(meeting_id)
            if mtg['status'] in ('completed', 'cancelled'):
                raise ValueError(f'Cannot cancel meeting in state: {mtg["status"]}')
            now = stamp().isoformat()
            self.p.db.execute(
                'UPDATE meetings SET status=?,cancelled_at=?,outcome=? WHERE id=?',
                ('cancelled', now, reason or 'Cancelled', meeting_id)
            )
            self.p.audit('meeting_cancelled', {'meeting': meeting_id, 'reason': reason})
        return self._get(meeting_id)

    def for_creator(self, creator: str) -> list[dict]:
        """Get all meetings for a creator."""
        rows = self.p.db.execute(
            'SELECT * FROM meetings WHERE creator=? ORDER BY proposed_at DESC',
            (creator,)
        )
        meetings = [dict(r) for r in rows]
        for m in meetings:
            slots = self.p.db.execute(
                'SELECT slot FROM meeting_slots WHERE meeting=?', (m['id'],)
            )
            m['slots'] = [r['slot'] for r in slots]
        return meetings

    def pending(self) -> list[dict]:
        """Get all meetings that need action (proposed or confirmed)."""
        rows = self.p.db.execute(
            "SELECT * FROM meetings WHERE status IN ('proposed','confirmed') ORDER BY proposed_at"
        )
        return [dict(r) for r in rows]

    def _get(self, meeting_id: str) -> dict:
        row = self.p.db.execute(
            'SELECT * FROM meetings WHERE id=?', (meeting_id,)
        ).fetchone()
        if not row:
            raise ValueError(f'Unknown meeting: {meeting_id}')
        return dict(row)
