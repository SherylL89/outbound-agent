# Creator Outreach Agent

End-to-end AI agent system for influencer outreach, negotiation, and contract management — from first email to signed contract.

## Architecture

```
Next.js 14 (port 3000)  →  FastAPI (port 8000)  →  Python modules  →  SQLite
```

**10 Python modules** (3,854 LOC) handle the full pipeline: email sequences, reply classification, pricing extraction, multi-round negotiation, meeting scheduling, NDA-gated contracts, client reporting, evaluation, simulation, and deployment.

**11 dashboard pages** split into operations UI (overview, creators, inbox, negotiations, meetings, contracts, templates) and monitoring tools (simulator, evaluations, deploy).

## Quick Start

```sh
# Run tests (181 tests)
python3 -m unittest discover -s tests -v

# Run demo
python3 demo.py

# Start the dashboard
cd dashboard/api && pip install -r requirements.txt
DB_PATH=../../campaign.db CONFIG_PATH=../../tests/config.json uvicorn server:app --reload --port 8000

# In another terminal
cd dashboard && npm install && npm run dev
# Open http://localhost:3000
```

## Modules

| Module | Lines | Responsibility |
| --- | --- | --- |
| `pilot.py` | 532 | Central orchestrator, email workflow ledger, multi-tier approval flows |
| `tracker.py` | 257 | Client-facing reporting across 7 entity types, bilingual schema |
| `negotiator.py` | 277 | Multi-round pricing negotiation with budget guardrails and auto-decide |
| `meetings.py` | 187 | Meeting lifecycle: propose, confirm, complete, reschedule, cancel |
| `contracts.py` | 214 | NDA + contract pipeline with NDA gate enforcement |
| `extractor.py` | 248 | Structured pricing extraction from freeform email text |
| `registry.py` | 130 | Per-client email templates with fingerprinting and variable validation |
| `simulator.py` | 1,424 | Realistic test data from real campaign distributions |
| `eval_runner.py` | 301 | JSONL eval runner for CI gating with configurable thresholds |
| `deploy.py` | 156 | Config validation, DB init, eval run, data export CLI |

## Key Design Decisions

- **Human-in-the-loop**: Agent drafts, humans approve. Every external-facing action passes through configurable approval flows before execution.
- **Claim/commit pattern**: Email sends go through 20+ validation checks before granting a send token. Uncertain outcomes held for reconciliation — no automatic retries.
- **Composition over inheritance**: Domain modules (Negotiator, MeetingTracker, ContractManager) wrap Pilot and create their own tables in the shared SQLite database.
- **NDA gate**: Contracts cannot be sent until the creator has a verified NDA — enforced at the domain logic level.
- **Eval closed loop**: Simulator generates test data → eval runner scores against thresholds → CI blocks deployment on failure.

## Dashboard

| Page | Route | Description |
| --- | --- | --- |
| Overview | `/` | Stat cards, stage funnel chart, pending decisions, next actions |
| Creators | `/creators` | Searchable, filterable table with stage badges |
| Creator Detail | `/creators/[id]` | 5 tabs: Overview, Emails, Negotiation, Meetings, Contracts |
| Inbox | `/actions` | Split-view with draft viewer and approve button |
| Negotiations | `/negotiations` | Kanban board by negotiation status |
| Meetings | `/meetings` | List with status badges and scheduling info |
| Contracts | `/contracts` | Pipeline visualization + detail table |
| Templates | `/templates` | Browser with live render preview |
| Simulator | `/simulator` | Config sliders, generate button, result charts |
| Evaluations | `/evals` | Run button, pass rate chart, detail table |
| Deploy | `/deploy` | Config validator, CI pipeline overview |

## CI Pipeline

GitHub Actions runs on push and pull request:

1. Unit tests (181 tests)
2. Simulation (30 creators, temporal mode)
3. Eval runner (classification ≥ 80%, extraction ≥ 70%)
4. Config validation
5. Demo script

## Project Structure

```
├── pilot.py              # Core orchestrator
├── tracker.py            # Client reporting
├── negotiator.py         # Pricing negotiations
├── meetings.py           # Meeting lifecycle
├── contracts.py          # NDA + contract pipeline
├── extractor.py          # Pricing extraction
├── registry.py           # Template management
├── simulator.py          # Test data generation
├── eval_runner.py        # CI evaluation runner
├── deploy.py             # Deployment CLI
├── workflow.py           # Schedule routing
├── demo.py               # Demo script
├── templates/            # Email templates (JSON)
├── tests/                # 181 unit tests
├── docs/                 # Operating model, council briefing
├── .github/workflows/    # CI configuration
└── dashboard/
    ├── api/              # FastAPI server + 9 routers
    │   ├── server.py
    │   ├── deps.py
    │   └── routers/
    └── src/
        ├── app/          # 11 Next.js pages
        ├── components/   # shadcn/ui + layout
        └── lib/          # Types, hooks, API wrapper
```
