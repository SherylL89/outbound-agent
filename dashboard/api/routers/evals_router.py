import asyncio
from pathlib import Path
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

_agent_root = Path(__file__).resolve().parent.parent.parent.parent


class EvalRequest(BaseModel):
    eval_dir: str = ""
    thresholds: dict = {"classification": 0.80, "extraction": 0.70}


@router.post("/run")
async def run_evals(req: EvalRequest):
    """Run evaluation suite with default classifiers."""
    import sys
    sys.path.insert(0, str(_agent_root))
    from eval_runner import run_eval, _default_classifier, _default_extractor

    eval_dir = req.eval_dir or str(_agent_root / "_eval_output" / "evals")

    def _run():
        report = run_eval(
            Path(eval_dir),
            classifier=_default_classifier,
            extractor=_default_extractor,
            thresholds=req.thresholds,
        )
        return {"passed": report.passed, "summary": report.summary}

    return await asyncio.to_thread(_run)


@router.get("/tracks")
def list_tracks():
    """List available eval JSONL files."""
    eval_dir = _agent_root / "_eval_output" / "evals"
    if not eval_dir.exists():
        return []
    return [p.stem for p in sorted(eval_dir.glob("*.jsonl"))]
