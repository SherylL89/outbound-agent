from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from api.deps import get_contracts, get_negotiator

router = APIRouter()


class DraftRequest(BaseModel):
    creator: str
    kind: str
    amount: Optional[float] = None
    currency: str = "USD"
    terms: Optional[dict] = None
    template_id: str = ""
    template_fingerprint: str = ""
    negotiation_id: Optional[str] = None


class VerifyRequest(BaseModel):
    actor: str
    evidence: str = ""


@router.get("/creator/{creator_id}")
def lifecycle(creator_id: str):
    return get_contracts().lifecycle(creator_id)


@router.get("/{contract_id}")
def get_contract(contract_id: str):
    try:
        return get_contracts()._get(contract_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("")
def draft(req: DraftRequest):
    try:
        amount = req.amount
        currency = req.currency
        # Auto-fill amount/currency from agreed negotiation if not explicitly provided
        if req.negotiation_id and amount is None:
            neg = get_negotiator().status(req.negotiation_id)
            if neg.get("status") == "agreed" and neg.get("rounds"):
                agreed_round = next(
                    (r for r in reversed(neg["rounds"]) if r["state"] == "agreed"),
                    None,
                )
                if agreed_round:
                    amount = agreed_round["amount"]
                    currency = agreed_round["currency"]
        return get_contracts().draft(
            req.creator, req.kind, amount, currency,
            req.terms, req.template_id, req.template_fingerprint,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{contract_id}/send")
def send(contract_id: str):
    try:
        return get_contracts().send(contract_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{contract_id}/view")
def record_view(contract_id: str):
    try:
        return get_contracts().record_view(contract_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{contract_id}/sign")
def record_signature(contract_id: str):
    try:
        return get_contracts().record_signature(contract_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{contract_id}/verify")
def verify(contract_id: str, req: VerifyRequest):
    try:
        return get_contracts().verify(contract_id, req.actor, req.evidence)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{contract_id}/nudge")
def nudge(contract_id: str):
    try:
        return get_contracts().nudge(contract_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{contract_id}/expire")
def expire(contract_id: str):
    try:
        return get_contracts().expire(contract_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
