"""JSONL eval runner for CI gating.

Loads golden evaluation datasets, scores classifier and extractor callables,
and reports pass rates with configurable thresholds. Exits non-zero on failure.
"""
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional


@dataclass
class EvalExample:
    """Single evaluation example from a JSONL file."""
    id: str
    input: str
    expected: dict
    tags: list = field(default_factory=list)


@dataclass
class EvalResult:
    """Result of scoring one eval track."""
    track: str
    total: int
    correct: int
    pass_rate: float
    failures: list = field(default_factory=list)
    by_tag: dict = field(default_factory=dict)


@dataclass
class EvalReport:
    """Aggregate report across all eval tracks."""
    results: list
    passed: bool
    summary: dict = field(default_factory=dict)


def load_jsonl(path: Path) -> list[EvalExample]:
    """Load eval examples from a JSONL file."""
    examples = []
    with open(path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            data = json.loads(line)
            examples.append(EvalExample(
                id=data.get('id', f'{path.stem}:{line_num}'),
                input=data['input'],
                expected=data['expected'],
                tags=data.get('tags', []),
            ))
    return examples


def score_classification(
    examples: list[EvalExample],
    classifier_fn: Callable[[str], str],
    track: str = 'classification',
) -> EvalResult:
    """Score a classifier on exact label match.

    classifier_fn(text) -> label string.
    Expected format: {"label": "interested"}.
    """
    correct = 0
    failures = []
    tag_counts: dict[str, dict] = {}

    for ex in examples:
        predicted = classifier_fn(ex.input)
        expected_label = ex.expected.get('label', '')
        is_correct = predicted == expected_label

        if is_correct:
            correct += 1
        else:
            failures.append({
                'id': ex.id,
                'expected': expected_label,
                'predicted': predicted,
            })

        for tag in ex.tags:
            if tag not in tag_counts:
                tag_counts[tag] = {'total': 0, 'correct': 0}
            tag_counts[tag]['total'] += 1
            if is_correct:
                tag_counts[tag]['correct'] += 1

    total = len(examples)
    by_tag = {
        tag: {**counts, 'pass_rate': counts['correct'] / counts['total'] if counts['total'] else 0}
        for tag, counts in tag_counts.items()
    }

    return EvalResult(
        track=track,
        total=total,
        correct=correct,
        pass_rate=correct / total if total else 0,
        failures=failures,
        by_tag=by_tag,
    )


def score_extraction(
    examples: list[EvalExample],
    extractor_fn: Callable[[str], Optional[dict]],
    track: str = 'extraction',
    amount_tolerance: float = 0.05,
) -> EvalResult:
    """Score an extractor on amount (within tolerance), currency, and scope.

    extractor_fn(text) -> {"amount": float, "currency": str, "scope": str} or None.
    Expected format: {"amount": 5000.0, "currency": "USD", "scope": "reel_tiktok_bundle"}.
    """
    correct = 0
    failures = []
    tag_counts: dict[str, dict] = {}

    for ex in examples:
        predicted = extractor_fn(ex.input)
        is_correct = False

        if predicted is None and ex.expected.get('amount') is None:
            is_correct = True
        elif predicted is not None and ex.expected.get('amount') is not None:
            expected_amount = ex.expected['amount']
            predicted_amount = predicted.get('amount', 0)
            amount_ok = abs(predicted_amount - expected_amount) <= amount_tolerance * expected_amount
            currency_ok = predicted.get('currency') == ex.expected.get('currency')
            scope_ok = predicted.get('scope') == ex.expected.get('scope') if 'scope' in ex.expected else True
            is_correct = amount_ok and currency_ok and scope_ok
            if not is_correct:
                failures.append({
                    'id': ex.id,
                    'expected': ex.expected,
                    'predicted': predicted,
                    'checks': {'amount': amount_ok, 'currency': currency_ok, 'scope': scope_ok},
                })
        else:
            failures.append({
                'id': ex.id,
                'expected': ex.expected,
                'predicted': predicted,
                'reason': 'null mismatch',
            })

        if is_correct:
            correct += 1

        for tag in ex.tags:
            if tag not in tag_counts:
                tag_counts[tag] = {'total': 0, 'correct': 0}
            tag_counts[tag]['total'] += 1
            if is_correct:
                tag_counts[tag]['correct'] += 1

    total = len(examples)
    by_tag = {
        tag: {**counts, 'pass_rate': counts['correct'] / counts['total'] if counts['total'] else 0}
        for tag, counts in tag_counts.items()
    }

    return EvalResult(
        track=track,
        total=total,
        correct=correct,
        pass_rate=correct / total if total else 0,
        failures=failures,
        by_tag=by_tag,
    )


def run_eval(
    eval_dir: Path,
    classifier: Optional[Callable] = None,
    extractor: Optional[Callable] = None,
    thresholds: Optional[dict] = None,
) -> EvalReport:
    """Run all eval tracks in a directory and check pass rates.

    eval_dir should contain JSONL files named by track:
      - classification.jsonl -> scored with score_classification
      - extraction.jsonl -> scored with score_extraction
      - *_classification.jsonl -> scored with score_classification
      - *_extraction.jsonl -> scored with score_extraction

    thresholds: {"classification": 0.80, "extraction": 0.70}
    """
    thresholds = thresholds or {}
    eval_dir = Path(eval_dir)
    results = []

    if not eval_dir.exists():
        return EvalReport(results=[], passed=True, summary={'note': 'No eval directory found'})

    for path in sorted(eval_dir.glob('*.jsonl')):
        examples = load_jsonl(path)
        if not examples:
            continue

        track_name = path.stem
        if track_name.endswith('_classification') or track_name == 'classification':
            if classifier:
                result = score_classification(examples, classifier, track=track_name)
                results.append(result)
        elif track_name.endswith('_extraction') or track_name == 'extraction':
            if extractor:
                result = score_extraction(examples, extractor, track=track_name)
                results.append(result)

    # Check thresholds
    passed = True
    summary = {}
    for result in results:
        threshold_key = 'classification' if 'classification' in result.track else 'extraction'
        threshold = thresholds.get(threshold_key, 0)
        track_passed = result.pass_rate >= threshold
        if not track_passed:
            passed = False
        summary[result.track] = {
            'pass_rate': round(result.pass_rate, 4),
            'threshold': threshold,
            'passed': track_passed,
            'total': result.total,
            'correct': result.correct,
        }

    return EvalReport(results=results, passed=passed, summary=summary)


_OPT_OUT = re.compile(
    r"\b(?:unsubscribe(?:\s+(?:me|us|this address|from)|(?=[.!?,\s]*$))"
    r"|(?:remove|take)\s+(?:me|us|my email(?: address)?|this address)\s+(?:from|off)\b"
    r"[^.!?\n]*(?:list|mailing|database|campaign|outreach)"
    r"|(?:do not|don't|never)\s+(?:contact|email|message|reach out to)\s+(?:me|us)"
    r"|stop\s+(?:emailing|contacting|messaging|sending (?:me |us )?(?:emails?|messages?|follow-ups?))"
    r"|no (?:more|further) (?:emails?|contact|messages?))\b"
)


def _default_classifier(text: str) -> str:
    """Classify the current reply, giving sender intent priority over topic words."""
    from extractor import rule_based_extract

    current = re.split(r"(?im)^\s*(?:On .+ wrote:|[- ]*Original Message[- ]*$)", text)[0]
    lower = '\n'.join(line for line in current.splitlines()
                      if not line.lstrip().startswith('>')).casefold().replace('’', "'").strip()
    # Don't treat a footer link or a negated request as a direct instruction.
    for line in lower.splitlines():
        request = re.sub(r"\b(?:don't|do not|never) (?:unsubscribe|remove|take)\b", "", line)
        request = re.sub(r"\b(?:click|tap|link) (?:here )?to unsubscribe\b", "", request)
        if _OPT_OUT.search(request) or re.search(r'请勿再联系|不要再发邮件|退订邮件', request):
            return 'unsubscribe'

    if re.search(r'\b(?:bounce[ds]?|undeliverable|mailer-daemon|delivery (?:failed|failure)|'
                 r'recipient (?:unknown|address rejected)|5\.1\.1|mailbox unavailable)\b', lower):
        return 'bounce'
    if re.search(r"\b(?:out of (?:the )?office|ooo|on vacation|away (?:from|on|until|through))\b", lower):
        return 'out_of_office'
    reply = lower
    lower = ' '.join(lower.split())
    if re.search(r'(?:无法|不能|暂不|不再)(?:继续)?(?:推进|合作|接受|考虑)', lower):
        return 'declined'
    if re.search(r"\b(?:decline|pass on|(?:will|'ll) pass(?=[.,! ]|$)|no thanks?|not interested|not taking on|"
                 r"(?:not|isn't|is not) (?:quite )?(?:the right|a good|a) fit|"
                 r"(?:don't|do not) (?:feel|think).{0,70}\bfit|"
                 r"(?:does not|doesn't|don't) (?:participate|engage) in paid|"
                 r"(?:wouldn't|won't|would not) be possible|"
                 r"(?:unable|won't be able) to (?:take|participate|proceed)|"
                 r"(?:decided|chosen) not to (?:pursue|proceed|move forward))\b", lower):
        return 'declined'

    # Sharing rates and offering a single actionable price are distinct.
    if (rule_based_extract(reply, 'eval') is not None
            or re.search(r'\b(?:rates? (?:are|below)|here are (?:my|our|the) rates|'
                         r'my rate card|my pricing is|asking prices below|'
                         r'(?:see|attached|sharing).{0,40}rates? (?:here|attached|below|for))\b', lower)
            or (re.search(r'\b\d+(?:[.,]\d+)?k\b', lower)
                and re.search(r'\b(?:rates?|fees?|pricing|shorts?|reels?|tiktok|cross.post)\b', lower)
                and 'budget' not in lower)):
        return 'rates_received'
    if 'fully booked' in lower:
        return 'declined'
    if re.search(r'\b(?:schedule|reschedule|move|book|arrange|jump on|hop on|'
                 r'invite|discuss|set up|available for|can we|could we)\b.{0,75}'
                 r'\b(?:meeting|call|zoom|google meet|time slots?)\b|'
                 r'\b(?:zoom|meeting|calendar) invite\b|\btime slots?\b', lower):
        return 'meeting_request'
    if re.search(r'\b(?:interested|love to|sounds (?:great|interesting)|count me in|'
                 r'happy to (?:explore|move forward|discuss (?:a |the )?(?:potential )?(?:collaboration|partnership))|excited to (?:learn|work|join)|'
                 r'love the opportunity|opportunity (?:for a collaboration|to collaborate)|'
                 r'keen to|great (?:fit|alignment)|strong fit|'
                 r'work(?:s)? (?:very )?well for (?:me|us|my)|'
                 r'available for (?:the |this )?.{0,40}campaign)\b', lower):
        return 'interested'
    return 'uncertain'


def _default_extractor(text: str) -> Optional[dict]:
    """Simple rule-based extractor for CI use."""
    from extractor import extract_primary_quote
    result = extract_primary_quote(text)
    if result is None:
        return None
    return {
        'amount': result[0],
        'currency': result[1],
        'scope': result[2],
    }


def main():
    """CLI entry point."""
    import argparse
    parser = argparse.ArgumentParser(description='Run evaluation suite')
    parser.add_argument('--eval-dir', required=True, help='Directory containing JSONL eval files')
    parser.add_argument('--threshold', nargs='*', default=[], help='track=value pairs, e.g. classification=0.80')
    args = parser.parse_args()

    thresholds = {}
    for t in args.threshold:
        key, val = t.split('=')
        thresholds[key] = float(val)

    report = run_eval(
        Path(args.eval_dir),
        classifier=_default_classifier,
        extractor=_default_extractor,
        thresholds=thresholds,
    )

    print(json.dumps(report.summary, indent=2))
    for result in report.results:
        status = 'PASS' if report.summary.get(result.track, {}).get('passed', True) else 'FAIL'
        print(f'  [{status}] {result.track}: {result.correct}/{result.total} ({result.pass_rate:.1%})')
        if result.failures:
            print(f'    Failures: {len(result.failures)}')
            for f in result.failures[:5]:
                print(f'      {f["id"]}: expected={f.get("expected")}, got={f.get("predicted")}')

    sys.exit(0 if report.passed else 1)


if __name__ == '__main__':
    main()
