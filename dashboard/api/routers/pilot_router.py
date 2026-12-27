import uuid
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from api.deps import get_pilot

router = APIRouter()


class CreateCreatorRequest(BaseModel):
    name: str
    email: str
    batch: str = "manual"


@router.get("/snapshot")
def snapshot():
    return get_pilot().snapshot()


@router.get("/summary")
def summary():
    return get_pilot().summary()


@router.get("/creators")
def list_creators(stage: Optional[str] = Query(None)):
    creators = get_pilot().snapshot()["creators"]
    if stage:
        creators = [c for c in creators if c["stage"] == stage]
    return creators


@router.post("/creators")
def create_creator(req: CreateCreatorRequest):
    p = get_pilot()
    cid = "CR-" + uuid.uuid4().hex[:12]
    p.db.execute(
        "INSERT INTO creators(id, name, email, batch, stage, next_action) "
        "VALUES(?, ?, ?, ?, ?, ?)",
        (cid, req.name, req.email, req.batch, "outreach", "Send initial pilot email"),
    )
    return {"id": cid, "name": req.name, "email": req.email, "batch": req.batch, "stage": "outreach"}


@router.get("/creators/{creator_id}")
def get_creator(creator_id: str):
    try:
        p = get_pilot()
        creator = p.creator(creator_id)
        actions = [
            dict(r)
            for r in p.db.execute(
                "SELECT * FROM actions WHERE creator=? ORDER BY created_at DESC",
                (creator_id,),
            )
        ]
        events = [
            dict(r)
            for r in p.db.execute(
                "SELECT * FROM events WHERE creator=? ORDER BY received_at DESC",
                (creator_id,),
            )
        ]
        milestones = [
            dict(r)
            for r in p.db.execute(
                "SELECT * FROM milestones WHERE creator=?", (creator_id,)
            )
        ]
        return {**creator, "actions": actions, "events": events, "milestones": milestones}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/actions")
def list_actions(status: Optional[str] = Query(None)):
    actions = get_pilot().snapshot()["actions"]
    if status:
        statuses = status.split(",")
        actions = [a for a in actions if a["status"] in statuses]
    return actions


@router.get("/actions/{action_id}")
def get_action(action_id: str):
    try:
        return get_pilot().action(action_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
