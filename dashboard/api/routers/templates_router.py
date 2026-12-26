from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from dataclasses import asdict
from api.deps import get_registry

router = APIRouter()


class RenderRequest(BaseModel):
    client: str
    kind: str
    variables: dict


@router.get("/clients")
def list_clients():
    return get_registry().list_clients()


@router.get("/kinds")
def all_kinds():
    return get_registry().all_kinds()


@router.get("/{client}")
def list_templates(client: str):
    templates = get_registry().list_templates(client)
    return [asdict(t) for t in templates]


@router.post("/render")
def render(req: RenderRequest):
    try:
        return get_registry().render(req.client, req.kind, req.variables)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
