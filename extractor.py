"""Structured pricing extraction with validation.

Produces PricingExtract records from freeform email text, validates them,
and bridges to tracker.import_rows('packages', ...) for persistence.
"""
import re
from dataclasses import dataclass, asdict
from typing import Optional

VALID_SCOPES = frozenset({
    'reel_only', 'tiktok_only', 'youtube_short', 'reel_tiktok_bundle',
    'reel_tiktok_yt_bundle', 'youtube_integration', 'youtube_dedicated',
})
VALID_CURRENCIES = frozenset({
    'USD', 'EUR', 'GBP', 'CAD', 'AUD', 'KRW', 'JPY', 'BRL',
})
VALID_BASES = frozenset({'per_post', 'per_package', 'per_platform'})


@dataclass(frozen=True)
class PricingExtract:
    """Validated pricing extraction from creator reply."""
    creator_id: str
    scope: str
    amount: float
    currency: str
    rate_basis: str
    raw_evidence: str
    confidence: float
    revisions_included: Optional[int] = None
    exclusivity_days: Optional[int] = None
    usage_rights: Optional[str] = None
    ig_reel_quote: Optional[float] = None
    tiktok_quote: Optional[float] = None
    youtube_quote: Optional[float] = None
    youtube_format: Optional[str] = None
    bundle_quote: Optional[float] = None
    bundle_platforms: Optional[str] = None
    other_quotes: Optional[str] = None


def validate_extract(ext: PricingExtract) -> list[str]:
    """Return list of validation errors (empty if valid)."""
    errors = []
    if ext.scope not in VALID_SCOPES:
        errors.append(f'Unknown scope: {ext.scope}')
    if ext.currency not in VALID_CURRENCIES:
        errors.append(f'Unknown currency: {ext.currency}')
    if ext.rate_basis not in VALID_BASES:
        errors.append(f'Unknown rate_basis: {ext.rate_basis}')
    if not (0 < ext.amount < 1_000_000):
        errors.append(f'Amount out of range: {ext.amount}')
    if not (0 <= ext.confidence <= 1):
        errors.append(f'Invalid confidence: {ext.confidence}')
    if not ext.raw_evidence.strip():
        errors.append('Missing raw evidence')
    if ext.revisions_included is not None and ext.revisions_included < 0:
        errors.append(f'Negative revisions: {ext.revisions_included}')
    if ext.exclusivity_days is not None and ext.exclusivity_days < 0:
        errors.append(f'Negative exclusivity: {ext.exclusivity_days}')
    for field_name, value in [('ig_reel_quote', ext.ig_reel_quote),
                               ('tiktok_quote', ext.tiktok_quote),
                               ('youtube_quote', ext.youtube_quote),
                               ('bundle_quote', ext.bundle_quote)]:
        if value is not None and value < 0:
            errors.append(f'Negative {field_name}: {value}')
    return errors


def extract_to_tracker_row(ext: PricingExtract, package_id: str) -> dict:
    """Convert PricingExtract to a tracker-compatible packages row.

    Output is suitable for tracker.import_rows('packages', [row], source, as_of).
    Blank values are omitted so tracker's upsert preserves existing data.
    """
    row = {
        'package_id': package_id,
        'creator_id': ext.creator_id,
        'scope': ext.scope.replace('_', ' '),
        'internal_price': ext.amount,
        'internal_currency': ext.currency,
        'rate_status': 'quoted' if ext.confidence >= 0.85 else 'unconfirmed',
    }
    optional = {
        'ig_reel_quote': ext.ig_reel_quote,
        'tiktok_quote': ext.tiktok_quote,
        'youtube_quote': ext.youtube_quote,
        'youtube_format': ext.youtube_format,
        'bundle_quote': ext.bundle_quote,
        'bundle_platforms': ext.bundle_platforms,
        'other_quotes': ext.other_quotes,
    }
    for k, v in optional.items():
        if v is not None:
            row[k] = v
    return row


# ---------------------------------------------------------------------------
# Rule-based extraction for offline/CI use
# ---------------------------------------------------------------------------

_CURRENCY_SYMBOLS = {'$': 'USD', '€': 'EUR', '£': 'GBP', '¥': 'JPY', '₩': 'KRW', 'R$': 'BRL'}
_CODES = '|'.join(sorted(VALID_CURRENCIES))
_NUMBER = r'\d+(?:[.,]\d+)*(?:[kK])?'
_AMOUNT_PATTERN = re.compile(
    rf'(?P<prefix>R\$|[$€£¥₩]|\b(?:{_CODES})\b)\s*(?P<value>{_NUMBER})(?!\w)'
    rf'(?:[ \t]*(?P<explicit>{_CODES})\b)?'
    rf'|(?<!\w)(?P<suffix_value>{_NUMBER})[ \t]*(?P<suffix>R\$|[$€£¥₩]|(?:{_CODES})\b)',
    re.I,
)


def _money(match: re.Match) -> Optional[tuple[float, str]]:
    token = (match['explicit'] or match['prefix'] or match['suffix']).upper()
    currency = _CURRENCY_SYMBOLS.get(token, token)
    raw = match['value'] or match['suffix_value']
    thousands = raw.lower().endswith('k')
    parts = re.split(r'[.,]', raw.rstrip('Kk'))
    if len(parts) > 1 and len(parts[-1]) <= 2:
        fraction = '.' + parts.pop()
    else:
        fraction = ''
    if any(len(group) != 3 for group in parts[1:]):
        return None
    amount = float(''.join(parts) + fraction) * (1000 if thousands else 1)
    return (amount, currency) if 0 < amount < float('inf') else None


def parse_amount(text: str) -> Optional[tuple[float, str]]:
    """Read the first explicit currency amount, including shorthand like €2,5k."""
    match = _AMOUNT_PATTERN.search(text)
    return _money(match) if match else None


def parse_all_amounts(text: str) -> list[tuple[float, str]]:
    return [value for match in _AMOUNT_PATTERN.finditer(text) if (value := _money(match))]


def _expand_shared_currency(text: str) -> str:
    """A rate list can state its currency once, e.g. '8k plus 2k (CAD)'."""
    codes = set(re.findall(rf'\b(?:{_CODES})\b', text.upper()))
    if len(codes) != 1 or re.search(r'[$€£¥₩]', text):
        return text
    code = codes.pop()
    return re.sub(rf'(?<!\w)(\d+(?:[.,]\d+)?k)\b(?!\s*(?:{code}|followers|views|subscribers|impressions)\b)',
                  rf'\1 {code}', text, flags=re.I)


# Keyword-based scope detection
_SCOPE_KEYWORDS = {
    'reel_tiktok_yt_bundle': ['reel', 'tiktok', 'youtube'],
    'reel_tiktok_bundle': ['reel', 'tiktok'],
    'youtube_dedicated': ['dedicated', 'youtube'],
    'youtube_integration': ['integration', 'youtube'],
    'youtube_short': ['youtube short'],
    'tiktok_only': ['tiktok'],
    'reel_only': ['reel'],
}

def detect_scope(text: str) -> Optional[str]:
    """Detect scope from text using keyword matching. Returns best match or None."""
    text = ' '.join(text.split())
    lower = re.sub(r"\byt\b", "youtube", text.lower())
    lower = re.sub(r"\b(?:integrate|integrated|sponsor(?:ed)? segment)\b", "integration", lower)
    lower = re.sub(r"\b(?:devoted entirely|entirely devoted|solely about)\b", "dedicated", lower)
    lower = re.sub(r'\btik tok\b', 'tiktok', lower)
    for scope, keywords in _SCOPE_KEYWORDS.items():
        if all(kw in lower for kw in keywords):
            return scope
    return None


_PRICE_CUE = re.compile(
    r'\b(?:(?P<exclude>previous|old|original|prior|instead of|budget|deposit|'
    r'down payment|add-on|extra|additional|optional|surcharge|for reference)|'
    r'(?P<primary>revised|updated|final|total|combined|all-in|now)|'
    r'(?P<offer>i (?:can offer|charge|can do)|my (?:fee|rate) is))\b'
)


def _primary_offer(text: str, require_primary: bool) -> Optional[tuple[float, str, str]]:
    """Select the primary fee and its context, excluding non-offers."""
    candidates = []
    for paragraph in re.split(r'\n\s*\n', text):
        for sentence in re.split(r'(?<!incl\.)(?<=[.!?;])\s+|\n', paragraph):
            matches = list(_AMOUNT_PATTERN.finditer(sentence))
            if sentence.endswith('?') and re.search(r'\bbudget\b', sentence, re.I) and not re.search(
                r'\b(?:charge|quote|my fee|my rate|our rate)\b', sentence, re.I
            ):
                continue
            for i, match in enumerate(matches):
                parsed = _money(match)
                if not parsed:
                    continue
                # A deposit and the full fee can occur in the same sentence.
                # The nearest cue before the amount determines its role.
                start = matches[i - 1].end() if i else 0
                end = matches[i + 1].start() if i + 1 < len(matches) else len(sentence)
                left = sentence[start:match.start()].lower()
                right = sentence[match.end():end].lower()
                if re.match(r'\s*(?:deposit|down payment|budget|extra|surcharge)\b', right):
                    continue
                if re.match(r'\s*(?:is |was )?(?:a bit |slightly |well |far )?(?:below|under|too low|insufficient)\b', right):
                    continue
                cues = list(_PRICE_CUE.finditer(left))
                role = cues[-1].lastgroup if cues else None
                if role == 'exclude':
                    continue
                priority = 0
                if role == 'primary' or re.match(r'\s*(?:total|combined|all-in)\b', right):
                    priority = 2
                elif role == 'offer' or re.search(r'\b(?:charge|my rate|our rate|standard rate|my fee|my quote|would need|looking at)\b', left):
                    priority = 1
                if i and re.match(r'\s*(?:total|combined|all-in)\b', right):
                    priority = 3
                if re.search(r'\bproposed total\b', sentence, re.I):
                    if i != len(matches) - 1:
                        continue
                    priority = 3
                context = sentence if detect_scope(sentence) else paragraph
                if re.search(r'\b(?:cross.post|additional|extra)\b', sentence, re.I) and detect_scope(sentence):
                    context = re.split(r'\b(?:and|plus)\b(?=.*\b(?:additional|extra)\b)', sentence, flags=re.I)[0]
                candidates.append((priority, parsed, context))

    if not candidates:
        return None
    priority, (amount, currency), context = max(candidates, key=lambda item: item[0])
    if not priority and len(candidates) > 1 and re.search(
        r'\b(?:alternatives|choose one|either|pick one)\b|\d\s+or\s+(?:[A-Z]{3}\s+|[$€£])?\d', text, re.I
    ):
        return None
    if require_primary and re.search(
        r'\b(?:either of|choose between|pick one|one of the following)\b', text, re.I
    ) and priority < 2:
        return None
    if require_primary and len(candidates) > 1:
        # Leave unselected rate menus for review. An explicit agreed total
        # or an individual offer before reference rates can resolve the menu.
        scopes = {detect_scope(context) for _, _, context in candidates} - {None}
        if not priority and (len(scopes) > 1 or len(candidates) >= 3 or
                             re.search(r'\b(?:options|alternatives|rate card|rates below)\b', text, re.I)):
            return None
        if priority and sum(rank == priority for rank, _, _ in candidates) > 1:
            return None
    return amount, currency, context


def _quote_body(text: str) -> str:
    current = re.split(
        r'(?im)^(?:From|Von|De):[^\n]*\n(?:Date|Sent|Datum|Gesendet|Envoyé):', text
    )[0]
    normalized = _expand_shared_currency(current)
    # Rejoin soft wraps within a deliverable, preserving rate-card lines.
    normalized = re.sub(r'(?i)\b(youtube|yt|ig|instagram|tiktok)\s*\n(?=shorts?\b|reels?\b|integration\b)', r'\1 ', normalized)
    return normalized


def extract_primary_quote(text: str) -> Optional[tuple[float, str, Optional[str]]]:
    """For single-quote consumers, never assign an unsupported scope by default."""
    body = _quote_body(text)
    primary = _primary_offer(body, require_primary=True)
    if not primary:
        return None
    amount, currency, context = primary
    scope = detect_scope(context)
    if not scope:
        # A total may refer back to the platforms itemized above it.
        if re.search(r'\b(?:total|bundle|combined)\b', context, re.I):
            scope = detect_scope(body)
    return amount, currency, scope


def rule_based_extract(text: str, creator_id: str) -> Optional[PricingExtract]:
    """Attempt rule-based extraction for offline/CI use.

    Returns a PricingExtract if a clear amount+currency is found, else None.
    This tracker interface retains the legacy per-platform breakdown.
    """
    normalized = _quote_body(text)
    primary = _primary_offer(normalized, require_primary=False)
    if not primary:
        return None
    amount, currency, offer = primary
    scope = detect_scope(offer) or detect_scope(normalized) or 'reel_only'

    # Detect per-platform breakdown
    all_amounts = parse_all_amounts(normalized)
    ig_reel = None
    tiktok = None
    youtube = None
    if len(all_amounts) >= 3:
        lines = normalized.lower().split('\n')
        for line in lines:
            line_amount = parse_amount(line)
            if line_amount:
                val, _ = line_amount
                if 'reel' in line or 'ig' in line or 'instagram' in line:
                    ig_reel = val
                elif 'tiktok' in line or 'tt' in line:
                    tiktok = val
                elif 'youtube' in line or 'yt' in line:
                    youtube = val

    # Detect rate basis
    lower = normalized.lower()
    if 'per post' in lower or 'per video' in lower:
        rate_basis = 'per_post'
    elif 'package' in lower or 'bundle' in lower:
        rate_basis = 'per_package'
    elif ig_reel or tiktok or youtube:
        rate_basis = 'per_platform'
    else:
        rate_basis = 'per_package'

    # Confidence based on extraction clarity
    confidence = 0.95 if len(all_amounts) == 1 else 0.70

    # Detect revisions
    rev_match = re.search(r'(\d+)\s+revision', lower)
    revisions = int(rev_match.group(1)) if rev_match else None

    # Detect usage days
    usage_match = re.search(r'(\d+)[- ]day', lower)

    return PricingExtract(
        creator_id=creator_id,
        scope=scope,
        amount=amount,
        currency=currency,
        rate_basis=rate_basis,
        raw_evidence=text.strip(),
        confidence=confidence,
        revisions_included=revisions,
        ig_reel_quote=ig_reel,
        tiktok_quote=tiktok,
        youtube_quote=youtube,
    )
