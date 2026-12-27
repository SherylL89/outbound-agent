from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from api.deps import get_negotiator

router = APIRouter()


class OpenRequest(BaseModel):
    creator: str
    budget_limit: float
    budget_currency: str = "USD"
    auto_approve_pct: float = 1.0
    escalation_pct: float = 2.0


class QuoteRequest(BaseModel):
    amount: float
    currency: str
    actor: str
    notes: str = ""
    evidence: str = ""


class CounterRequest(BaseModel):
    amount: float
    currency: str
    actor: str
    notes: str = ""


class ActionRequest(BaseModel):
    actor: str
    reason: str = ""
    evidence: str = ""


@router.get("")
def list_negotiations():
    neg = get_negotiator()
    rows = [
        dict(r) for r in neg.p.db.execute("SELECT * FROM negotiations ORDER BY updated_at DESC")
    ]
    return rows


@router.get("/{negotiation_id}")
def get_negotiation(negotiation_id: str):
    try:
        return get_negotiator().status(negotiation_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/creator/{creator_id}")
def get_for_creator(creator_id: str):
    neg = get_negotiator()
    row = neg.p.db.execute(
        "SELECT * FROM negotiations WHERE creator=? ORDER BY updated_at DESC LIMIT 1",
        (creator_id,)
    ).fetchone()
    if row:
        return neg.status(dict(row)["id"])
    return None


@router.post("")
def open_negotiation(req: OpenRequest):
    try:
        neg = get_negotiator()
        existing = neg.active_for_creator(req.creator)
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Active negotiation already exists for this creator: {existing['id']}",
            )
        return neg.open(
            req.creator, req.budget_limit, req.budget_currency,
            req.auto_approve_pct, req.escalation_pct,
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not open negotiation: {str(e)}")


@router.post("/{negotiation_id}/quote")
def record_quote(negotiation_id: str, req: QuoteRequest):
    try:
        return get_negotiator().record_quote(
            negotiation_id, req.amount, req.currency, req.actor, req.notes, req.evidence,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{negotiation_id}/counter")
def send_counter(negotiation_id: str, req: CounterRequest):
    try:
        return get_negotiator().send_counter(
            negotiation_id, req.amount, req.currency, req.actor, req.notes,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{negotiation_id}/agree")
def agree(negotiation_id: str, req: ActionRequest):
    try:
        return get_negotiator().agree(negotiation_id, req.actor, req.evidence)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{negotiation_id}/escalate")
def escalate(negotiation_id: str, req: ActionRequest):
    try:
        return get_negotiator().escalate(negotiation_id, req.actor, req.reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{negotiation_id}/close")
def close(negotiation_id: str, req: ActionRequest):
    try:
        return get_negotiator().close(negotiation_id, req.actor, req.reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
