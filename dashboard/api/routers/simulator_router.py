import asyncio
import json
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter
from pydantic import BaseModel

from api import deps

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
            payload = {
                "to": c.get("email", f"{cid}@example.com"),
                "from": "outreach@example.com",
                "subject": f"Partnership Opportunity - Campaign {result.get('campaign_id', 'SIM')}",
                "body": f"Hi {c.get('greeting_name', c.get('handle', 'there'))},\n\n"
                        f"We'd love to collaborate with you on an upcoming campaign. "
                        f"Based on your content in {c.get('category', 'your niche')}, "
                        f"we think you'd be a great fit.\n\n"
                        f"Would you be interested in learning more?\n\nBest regards",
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
