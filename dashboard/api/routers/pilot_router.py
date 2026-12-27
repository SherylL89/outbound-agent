import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from api.deps import get_pilot

router = APIRouter()


class CreateCreatorRequest(BaseModel):
    name: str
    email: str
    batch: str = "manual"


class ImportContact(BaseModel):
    name: str
    email: str
    batch: str = "import"


class ImportRequest(BaseModel):
    contacts: List[ImportContact]


class AssignOwnerRequest(BaseModel):
    owner: str


class ApproveRequest(BaseModel):
    actor: str = "dashboard"


class AddNoteRequest(BaseModel):
    scope: str = "note"
    name: str
    evidence: str = ""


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
        (cid, req.name, req.email, req.batch, "outreach", "Send initial outreach email"),
    )
    return {"id": cid, "name": req.name, "email": req.email, "batch": req.batch, "stage": "outreach"}


@router.post("/creators/import")
def import_creators(req: ImportRequest):
    p = get_pilot()
    created = []
    for c in req.contacts:
        cid = "CR-" + uuid.uuid4().hex[:12]
        p.db.execute(
            "INSERT OR IGNORE INTO creators(id, name, email, batch, stage, next_action) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            (cid, c.name, c.email, c.batch, "outreach", "Send initial outreach email"),
        )
        created.append({"id": cid, "name": c.name, "email": c.email})
    return {"count": len(created), "contacts": created}


@router.patch("/creators/{creator_id}/owner")
def assign_owner(creator_id: str, req: AssignOwnerRequest):
    p = get_pilot()
    p.db.execute("UPDATE creators SET owner=? WHERE id=?", (req.owner, creator_id))
    return {"id": creator_id, "owner": req.owner}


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


@router.post("/creators/{creator_id}/notes")
def add_note(creator_id: str, req: AddNoteRequest):
    p = get_pilot()
    p.db.execute(
        "INSERT INTO milestones(creator, scope, name, status, evidence) VALUES(?, ?, ?, ?, ?)",
        (creator_id, req.scope, req.name, "noted", req.evidence),
    )
    return {"creator": creator_id, "scope": req.scope, "name": req.name}


@router.get("/actions")
def list_actions(status: Optional[str] = Query(None)):
    actions = get_pilot().snapshot()["actions"]
    if status:
        statuses = status.split(",")
        actions = [a for a in actions if a["status"] in statuses]
    return actions


@router.post("/actions/{action_id}/approve")
def approve_action(action_id: str, req: ApproveRequest):
    try:
        p = get_pilot()
        result = p.approve_action(action_id, req.actor)
        return result
    except (ValueError, KeyError) as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/actions/{action_id}")
def get_action(action_id: str):
    try:
        return get_pilot().action(action_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
