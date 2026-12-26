from fastapi import APIRouter, HTTPException
from api.deps import get_tracker

router = APIRouter()


@router.get("/rows/{kind}")
def get_rows(kind: str):
    try:
        return get_tracker().rows(kind)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/client-summary")
def client_summary():
    return get_tracker().client_summary()
