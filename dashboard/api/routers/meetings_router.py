from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from api.deps import get_meetings

router = APIRouter()


class ProposeRequest(BaseModel):
    creator: str
    slots: list[str]


class ConfirmRequest(BaseModel):
    slot: str


class CompleteRequest(BaseModel):
    outcome: str = ""
    pricing_discussed: bool = False
    agreed_terms: dict | None = None


class RescheduleRequest(BaseModel):
    new_slots: list[str]


@router.get("/pending")
def pending():
    return get_meetings().pending()


@router.get("/creator/{creator_id}")
def for_creator(creator_id: str):
    return get_meetings().for_creator(creator_id)


@router.post("")
def propose(req: ProposeRequest):
    try:
        return get_meetings().propose(req.creator, req.slots)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{meeting_id}/confirm")
def confirm(meeting_id: str, req: ConfirmRequest):
    try:
        return get_meetings().confirm(meeting_id, req.slot)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{meeting_id}/complete")
def complete(meeting_id: str, req: CompleteRequest):
    try:
        return get_meetings().complete(
            meeting_id, req.outcome, req.pricing_discussed, req.agreed_terms,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{meeting_id}/no-show")
def no_show(meeting_id: str):
    try:
        return get_meetings().no_show(meeting_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{meeting_id}/reschedule")
def reschedule(meeting_id: str, req: RescheduleRequest):
    try:
        return get_meetings().reschedule(meeting_id, req.new_slots)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{meeting_id}/cancel")
def cancel(meeting_id: str):
    try:
        return get_meetings().cancel(meeting_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
