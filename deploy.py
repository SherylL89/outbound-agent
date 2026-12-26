"""CLI for deployment operations: validate config, init DB, run evals, export.

Usage:
    python deploy.py validate <config_path>
    python deploy.py init-db --db <db_path> --config <config_path>
    python deploy.py eval --eval-dir <dir> [--threshold track=value ...]
    python deploy.py export --db <db_path> --config <config_path> --output-dir <dir>
"""
import json
import sys
from pathlib import Path

REQUIRED_CONFIG_KEYS = {
    'mode': str,
    'timezone': str,
    'mailbox': str,
    'approvers': list,
    'holidays': list,
    'check_hours': list,
    'followup_business_days': int,
    'allowed_recipients': list,
    'connections': dict,
    'slack_channel': str,
}


def validate_config(path: str) -> list[str]:
    """Validate a deployment config file. Returns list of errors (empty if valid)."""
    path = Path(path)
    errors = []
    if not path.exists():
        return [f'Config file not found: {path}']
    try:
        config = json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        return [f'Invalid JSON: {e}']

    for key, expected_type in REQUIRED_CONFIG_KEYS.items():
        if key not in config:
            errors.append(f'Missing required key: {key}')
        elif not isinstance(config[key], expected_type):
            errors.append(f'Key {key} must be {expected_type.__name__}, got {type(config[key]).__name__}')

    if 'mode' in config and config['mode'] not in ('pilot', 'production', 'paused'):
        errors.append(f'Invalid mode: {config["mode"]}')
    if 'connections' in config and isinstance(config['connections'], dict):
        for conn, val in config['connections'].items():
            if not isinstance(val, bool):
                errors.append(f'Connection {conn} must be boolean')

    return errors


def init_db(db_path: str, config_path: str) -> dict:
    """Initialize all database tables from all modules."""
    config = json.loads(Path(config_path).read_text(encoding='utf-8'))

    from pilot import Pilot
    p = Pilot(db_path, config)

    from tracker import Tracker
    Tracker(p)

    from negotiator import Negotiator
    Negotiator(p)

    from meetings import MeetingTracker
    MeetingTracker(p)

    from contracts import ContractManager
    ContractManager(p)

    # Count tables
    tables = [r[0] for r in p.db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()]

    return {'db_path': db_path, 'tables': tables, 'count': len(tables)}


def run_evals(eval_dir: str, thresholds: dict) -> dict:
    """Run eval_runner with rule-based extractors."""
    from eval_runner import run_eval, _default_classifier, _default_extractor
    report = run_eval(
        Path(eval_dir),
        classifier=_default_classifier,
        extractor=_default_extractor,
        thresholds=thresholds,
    )
    return {'passed': report.passed, 'summary': report.summary}


def export_all(db_path: str, config_path: str, output_dir: str) -> dict:
    """Export Pilot + Tracker data to CSV."""
    config = json.loads(Path(config_path).read_text(encoding='utf-8'))
    from pilot import Pilot
    p = Pilot(db_path, config)
    return p.export(output_dir)


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Deployment operations')
    sub = parser.add_subparsers(dest='command')

    val = sub.add_parser('validate', help='Validate config file')
    val.add_argument('config', help='Path to config JSON')

    init = sub.add_parser('init-db', help='Initialize database')
    init.add_argument('--db', required=True, help='Database file path')
    init.add_argument('--config', required=True, help='Config file path')

    ev = sub.add_parser('eval', help='Run evaluation suite')
    ev.add_argument('--eval-dir', required=True, help='Eval directory')
    ev.add_argument('--threshold', nargs='*', default=[], help='track=value')

    exp = sub.add_parser('export', help='Export data')
    exp.add_argument('--db', required=True, help='Database file path')
    exp.add_argument('--config', required=True, help='Config file path')
    exp.add_argument('--output-dir', required=True, help='Output directory')

    args = parser.parse_args()

    if args.command == 'validate':
        errors = validate_config(args.config)
        if errors:
            print('Validation FAILED:')
            for e in errors:
                print(f'  - {e}')
            sys.exit(1)
        else:
            print('Config valid.')

    elif args.command == 'init-db':
        result = init_db(args.db, args.config)
        print(f'Initialized {result["count"]} tables: {", ".join(result["tables"])}')

    elif args.command == 'eval':
        thresholds = {}
        for t in args.threshold:
            key, val = t.split('=')
            thresholds[key] = float(val)
        result = run_evals(args.eval_dir, thresholds)
        print(json.dumps(result, indent=2))
        sys.exit(0 if result['passed'] else 1)

    elif args.command == 'export':
        result = export_all(args.db, args.config, args.output_dir)
        print(f'Exported to {result["exported"]}')

    else:
        parser.print_help()


if __name__ == '__main__':
    main()
