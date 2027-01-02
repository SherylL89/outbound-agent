import uuid
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from api.deps import get_pilot

WORKFLOW_STAGES = [
    "sourced", "outreach_sent", "replied", "negotiating",
    "meeting", "contracting", "closed_won", "closed_lost",
]

_STAGE_NEXT_ACTION = {
    "sourced": "Send initial outreach email",
    "outreach_sent": "Await reply",
    "replied": "Review reply and recommend next step",
    "negotiating": "Send counter offer",
    "meeting": "Schedule meeting",
    "contracting": "Draft and send contract",
    "closed_won": "Closed – no action needed",
    "closed_lost": "Closed – no action needed",
}


def _compute_workflow_stage(creator: dict, neg: dict | None, meeting_active: bool, contracts: list) -> str:
    """Map backend state to one of the 8 workflow stages."""
    stage = creator["stage"]
    if stage == "closed":
        has_signed = any(c["status"] in ("signed", "verified") for c in contracts)
        return "closed_won" if has_signed else "closed_lost"
    # Contract fully verified → closed_won (regardless of creator.stage)
    if any(c["kind"] == "contract" and c["status"] == "verified" for c in contracts):
        return "closed_won"
    if neg and neg["status"] == "agreed":
        return "contracting"
    if any(c["kind"] == "contract" and c["status"] != "expired" for c in contracts):
        return "contracting"
    if meeting_active:
        return "meeting"
    if neg and neg["status"] not in ("agreed", "closed"):
        return "negotiating"
    if creator.get("last_inbound") or stage in ("reply_received", "review_needed"):
        return "replied"
    if creator["sent_count"] > 0:
        return "outreach_sent"
    return "sourced"


def _enrich_creators(creators: list, db) -> list:
    """Add workflow_stage, last_activity_at, days_since_activity, reply_count to each creator dict."""
    if not creators:
        return []

    ids = [c["id"] for c in creators]
    ph = ",".join("?" * len(ids))

    # Latest negotiation per creator (most recent updated_at)
    neg_rows = db.execute(
        f"SELECT * FROM negotiations WHERE creator IN ({ph}) ORDER BY creator, updated_at DESC",
        ids,
    ).fetchall()
    neg_map: dict = {}
    for r in neg_rows:
        d = dict(r)
        if d["creator"] not in neg_map:
            neg_map[d["creator"]] = d

    # Active meetings (proposed/confirmed) — just need presence + latest proposed_at
    mtg_rows = db.execute(
        f"SELECT creator, MAX(proposed_at) as last_mtg_at FROM meetings "
        f"WHERE creator IN ({ph}) AND status IN ('proposed', 'confirmed') GROUP BY creator",
        ids,
    ).fetchall()
    meeting_map: dict = {r["creator"]: r["last_mtg_at"] for r in mtg_rows}

    # Latest meeting activity per creator (any status, for last_activity_at)
    all_mtg_rows = db.execute(
        f"SELECT creator, MAX(COALESCE(confirmed_slot, proposed_at)) as last_mtg_act "
        f"FROM meetings WHERE creator IN ({ph}) GROUP BY creator",
        ids,
    ).fetchall()
    mtg_activity_map: dict = {r["creator"]: r["last_mtg_act"] for r in all_mtg_rows}

    # Contracts per creator
    ctr_rows = db.execute(
        f"SELECT * FROM contracts WHERE creator IN ({ph})", ids
    ).fetchall()
    ctr_map: dict = {}
    for r in ctr_rows:
        d = dict(r)
        ctr_map.setdefault(d["creator"], []).append(d)

    # Reply counts per creator
    reply_rows = db.execute(
        f"SELECT creator, COUNT(*) as reply_count FROM events WHERE creator IN ({ph}) GROUP BY creator",
        ids,
    ).fetchall()
    reply_map: dict = {r["creator"]: r["reply_count"] for r in reply_rows}

    # Latest negotiation round timestamp per creator
    nr_rows = db.execute(
        f"SELECT n.creator, MAX(nr.created_at) as last_round_at "
        f"FROM negotiations n JOIN negotiation_rounds nr ON nr.negotiation=n.id "
        f"WHERE n.creator IN ({ph}) GROUP BY n.creator",
        ids,
    ).fetchall()
    nr_map: dict = {r["creator"]: r["last_round_at"] for r in nr_rows}

    now = datetime.now(timezone.utc)
    result = []

    for c in creators:
        cid = c["id"]
        neg = neg_map.get(cid)
        mtg_active = meeting_map.get(cid) is not None
        contracts = ctr_map.get(cid, [])

        wf_stage = _compute_workflow_stage(c, neg, mtg_active, contracts)

        # Compute last_activity_at as max of all activity timestamps
        candidates = [v for v in [c.get("last_sent"), c.get("last_inbound")] if v]
        if neg and neg.get("updated_at"):
            candidates.append(neg["updated_at"])
        if nr_map.get(cid):
            candidates.append(nr_map[cid])
        if mtg_activity_map.get(cid):
            candidates.append(mtg_activity_map[cid])
        last_activity = max(candidates) if candidates else None

        days_since = None
        if last_activity:
            try:
                la = datetime.fromisoformat(last_activity.replace("Z", "+00:00"))
                if la.tzinfo is None:
                    la = la.replace(tzinfo=timezone.utc)
                days_since = (now - la).days
            except Exception:
                pass

        result.append({
            **c,
            "workflow_stage": wf_stage,
            "next_action": _STAGE_NEXT_ACTION.get(wf_stage, c.get("next_action", "Review status")),
            "last_activity_at": last_activity,
            "days_since_activity": days_since,
            "reply_count": reply_map.get(cid, 0),
        })

    return result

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
def list_creators(
    stage: Optional[str] = Query(None),
    owner: Optional[str] = Query(None),
):
    p = get_pilot()
    db = p.db
    query = "SELECT * FROM creators"
    params: list = []
    if owner:
        query += " WHERE owner=?"
        params.append(owner)
    creators = [dict(r) for r in db.execute(query, params)]
    enriched = _enrich_creators(creators, db)
    if stage:
        enriched = [c for c in enriched if c["workflow_stage"] == stage or c["stage"] == stage]
    return enriched


@router.post("/creators")
def create_creator(req: CreateCreatorRequest):
    p = get_pilot()
    cid = "CR-" + uuid.uuid4().hex[:12]
    p.db.execute(
        "INSERT INTO creators(id, name, email, batch, stage, next_action) "
        "VALUES(?, ?, ?, ?, ?, ?)",
        (cid, req.name, req.email, req.batch, "outreach", "Send initial outreach email"),
    )
    p.db.commit()
    return {"id": cid, "name": req.name, "email": req.email, "batch": req.batch, "stage": "outreach"}


@router.post("/creators/import")
def import_creators(req: ImportRequest):
    p = get_pilot()
    created = []
    for c in req.contacts:
        cid = "CR-" + uuid.uuid4().hex[:12]
        cursor = p.db.execute(
            "INSERT OR IGNORE INTO creators(id, name, email, batch, stage, next_action) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            (cid, c.name, c.email, c.batch, "outreach", "Send initial outreach email"),
        )
        if cursor.rowcount > 0:
            created.append({"id": cid, "name": c.name, "email": c.email})
    p.db.commit()
    return {"count": len(created), "contacts": created}


@router.patch("/creators/{creator_id}/owner")
def assign_owner(creator_id: str, req: AssignOwnerRequest):
    p = get_pilot()
    owner = req.owner or None
    cursor = p.db.execute("UPDATE creators SET owner=? WHERE id=?", (owner, creator_id))
    p.db.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Creator not found")
    return {"id": creator_id, "owner": owner}


@router.get("/creators/{creator_id}")
def get_creator(creator_id: str):
    try:
        p = get_pilot()
        creator = p.creator(creator_id)
        enriched_list = _enrich_creators([creator], p.db)
        enriched = enriched_list[0] if enriched_list else creator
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
        return {**enriched, "actions": actions, "events": events, "milestones": milestones}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/creators/{creator_id}/notes")
def add_note(creator_id: str, req: AddNoteRequest):
    p = get_pilot()
    p.db.execute(
        "INSERT INTO milestones(creator, scope, name, status, evidence) VALUES(?, ?, ?, ?, ?)",
        (creator_id, req.scope, req.name, "noted", req.evidence),
    )
    p.db.commit()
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


@router.get("/dashboard")
def dashboard():
    """Return key CRM metrics in a single call."""
    p = get_pilot()
    db = p.db
    now = datetime.now(timezone.utc)

    creators = [dict(r) for r in db.execute("SELECT * FROM creators")]
    enriched = _enrich_creators(creators, db)

    # Stage counts
    stage_counts: dict = {s: 0 for s in WORKFLOW_STAGES}
    for c in enriched:
        stage_counts[c["workflow_stage"]] += 1

    # Funnel totals
    total = len(enriched)
    sourced_total = stage_counts["sourced"]
    outreach_sent_total = total - sourced_total
    replied_total = sum(stage_counts[s] for s in ("replied", "negotiating", "meeting", "contracting", "closed_won"))
    active_deals = sum(stage_counts[s] for s in ("negotiating", "meeting", "contracting"))
    response_rate = round(replied_total / outreach_sent_total * 100) if outreach_sent_total > 0 else 0

    # Overdue contacts
    overdue = []
    for c in enriched:
        d = c.get("days_since_activity")
        stage = c["workflow_stage"]
        if d is None:
            continue
        if stage in ("outreach_sent", "replied") and d > 3:
            overdue.append({
                "id": c["id"], "name": c["name"], "stage": stage,
                "owner": c["owner"], "days_since_activity": d,
                "last_activity_at": c["last_activity_at"],
            })
        elif stage in ("negotiating", "meeting") and d > 5:
            overdue.append({
                "id": c["id"], "name": c["name"], "stage": stage,
                "owner": c["owner"], "days_since_activity": d,
                "last_activity_at": c["last_activity_at"],
            })

    # Team performance
    team_stats: dict = {}
    for c in enriched:
        owner = c["owner"] or "Unassigned"
        if owner not in team_stats:
            team_stats[owner] = {
                "owner": owner,
                "total": 0,
                "sourced_count": 0,
                "replied_count": 0,
                "active_deals": 0,
                "overdue_count": 0,
            }
        ts = team_stats[owner]
        ts["total"] += 1
        stage = c["workflow_stage"]
        if stage == "sourced":
            ts["sourced_count"] += 1
        if stage in ("replied", "negotiating", "meeting", "contracting", "closed_won"):
            ts["replied_count"] += 1
        if stage in ("negotiating", "meeting", "contracting"):
            ts["active_deals"] += 1
        d = c.get("days_since_activity")
        if d is not None:
            if stage in ("outreach_sent", "replied") and d > 3:
                ts["overdue_count"] += 1
            elif stage in ("negotiating", "meeting") and d > 5:
                ts["overdue_count"] += 1

    team_perf = []
    for ts in team_stats.values():
        outreached = ts["total"] - ts["sourced_count"]
        team_perf.append({
            "owner": ts["owner"],
            "total_contacts": ts["total"],
            "response_rate": round(ts["replied_count"] / outreached * 100) if outreached > 0 else 0,
            "active_deals": ts["active_deals"],
            "overdue_count": ts["overdue_count"],
        })
    team_perf.sort(key=lambda x: x["total_contacts"], reverse=True)

    return {
        "stage_counts": stage_counts,
        "response_rate": response_rate,
        "overdue_contacts": overdue,
        "team_performance": team_perf,
        "funnel": {
            "total": total,
            "outreach_sent": outreach_sent_total,
            "replied": replied_total,
            "active_deals": active_deals,
            "closed_won": stage_counts["closed_won"],
            "closed_lost": stage_counts["closed_lost"],
        },
    }
