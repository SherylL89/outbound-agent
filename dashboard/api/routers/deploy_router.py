from fastapi import APIRouter
from pydantic import BaseModel
from api.deps import get_config_path

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent.parent))
from deploy import validate_config

router = APIRouter()


class ValidateRequest(BaseModel):
    config_path: str = ""


@router.post("/validate")
def validate(req: ValidateRequest):
    path = req.config_path or get_config_path()
    errors = validate_config(path)
    return {"valid": len(errors) == 0, "errors": errors, "config_path": path}
