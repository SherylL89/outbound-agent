import asyncio
import hashlib
import json
import uuid
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Body
from pydantic import BaseModel

from api import deps

_FIRST_NAMES = [
    "Emma", "Liam", "Olivia", "Noah", "Ava", "William", "Sophia", "James", "Isabella",
    "Oliver", "Mia", "Elijah", "Charlotte", "Benjamin", "Amelia", "Lucas", "Evelyn",
    "Mason", "Abigail", "Logan", "Emily", "Alexander", "Ethan", "Sofia", "Jackson",
    "Victoria", "Sebastian", "Ella", "Michael", "Scarlett", "Caden", "Grace", "Caleb",
    "Chloe", "Owen", "Penelope", "Ryan", "Layla", "Nathan", "Zoey", "Jack", "Nora",
    "Luke", "Lily", "Gabriel", "Eleanor", "Carter", "Madison", "Owen", "Aria",
]
_LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker",
    "Young", "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores",
    "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
    "Carter", "Roberts",
]

router = APIRouter()


class SimRequest(BaseModel):
    campaign_id: str = "SIM-DASH"
    num_creators: int = 50
    budget_per_creator: float = 5000.0
    seed: int = 42
    temporal: bool = False
    duration_days: int = 60


def _persist_simulation(result: dict):
    """Write simulation results into the database so they appear on all pages."""
    pilot = deps.get_pilot()
    db = pilot.db
    now = datetime.now(timezone.utc).isoformat()

    creators = result.get("creators", [])
    scenarios = result.get("scenarios", [])

    # Build a lookup from creator_id to scenario
    scenario_by_creator = {s["creator_id"]: s for s in scenarios}

    for c in creators:
        cid = c["id"]
        scenario = scenario_by_creator.get(cid, {})
        stage = scenario.get("final_stage", "outreach")

        # Map simulator stages to pilot stages
        stage_map = {
            "sequence_complete_no_reply": "outreach",
            "contract_complete": "closed",
            "contract_pending": "reply_received",
            "awaiting_rates": "reply_received",
            "meeting_confirmed": "reply_received",
            "escalated": "review_needed",
            "closed": "closed",
        }
        db_stage = stage_map.get(stage, stage)

        # Determine next_action based on stage
        action_map = {
            "outreach": "Send initial pilot email",
            "reply_received": "Review reply and recommend next step",
            "review_needed": "Escalation needs human review",
            "closed": "Complete",
        }
        next_action = action_map.get(db_stage, "Review status")

        # Insert creator (skip if already exists)
        db.execute(
            "INSERT OR IGNORE INTO creators(id, name, email, batch, stage, next_action) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            (cid, c.get("handle", cid), c.get("email", f"{cid}@example.com"),
             result.get("campaign_id", "SIM"), db_stage, next_action),
        )

        # Create a pending outreach action for creators in early stages
        if db_stage in ("outreach", "reply_received", "review_needed"):
            action_id = "RC-" + uuid.uuid4().hex[:12]
            first_name = c.get("greeting_name", c.get("handle", "there")).split(".")[0].capitalize()
            payload = {
                "to": c.get("email", f"{cid}@example.com"),
                "from": "outreach@example.com",
                "subject": f"Quick intro — brand partnership with {first_name}?",
                "body": f"Hi {first_name},\n\n"
                        f"I came across your content in {c.get('category', 'your niche')} and think "
                        f"there's a great fit with our upcoming campaign. "
                        f"We're partnering with a select group of creators and your work stood out.\n\n"
                        f"Would you be open to a quick chat?\n\nBest,",
            }
            kind = "initial" if db_stage == "outreach" else "reply"
            status = "pending" if db_stage != "closed" else "sent"
            db.execute(
                "INSERT OR IGNORE INTO actions(id, creator, kind, version, payload, hash, status, created_at) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
                (action_id, cid, kind, 1, json.dumps(payload),
                 uuid.uuid4().hex[:16], status, now),
            )

    db.commit()


@router.post("/run")
async def run_simulation(req: SimRequest):
    """Run campaign simulation and persist results to database."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent))
    from simulator import run_campaign_simulation, generate_temporal_campaign

    if req.temporal:
        result = await asyncio.to_thread(
            generate_temporal_campaign,
            campaign_id=req.campaign_id,
            num_creators=req.num_creators,
            budget_per_creator=req.budget_per_creator,
            seed=req.seed,
            duration_days=req.duration_days,
        )
    else:
        result = await asyncio.to_thread(
            run_campaign_simulation,
            campaign_id=req.campaign_id,
            num_creators=req.num_creators,
            budget_per_creator=req.budget_per_creator,
            seed=req.seed,
        )

    # Persist to database
    await asyncio.to_thread(_persist_simulation, result)

    return {
        "campaign_id": result["campaign_id"],
        "summary": result["summary"],
        "eval_counts": {k: len(v) for k, v in result.get("eval_data", {}).items()},
        "daily_events_count": len(result.get("daily_events", [])),
    }


class PopulateRequest(BaseModel):
    seed: int = 42
    contacts_per_member: int = 25
    clear_existing: bool = True


@router.post("/populate")
def populate_team_simulation(req: PopulateRequest = Body(default=PopulateRequest())):
    """Populate database with realistic team CRM data across all 8 workflow stages."""
    import random

    rng = random.Random(req.seed)
    p = deps.get_pilot()
    db = p.db
    now_dt = datetime.now(timezone.utc)

    def ts(days_back: float, jitter: float = 1.5) -> str:
        d = days_back + rng.uniform(0, jitter)
        return (now_dt - timedelta(days=d)).replace(microsecond=0).isoformat()

    def future_ts(days_ahead: float, jitter: float = 1.0) -> str:
        d = days_ahead + rng.uniform(0, jitter)
        return (now_dt + timedelta(days=d)).replace(microsecond=0).isoformat()

    def fp(payload: dict) -> str:
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    if req.clear_existing:
        # Delete in FK-safe order: children before parents
        db.execute(
            "DELETE FROM meeting_slots WHERE meeting IN "
            "(SELECT id FROM meetings WHERE creator IN "
            "(SELECT id FROM creators WHERE batch='TEAM-SIM'))"
        )
        db.execute(
            "DELETE FROM meetings WHERE creator IN "
            "(SELECT id FROM creators WHERE batch='TEAM-SIM')"
        )
        db.execute(
            "DELETE FROM negotiation_rounds WHERE negotiation IN "
            "(SELECT id FROM negotiations WHERE creator IN "
            "(SELECT id FROM creators WHERE batch='TEAM-SIM'))"
        )
        db.execute(
            "DELETE FROM negotiations WHERE creator IN "
            "(SELECT id FROM creators WHERE batch='TEAM-SIM')"
        )
        db.execute(
            "DELETE FROM contracts WHERE creator IN "
            "(SELECT id FROM creators WHERE batch='TEAM-SIM')"
        )
        db.execute(
            "DELETE FROM approvals WHERE action IN "
            "(SELECT id FROM actions WHERE creator IN "
            "(SELECT id FROM creators WHERE batch='TEAM-SIM'))"
        )
        db.execute(
            "DELETE FROM actions WHERE creator IN "
            "(SELECT id FROM creators WHERE batch='TEAM-SIM')"
        )
        db.execute(
            "DELETE FROM events WHERE creator IN "
            "(SELECT id FROM creators WHERE batch='TEAM-SIM')"
        )
        db.execute(
            "DELETE FROM milestones WHERE creator IN "
            "(SELECT id FROM creators WHERE batch='TEAM-SIM')"
        )
        db.execute("DELETE FROM creators WHERE batch='TEAM-SIM'")
        db.commit()

    team = ["Alice Chen", "Bob Kim", "Carol Liu", "David Park", "Emma Wang"]

    # Stage distribution per member (sums to contacts_per_member ≈ 25)
    # Realistic cold outreach: ~15% response rate from those who received outreach
    # Most contacts in sourced/outreach_sent; very few advanced
    n = req.contacts_per_member
    base_plan = [
        ("sourced", 0.28),
        ("outreach_sent", 0.50),
        ("replied", 0.09),
        ("negotiating", 0.06),
        ("meeting", 0.03),
        ("contracting", 0.02),
        ("closed_won", 0.01),
        ("closed_lost", 0.01),
    ]

    def build_stage_plan(total: int) -> list:
        counts = [(s, max(1, round(total * pct))) for s, pct in base_plan]
        # Adjust last bucket so total is exact
        allocated = sum(c for _, c in counts)
        diff = total - allocated
        last_stage, last_count = counts[-1]
        counts[-1] = (last_stage, max(0, last_count + diff))
        result = []
        for stage, count in counts:
            result.extend([stage] * count)
        return result

    used_names: set = set()

    def gen_name() -> str:
        for _ in range(1000):
            fn = rng.choice(_FIRST_NAMES)
            ln = rng.choice(_LAST_NAMES)
            name = f"{fn} {ln}"
            if name not in used_names:
                used_names.add(name)
                return name
        return f"Creator {uuid.uuid4().hex[:6]}"

    created_total = 0

    for owner in team:
        stage_list = build_stage_plan(n)

        for stage in stage_list:
            is_overdue = rng.random() < 0.25

            name = gen_name()
            handle = name.lower().replace(" ", ".") + str(rng.randint(10, 99))
            email = f"{handle}@example.com"
            cid = "CR-" + uuid.uuid4().hex[:12]

            # --- Creator record fields by stage ---
            creator_stage = "outreach"
            sent_count = 0
            last_sent = None
            last_inbound = None
            next_action = "Send initial outreach email"

            if stage == "sourced":
                pass  # all defaults

            elif stage == "outreach_sent":
                sent_count = rng.randint(1, 2)
                last_sent = ts(rng.randint(5, 14) if is_overdue else rng.randint(1, 3))
                next_action = "Await reply" if sent_count == 1 else "Sequence complete; await reply"

            elif stage == "replied":
                creator_stage = "reply_received"
                sent_count = rng.randint(1, 2)
                last_sent = ts(rng.randint(14, 30))
                last_inbound = ts(rng.randint(5, 14) if is_overdue else rng.randint(1, 3))
                next_action = "Review reply and recommend next step"

            elif stage == "negotiating":
                creator_stage = "reply_received"
                sent_count = 1
                last_sent = ts(rng.randint(21, 45))
                last_inbound = ts(rng.randint(10, 25))
                next_action = "Continue negotiation"

            elif stage == "meeting":
                creator_stage = "reply_received"
                sent_count = 1
                last_sent = ts(rng.randint(21, 45))
                last_inbound = ts(rng.randint(10, 20))
                next_action = "Confirm or prepare for meeting"

            elif stage == "contracting":
                creator_stage = "reply_received"
                sent_count = 1
                last_sent = ts(rng.randint(30, 60))
                last_inbound = ts(rng.randint(14, 30))
                next_action = "Send contract for review"

            elif stage == "closed_won":
                creator_stage = "closed"
                sent_count = 1
                last_sent = ts(rng.randint(45, 75))
                last_inbound = ts(rng.randint(30, 60))
                next_action = "Complete"

            elif stage == "closed_lost":
                creator_stage = "closed"
                sent_count = rng.randint(1, 3)
                last_sent = ts(rng.randint(30, 60))
                next_action = "Complete"

            db.execute(
                "INSERT OR IGNORE INTO creators"
                "(id, name, email, batch, stage, sent_count, last_sent, last_inbound, owner, next_action) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (cid, name, email, "TEAM-SIM", creator_stage, sent_count,
                 last_sent, last_inbound, owner, next_action),
            )

            # First-touch subject line options
            _subjects = [
                f"Quick intro — brand partnership with {name.split()[0]}?",
                f"Would love to work with you, {name.split()[0]}",
                f"Reaching out — brand collaboration opportunity",
                f"Intro: partnering with creators in your space",
                f"Hi {name.split()[0]} — interested in a collab?",
                f"Brand partnership idea for {name.split()[0]}",
                f"Exploring a collab — your content caught our eye",
                f"A new partnership opportunity — just for you",
            ]
            _bodies = [
                (
                    f"Hi {name.split()[0]},\n\n"
                    f"I came across your content and think there's a great fit between your audience and our brand. "
                    f"We're selectively partnering with creators like you for an upcoming campaign.\n\n"
                    f"Would you be open to a quick chat about working together?\n\nBest,"
                ),
                (
                    f"Hey {name.split()[0]},\n\n"
                    f"I'm reaching out because we're building a creator campaign and your work stood out to us. "
                    f"We'd love to explore a collaboration — our budget is flexible and the brief is lightweight.\n\n"
                    f"Interested in learning more?\n\nBest,"
                ),
                (
                    f"Hi {name.split()[0]},\n\n"
                    f"We're a brand looking to partner with a small group of creators for an authentic campaign. "
                    f"Based on your content style and audience, we think you'd be a natural fit.\n\n"
                    f"Would you have 15 minutes for a quick call?\n\nBest,"
                ),
                (
                    f"Hey {name.split()[0]},\n\n"
                    f"Love what you've been putting out lately. We're reaching out to a select group of creators "
                    f"about a paid partnership — great creative control, fair compensation.\n\n"
                    f"Worth a conversation?\n\nBest,"
                ),
            ]
            subj_idx = (hash(cid) & 0xFFFF) % len(_subjects)
            body_idx = (hash(cid) & 0xFF) % len(_bodies)

            # --- Actions (sent emails) ---
            if sent_count > 0:
                action_at = last_sent or ts(rng.randint(14, 45))
                payload_dict = {
                    "to": email,
                    "from": "outreach@example.com",
                    "subject": _subjects[subj_idx],
                    "body": _bodies[body_idx],
                }
                db.execute(
                    "INSERT OR IGNORE INTO actions"
                    "(id, creator, kind, version, payload, hash, status, created_at) "
                    "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
                    ("RC-" + uuid.uuid4().hex[:12], cid, "initial", 1,
                     json.dumps(payload_dict), fp(payload_dict), "sent", action_at),
                )

            # --- Pending actions (~25%) for inbox content ---
            if stage not in ("closed_won", "closed_lost") and rng.random() < 0.25:
                pending_kind = "initial" if sent_count == 0 else "reply"
                pending_subj = _subjects[(subj_idx + 1) % len(_subjects)]
                pending_body = _bodies[(body_idx + 1) % len(_bodies)]
                pending_payload = {
                    "to": email,
                    "from": "outreach@example.com",
                    "subject": pending_subj,
                    "body": pending_body,
                }
                db.execute(
                    "INSERT OR IGNORE INTO actions"
                    "(id, creator, kind, version, payload, hash, status, created_at) "
                    "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
                    ("RC-" + uuid.uuid4().hex[:12], cid, pending_kind, 1,
                     json.dumps(pending_payload), fp(pending_payload), "pending",
                     now_dt.isoformat()),
                )

            # --- Events (inbound replies) ---
            if last_inbound:
                evt_id = "EVT-" + uuid.uuid4().hex[:12]
                evt_payload = {
                    "id": evt_id,
                    "from": email,
                    "subject": "Re: Campaign Partnership Opportunity",
                    "body": "Hi! Thanks for reaching out. I'd love to learn more about this.",
                    "labels": ["interested"],
                    "confidence": round(rng.uniform(0.85, 0.99), 2),
                    "received_at": last_inbound,
                    "evidence": "Creator expressed interest in collaboration",
                }
                db.execute(
                    "INSERT OR IGNORE INTO events(id, creator, received_at, payload) "
                    "VALUES(?, ?, ?, ?)",
                    (evt_id, cid, last_inbound, json.dumps(evt_payload)),
                )

            # --- Negotiation records ---
            neg_agreed_amount: float | None = None
            if stage in ("negotiating", "meeting", "contracting", "closed_won"):
                neg_id = "NEG-" + uuid.uuid4().hex[:12]
                budget = float(rng.randint(2000, 15000))
                neg_created = ts(rng.randint(10, 25))

                if stage == "negotiating":
                    neg_status = rng.choice(["open", "quote_received", "counter_sent", "revised_received"])
                    neg_updated = ts(rng.randint(7, 14) if is_overdue else rng.randint(1, 6))
                elif stage == "meeting":
                    neg_status = rng.choice(["open", "quote_received"])
                    neg_updated = ts(rng.randint(5, 10))
                else:  # contracting / closed_won
                    neg_status = "agreed"
                    neg_updated = ts(rng.randint(14, 30))

                db.execute(
                    "INSERT OR IGNORE INTO negotiations"
                    "(id, creator, status, budget_limit, budget_currency, "
                    "auto_approve_pct, escalation_pct, created_at, updated_at) "
                    "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (neg_id, cid, neg_status, budget, "USD", 1.0, 2.0, neg_created, neg_updated),
                )

                # Negotiation rounds — fix ordering: use a fixed base so seq=1 is always oldest
                num_rounds = rng.randint(1, 3) if stage == "negotiating" else rng.randint(2, 4)
                round_states = ["quote", "counter", "revised", "agreed"]
                neg_base_days = rng.randint(num_rounds * 2 + 2, 20)
                for seq in range(1, num_rounds + 1):
                    rstate = round_states[min(seq - 1, len(round_states) - 1)]
                    if seq == num_rounds and neg_status == "agreed":
                        rstate = "agreed"
                    amount = float(rng.randint(500, int(budget)))
                    if rstate == "agreed":
                        neg_agreed_amount = amount
                    actor = "creator" if seq % 2 == 1 else owner
                    # Each subsequent round is strictly more recent (fewer days back)
                    round_at = ts(max(1, neg_base_days - (seq - 1) * 2))
                    db.execute(
                        "INSERT OR IGNORE INTO negotiation_rounds"
                        "(id, negotiation, seq, state, amount, currency, actor, notes, evidence, created_at) "
                        "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        ("NR-" + uuid.uuid4().hex[:12], neg_id, seq, rstate,
                         amount, "USD", actor, f"Round {seq}", "", round_at),
                    )

            # --- Meeting records ---
            if stage == "meeting":
                mtg_id = "MTG-" + uuid.uuid4().hex[:12]
                mtg_proposed = ts(rng.randint(7, 14) if is_overdue else rng.randint(1, 6))
                mtg_status = rng.choice(["proposed", "confirmed"])
                confirmed_slot = future_ts(rng.randint(2, 7)) if mtg_status == "confirmed" else None
                db.execute(
                    "INSERT OR IGNORE INTO meetings"
                    "(id, creator, status, proposed_at, confirmed_slot) "
                    "VALUES(?, ?, ?, ?, ?)",
                    (mtg_id, cid, mtg_status, mtg_proposed, confirmed_slot),
                )
                # Proposed slots
                for _ in range(2):
                    slot = future_ts(rng.randint(2, 14))
                    db.execute(
                        "INSERT OR IGNORE INTO meeting_slots VALUES(?, ?)", (mtg_id, slot)
                    )

            # --- Contract records ---
            if stage in ("contracting", "closed_won"):
                ctr_id = "CTR-" + uuid.uuid4().hex[:12]
                ctr_created = ts(rng.randint(14, 30))
                # Use the negotiated agreed amount so contract matches the negotiation
                amount = neg_agreed_amount if neg_agreed_amount is not None else float(rng.randint(500, 10000))

                if stage == "closed_won":
                    ctr_status = rng.choice(["signed", "verified"])
                    sent_at_ctr = ts(rng.randint(21, 35))
                    signed_at = ts(rng.randint(7, 21))
                    verified_at = ts(rng.randint(1, 7)) if ctr_status == "verified" else None
                else:
                    ctr_status = rng.choice(["draft", "sent", "viewed"])
                    sent_at_ctr = ts(rng.randint(7, 21)) if ctr_status in ("sent", "viewed") else None
                    signed_at = None
                    verified_at = None

                db.execute(
                    "INSERT OR IGNORE INTO contracts"
                    "(id, creator, kind, status, amount, currency, "
                    "sent_at, signed_at, verified_at, created_at) "
                    "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (ctr_id, cid, "contract", ctr_status, amount, "USD",
                     sent_at_ctr, signed_at, verified_at, ctr_created),
                )

            created_total += 1

    db.commit()

    # Return summary
    total_in_db = db.execute(
        "SELECT COUNT(*) FROM creators WHERE batch='TEAM-SIM'"
    ).fetchone()[0]
    stage_rows = db.execute(
        "SELECT stage, COUNT(*) as cnt FROM creators WHERE batch='TEAM-SIM' GROUP BY stage"
    ).fetchall()
    owner_rows = db.execute(
        "SELECT owner, COUNT(*) as cnt FROM creators WHERE batch='TEAM-SIM' GROUP BY owner"
    ).fetchall()

    return {
        "created": created_total,
        "total_in_db": total_in_db,
        "team_members": team,
        "db_stage_distribution": {r["stage"]: r["cnt"] for r in stage_rows},
        "owner_distribution": {r["owner"]: r["cnt"] for r in owner_rows},
    }
