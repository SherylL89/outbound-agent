"""NDA + contract lifecycle, platform-native.

Wraps Pilot via composition. Manages the full document lifecycle from
draft through signature verification, with NDA gating for contracts.
PDF generation is import-guarded (optional weasyprint dependency).
"""
import json
import uuid
from typing import Optional

from pilot import Pilot, stamp

CONTRACT_KINDS = frozenset({'nda', 'contract'})
CONTRACT_STATES = frozenset({
    'draft', 'sent', 'viewed', 'signed', 'verified', 'expired',
})


class ContractManager:
    """NDA + contract lifecycle wrapping Pilot."""

    def __init__(self, pilot: Pilot):
        self.p = pilot
        self.p.db.executescript("""
          CREATE TABLE IF NOT EXISTS contracts(
            id TEXT PRIMARY KEY,
            creator TEXT NOT NULL,
            kind TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'draft',
            template_id TEXT,
            template_fingerprint TEXT,
            amount REAL,
            currency TEXT DEFAULT 'USD',
            terms TEXT,
            sent_at TEXT,
            viewed_at TEXT,
            signed_at TEXT,
            verified_at TEXT,
            expired_at TEXT,
            acceptance_method TEXT,
            nudge_count INTEGER NOT NULL DEFAULT 0,
            pdf_path TEXT,
            created_at TEXT NOT NULL
          );
        """)
        self.p.db.commit()

    def draft(self, creator: str, kind: str,
              amount: Optional[float] = None,
              currency: str = 'USD',
              terms: Optional[dict] = None,
              template_id: str = '',
              template_fingerprint: str = '') -> dict:
        """Create a draft contract or NDA."""
        if kind not in CONTRACT_KINDS:
            raise ValueError(f'Invalid contract kind: {kind}')
        with self.p.tx():
            self.p.creator(creator)  # validate exists
            cid = 'CTR-' + uuid.uuid4().hex[:12]
            now = stamp().isoformat()
            self.p.db.execute(
                'INSERT INTO contracts VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (cid, creator, kind, 'draft', template_id, template_fingerprint,
                 amount, currency, json.dumps(terms) if terms else None,
                 None, None, None, None, None, None, 0, None, now)
            )
            self.p.audit('contract_drafted', {'contract': cid, 'kind': kind, 'creator': creator})
        return self._get(cid)

    def send(self, contract_id: str, method: str = 'email') -> dict:
        """Send a contract to the creator."""
        with self.p.tx():
            c = self._get(contract_id)
            if c['status'] != 'draft':
                raise ValueError(f'Cannot send contract in state: {c["status"]}')
            # NDA gate: contract requires signed NDA
            if c['kind'] == 'contract':
                nda = self.p.db.execute(
                    "SELECT 1 FROM contracts WHERE creator=? AND kind='nda' AND status='verified'",
                    (c['creator'],)
                ).fetchone()
                if not nda:
                    raise ValueError('Verified NDA required before sending contract')
            now = stamp().isoformat()
            self.p.db.execute(
                'UPDATE contracts SET status=?,sent_at=?,acceptance_method=? WHERE id=?',
                ('sent', now, method, contract_id)
            )
            self.p.audit('contract_sent', {'contract': contract_id, 'method': method})
        return self._get(contract_id)

    def record_view(self, contract_id: str) -> dict:
        """Record that the creator has viewed the contract."""
        with self.p.tx():
            c = self._get(contract_id)
            if c['status'] != 'sent':
                raise ValueError(f'Cannot record view in state: {c["status"]}')
            now = stamp().isoformat()
            self.p.db.execute(
                'UPDATE contracts SET status=?,viewed_at=? WHERE id=?',
                ('viewed', now, contract_id)
            )
            self.p.audit('contract_viewed', {'contract': contract_id})
        return self._get(contract_id)

    def record_signature(self, contract_id: str,
                         method: str = 'click_to_accept') -> dict:
        """Record that the creator has signed the contract."""
        with self.p.tx():
            c = self._get(contract_id)
            if c['status'] not in ('sent', 'viewed'):
                raise ValueError(f'Cannot record signature in state: {c["status"]}')
            now = stamp().isoformat()
            self.p.db.execute(
                'UPDATE contracts SET status=?,signed_at=?,acceptance_method=? WHERE id=?',
                ('signed', now, method, contract_id)
            )
            self.p.audit('contract_signed', {'contract': contract_id, 'method': method})
        return self._get(contract_id)

    def verify(self, contract_id: str, actor: str, evidence: str = '') -> dict:
        """Verify a signed contract (human confirmation)."""
        with self.p.tx():
            c = self._get(contract_id)
            if c['status'] != 'signed':
                raise ValueError(f'Cannot verify contract in state: {c["status"]}')
            now = stamp().isoformat()
            self.p.db.execute(
                'UPDATE contracts SET status=?,verified_at=? WHERE id=?',
                ('verified', now, contract_id)
            )
            # Write Pilot milestone
            milestone_name = 'nda_signed' if c['kind'] == 'nda' else 'contract_signed'
            self.p.db.execute(
                'INSERT OR REPLACE INTO milestones VALUES(?,?,?,?,?)',
                (c['creator'], 'campaign', milestone_name, 'verified',
                 evidence or contract_id)
            )
            self.p.audit('contract_verified', {
                'contract': contract_id, 'actor': actor, 'kind': c['kind'],
            })
        return self._get(contract_id)

    def nudge(self, contract_id: str) -> dict:
        """Send a signature reminder nudge."""
        with self.p.tx():
            c = self._get(contract_id)
            if c['status'] not in ('sent', 'viewed'):
                raise ValueError(f'Cannot nudge in state: {c["status"]}')
            count = c['nudge_count'] + 1
            if count > 3:
                raise ValueError('Maximum nudge count exceeded')
            self.p.db.execute(
                'UPDATE contracts SET nudge_count=? WHERE id=?',
                (count, contract_id)
            )
            self.p.audit('contract_nudged', {'contract': contract_id, 'count': count})
        return self._get(contract_id)

    def expire(self, contract_id: str, reason: str = '') -> dict:
        """Expire a contract that was not signed in time."""
        with self.p.tx():
            c = self._get(contract_id)
            if c['status'] in ('verified', 'expired'):
                raise ValueError(f'Cannot expire contract in state: {c["status"]}')
            now = stamp().isoformat()
            self.p.db.execute(
                'UPDATE contracts SET status=?,expired_at=? WHERE id=?',
                ('expired', now, contract_id)
            )
            self.p.audit('contract_expired', {'contract': contract_id, 'reason': reason})
        return self._get(contract_id)

    def lifecycle(self, creator: str) -> list[dict]:
        """Get all contracts for a creator in chronological order."""
        rows = self.p.db.execute(
            'SELECT * FROM contracts WHERE creator=? ORDER BY created_at',
            (creator,)
        )
        return [dict(r) for r in rows]

    def generate_pdf(self, contract_id: str, output_dir: str = '') -> Optional[str]:
        """Generate a PDF for the contract. Returns path or None if weasyprint unavailable."""
        c = self._get(contract_id)
        try:
            from weasyprint import HTML
        except ImportError:
            return None
        from pathlib import Path
        out = Path(output_dir) if output_dir else Path('.')
        out.mkdir(parents=True, exist_ok=True)
        terms = json.loads(c['terms']) if c['terms'] else {}
        html = f"""<html><body>
        <h1>{c['kind'].upper()}</h1>
        <p>Creator: {c['creator']}</p>
        <p>Amount: {c['currency']} {c['amount']}</p>
        <pre>{json.dumps(terms, indent=2)}</pre>
        </body></html>"""
        pdf_path = str(out / f'{contract_id}.pdf')
        HTML(string=html).write_pdf(pdf_path)
        with self.p.tx():
            self.p.db.execute(
                'UPDATE contracts SET pdf_path=? WHERE id=?',
                (pdf_path, contract_id)
            )
        return pdf_path

    def _get(self, contract_id: str) -> dict:
        row = self.p.db.execute(
            'SELECT * FROM contracts WHERE id=?', (contract_id,)
        ).fetchone()
        if not row:
            raise ValueError(f'Unknown contract: {contract_id}')
        return dict(row)
