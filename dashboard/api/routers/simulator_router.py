import asyncio
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class SimRequest(BaseModel):
    campaign_id: str = "SIM-DASH"
    num_creators: int = 50
    budget_per_creator: float = 5000.0
    seed: int = 42
    temporal: bool = False
    duration_days: int = 60


@router.post("/run")
async def run_simulation(req: SimRequest):
    """Run campaign simulation. Uses asyncio.to_thread to avoid blocking."""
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
    # Return summary + eval counts (not the full dataset which can be huge)
    return {
        "campaign_id": result["campaign_id"],
        "summary": result["summary"],
        "eval_counts": {k: len(v) for k, v in result.get("eval_data", {}).items()},
        "daily_events_count": len(result.get("daily_events", [])),
    }
