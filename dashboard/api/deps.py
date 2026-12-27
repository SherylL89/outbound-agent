"""Shared singleton dependencies for FastAPI server."""
import json
import sys
from pathlib import Path

# Add parent directory to path so we can import the agent modules
_agent_root = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(_agent_root))

from pilot import Pilot
from tracker import Tracker
from negotiator import Negotiator
from meetings import MeetingTracker
from contracts import ContractManager
from registry import TemplateRegistry

_state: dict = {}


def init(db_path: str = None, config_path: str = None):
    """Initialize all module singletons.

    If DATABASE_URL env var is set, uses Postgres (Supabase).
    Otherwise falls back to db_path (SQLite file).
    """
    import os
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    db_target = os.environ.get("DATABASE_URL", db_path)
    p = Pilot(db_target, config)
    # WAL mode for SQLite concurrent reads; no-op on Postgres via adapter
    p.db.execute("PRAGMA journal_mode=WAL")
    _state["pilot"] = p
    _state["tracker"] = Tracker(p)
    _state["negotiator"] = Negotiator(p)
    _state["meetings"] = MeetingTracker(p)
    _state["contracts"] = ContractManager(p)
    _state["registry"] = TemplateRegistry()
    _state["config_path"] = config_path
    _state["db_path"] = db_path


def get_pilot() -> Pilot:
    return _state["pilot"]

def get_tracker() -> Tracker:
    return _state["tracker"]

def get_negotiator() -> Negotiator:
    return _state["negotiator"]

def get_meetings() -> MeetingTracker:
    return _state["meetings"]

def get_contracts() -> ContractManager:
    return _state["contracts"]

def get_registry() -> TemplateRegistry:
    return _state["registry"]

def get_config_path() -> str:
    return _state["config_path"]

def get_db_path() -> str:
    return _state["db_path"]
