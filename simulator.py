"""
Data simulation agent for end-to-end creator outreach pipeline testing.

Generates synthetic but realistic test scenarios across all 7 pipeline stages:
  1. Sourcing & prospecting
  2. List qualification
  3. Initial outreach
  4. Follow-up sequences
  5. Reply handling & classification
  6. Negotiation & meetings
  7. Contract & close

Built from real campaign data patterns (RingConn populations 3-6).
All generated data is synthetic — no real PII is used.
"""

import hashlib
import json
import random
import string
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Reference distributions extracted from real campaign data
# ---------------------------------------------------------------------------

PLATFORMS = ["Instagram", "TikTok", "YouTube", "YouTube Shorts"]
REGIONS = ["US", "CA", "UK", "DE", "FR", "AU", "KR", "JP", "BR", "MX"]
CATEGORIES = [
    "Tech", "Fitness", "Beauty", "Lifestyle", "Health & Wellness",
    "Gaming", "Food", "Travel", "Fashion", "Parenting",
    "Film & Entertainment", "DIY & Crafts", "Education", "Comedy",
]
TIERS = ["Nano", "Micro", "Mid", "Macro", "Mega"]
TIER_RANGES = {
    "Nano":  (1_000, 10_000),
    "Micro": (10_000, 100_000),
    "Mid":   (100_000, 500_000),
    "Macro": (500_000, 2_000_000),
    "Mega":  (2_000_000, 50_000_000),
}
# Rate ranges per tier (USD) — derived from real RingConn pricing data
RATE_RANGES_USD = {
    "Nano":  (200, 800),
    "Micro": (500, 3_000),
    "Mid":   (2_000, 10_000),
    "Macro": (6_000, 25_000),
    "Mega":  (15_000, 100_000),
}
CURRENCIES = ["USD", "EUR", "GBP", "CAD", "AUD", "KRW", "JPY", "BRL"]
CURRENCY_WEIGHTS = [0.50, 0.20, 0.10, 0.05, 0.05, 0.03, 0.03, 0.04]

SCOPES = [
    "reel_only", "tiktok_only", "youtube_short", "reel_tiktok_bundle",
    "reel_tiktok_yt_bundle", "youtube_integration", "youtube_dedicated",
]
RATE_BASES = ["per_post", "per_package", "per_platform"]

# Reply patterns extracted from real campaign outreach logs
# ~30% reply rate observed in population 3 (63 reply_review out of 203 sent)
REPLY_RATE = 0.31
DECLINE_RATE = 0.08
OOO_RATE = 0.03
BOUNCE_RATE = 0.02
INTERESTED_RATE = 0.18  # of total; among those who reply

# Negotiation patterns from real pricing data
COUNTER_OFFER_RATE = 0.40   # creators who negotiate vs accept first offer
MEETING_REQUEST_RATE = 0.15  # creators who want a call before/during negotiation
ESCALATION_RATE = 0.10       # negotiations that exceed approved budget

OWNER_NAMES = ["Allison", "Candice", "Binglun", "Emily", "Sarah"]
AGENCY_NAMES = [
    "Outloud Talent", "IALA", "Slogan Social", "Digital Brand Architects",
    "Dulcedo", "Insanity HQ", "Influint", "28th Ave Management",
    "The Sociable Society", "DeLuca Media Group",
]


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

class ReplyType(str, Enum):
    INTERESTED = "interested"
    RATES_RECEIVED = "rates_received"
    MEETING_REQUEST = "meeting_request"
    DECLINED = "declined"
    OUT_OF_OFFICE = "out_of_office"
    BOUNCE = "bounce"
    UNSUBSCRIBE = "unsubscribe"
    NO_REPLY = "no_reply"


class NegotiationState(str, Enum):
    INITIAL_QUOTE = "initial_quote_received"
    COUNTER_SENT = "counter_offer_sent"
    REVISED_QUOTE = "revised_quote_received"
    TERMS_AGREED = "terms_agreed"
    ESCALATED = "escalated"


class MeetingState(str, Enum):
    PROPOSED = "proposed"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    NO_SHOW = "no_show"
    RESCHEDULED = "rescheduled"


class ContractState(str, Enum):
    NDA_SENT = "nda_sent"
    NDA_SIGNED = "nda_signed"
    CONTRACT_SENT = "contract_sent"
    CONTRACT_VIEWED = "contract_viewed"
    CONTRACT_SIGNED = "contract_signed"
    CONTRACT_VERIFIED = "contract_verified"
    CONTRACT_COMPLETE = "contract_complete"


@dataclass
class SyntheticCreator:
    """A synthetic creator profile for simulation."""
    id: str
    handle: str
    greeting_name: str
    email: str
    region: str
    category: str
    platform_primary: str
    platforms: list[str]
    followers: dict[str, int]       # platform -> follower count
    tier: str
    engagement_rate: float          # 0.01 - 0.15
    kol_koc: str                    # "KOL" or "KOC"
    has_agency: bool
    agency_name: Optional[str]
    agency_email: Optional[str]
    shipping_region: Optional[str]
    ring_size: Optional[str]


@dataclass
class SyntheticPricingQuote:
    """A synthetic pricing quote from a creator."""
    creator_id: str
    scope: str
    rate_basis: str
    amount: float
    currency: str
    revisions_included: Optional[int]
    exclusivity_days: Optional[int]
    usage_rights: Optional[str]
    raw_quote: str                  # simulated verbatim text
    confidence: float               # simulated extraction confidence


@dataclass
class SyntheticReply:
    """A synthetic inbound email reply."""
    creator_id: str
    reply_type: str
    timestamp: str
    from_email: str
    subject: str
    body: str
    thread_id: str
    message_id: str
    pricing: Optional[SyntheticPricingQuote] = None


@dataclass
class SyntheticMeeting:
    """A synthetic meeting event."""
    creator_id: str
    state: str
    proposed_at: str
    slots: list[str]
    confirmed_slot: Optional[str]
    outcome_notes: Optional[str]
    pricing_discussed: bool
    agreed_terms: Optional[dict]


@dataclass
class SyntheticNegotiation:
    """A multi-round negotiation sequence."""
    creator_id: str
    rounds: list[dict]             # list of {state, amount, currency, notes}
    final_state: str
    final_amount: Optional[float]
    budget_limit: float
    escalated: bool


@dataclass
class SyntheticContract:
    """A synthetic contract flow."""
    creator_id: str
    nda_state: str
    contract_state: str
    sent_at: Optional[str]
    viewed_at: Optional[str]
    signed_at: Optional[str]
    acceptance_method: str          # "email_return" or "click_to_accept"
    nudge_count: int


@dataclass
class SimulationScenario:
    """A complete end-to-end scenario for one creator."""
    creator: SyntheticCreator
    outreach_sent: bool
    followups_sent: int
    reply: Optional[SyntheticReply]
    negotiation: Optional[SyntheticNegotiation]
    meeting: Optional[SyntheticMeeting]
    contract: Optional[SyntheticContract]
    final_stage: str
    timeline: list[dict]           # chronological event log


# ---------------------------------------------------------------------------
# Generators
# ---------------------------------------------------------------------------

class SimulationRNG:
    """Seeded random for reproducible simulations."""

    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)

    def choice(self, seq):
        return self.rng.choice(seq)

    def choices(self, seq, weights=None, k=1):
        return self.rng.choices(seq, weights=weights, k=k)

    def randint(self, a, b):
        return self.rng.randint(a, b)

    def uniform(self, a, b):
        return self.rng.uniform(a, b)

    def random(self):
        return self.rng.random()

    def sample(self, seq, k):
        return self.rng.sample(seq, k)

    def gauss(self, mu, sigma):
        return self.rng.gauss(mu, sigma)


def _synth_handle(rng: SimulationRNG) -> str:
    """Generate a realistic-looking social handle."""
    prefixes = [
        "the", "real", "just", "hey", "its", "official", "dr.", "miss",
        "ask", "", "", "", "",  # bias toward no prefix
    ]
    words = [
        "tech", "fit", "beauty", "life", "wild", "zen", "glow", "pixel",
        "nova", "luna", "sage", "bloom", "spark", "drift", "chill", "vibe",
        "roam", "bold", "flex", "muse", "echo", "wave", "peak", "leaf",
    ]
    suffixes = ["", "", "", "_official", "tv", "hq", str(rng.randint(1, 99))]
    return f"@{rng.choice(prefixes)}{rng.choice(words)}{rng.choice(words)}{rng.choice(suffixes)}".replace("@@", "@")


def _synth_name(rng: SimulationRNG) -> str:
    firsts = [
        "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Quinn",
        "Avery", "Cameron", "Drew", "Kai", "Reese", "Sage", "Rowan",
        "Mika", "Lena", "Zara", "Felix", "Nico", "Isla", "Yuki", "Tanja",
        "Matti", "Amy", "Chris", "Sam", "Rosie", "Julie", "Bree", "Josh",
    ]
    lasts = [
        "Chen", "Park", "Miller", "Taylor", "Singh", "Müller", "Dubois",
        "Santos", "Kim", "Nakamura", "Brown", "Davis", "Wilson", "Garcia",
        "Martinez", "Holz", "Darley", "Nolke", "Haapoja", "Rohrer",
    ]
    return f"{rng.choice(firsts)} {rng.choice(lasts)}"


def _synth_email(handle: str, name: str, has_agency: bool,
                 agency_name: str, rng: SimulationRNG) -> tuple[str, Optional[str]]:
    """Generate creator email and optional agency email."""
    clean = handle.lstrip("@").replace(".", "").replace("_", "")
    domains = ["gmail.com", "hotmail.com", "outlook.com", "yahoo.com",
               "protonmail.com", "icloud.com"]
    creator_email = f"{clean}@{rng.choice(domains)}"
    agency_email = None
    if has_agency:
        slug = agency_name.lower().replace(" ", "").replace("&", "")[:12]
        agent_first = name.split()[0].lower()
        agency_email = f"{agent_first}@{slug}.com"
    return creator_email, agency_email


def generate_creator(population_id: str, index: int,
                     rng: SimulationRNG) -> SyntheticCreator:
    """Generate a single synthetic creator profile."""
    tier = rng.choices(TIERS, weights=[0.15, 0.30, 0.25, 0.20, 0.10], k=1)[0]
    lo, hi = TIER_RANGES[tier]
    primary_platform = rng.choice(PLATFORMS)

    # multi-platform distribution
    n_platforms = rng.choices([1, 2, 3], weights=[0.3, 0.45, 0.25], k=1)[0]
    platforms = [primary_platform]
    for p in rng.sample([x for x in PLATFORMS if x != primary_platform],
                        min(n_platforms - 1, len(PLATFORMS) - 1)):
        platforms.append(p)

    followers = {}
    for p in platforms:
        base = rng.randint(lo, hi)
        if p == primary_platform:
            followers[p] = base
        else:
            followers[p] = max(1000, int(base * rng.uniform(0.1, 0.6)))

    has_agency = rng.random() < 0.35
    agency_name = rng.choice(AGENCY_NAMES) if has_agency else None
    handle = _synth_handle(rng)
    name = _synth_name(rng)
    email, agency_email = _synth_email(handle, name, has_agency,
                                       agency_name or "", rng)
    region = rng.choice(REGIONS)

    return SyntheticCreator(
        id=f"{population_id}-{index:03d}",
        handle=handle,
        greeting_name=name.split()[0],
        email=email,
        region=region,
        category=rng.choice(CATEGORIES),
        platform_primary=primary_platform,
        platforms=platforms,
        followers=followers,
        tier=tier,
        engagement_rate=round(rng.uniform(0.01, 0.12), 4),
        kol_koc=rng.choices(["KOL", "KOC"], weights=[0.6, 0.4], k=1)[0],
        has_agency=has_agency,
        agency_name=agency_name,
        agency_email=agency_email,
        shipping_region=region,
        ring_size=rng.choice(["6", "7", "8", "9", "10", "11", None]),
    )


def generate_prospect_list(campaign_id: str, count: int = 50,
                           seed: int = 42,
                           client_brief: Optional[dict] = None
                           ) -> list[SyntheticCreator]:
    """Stage 1-2: Generate a scored prospect list from a client brief.

    Simulates the sourcing engine output — a list of creators matching
    the brief's criteria, ranked by a composite fit score.
    """
    rng = SimulationRNG(seed)
    creators = []
    for i in range(1, count + 1):
        c = generate_creator(campaign_id, i, rng)

        # Apply client brief filters if provided
        if client_brief:
            if "regions" in client_brief and c.region not in client_brief["regions"]:
                c.region = rng.choice(client_brief["regions"])
            if "categories" in client_brief and c.category not in client_brief["categories"]:
                c.category = rng.choice(client_brief["categories"])
            if "min_followers" in client_brief:
                for p in c.followers:
                    if c.followers[p] < client_brief["min_followers"]:
                        c.followers[p] = rng.randint(
                            client_brief["min_followers"],
                            client_brief.get("max_followers", 5_000_000))

        creators.append(c)
    return creators


# ---------------------------------------------------------------------------
# Reply generation
# ---------------------------------------------------------------------------

# Template reply bodies modeled on real campaign patterns
_INTERESTED_TEMPLATES = [
    "Hi Emily,\n\nThanks for reaching out! I'd love to learn more about this collaboration. Could you share more details about the campaign timeline and creative direction?\n\nBest,\n{name}",
    "Hey there!\n\nThis sounds like an exciting opportunity. I'm definitely interested in collaborating. What are the next steps?\n\n{name}",
    "Hi,\n\nThank you for the email. I'm interested and available for the {month} campaign. Happy to discuss further.\n\nBest regards,\n{name}",
    "Hello Emily,\n\nI appreciate you reaching out. I'd be happy to explore this partnership. Could you send over the brief and any additional details?\n\nThanks,\n{name}",
]

_RATES_TEMPLATES = [
    "Hi Emily,\n\nThanks for the opportunity! Here are my rates:\n\n- {platform1}: ${amount1:,.0f}\n- {platform2}: ${amount2:,.0f}\n- {usage_days}-day paid usage: ${usage_fee:,.0f}\n\nI include {revisions} revision round(s). Let me know if you'd like to discuss.\n\nBest,\n{name}",
    "Hi,\n\nI'd love to work together. My package rate is {currency} {amount:,.0f} for {scope}. That includes content creation and {usage_days} days of usage rights. Exclusivity would be an additional {excl_fee:,.0f}.\n\nHappy to hop on a call to discuss details.\n\n{name}",
    "Hello,\n\nPlease find my media kit attached. Standard rates:\n\nIG Reel: {currency} {reel_rate:,.0f}\nTikTok: {currency} {tt_rate:,.0f}\nYT Integration: {currency} {yt_rate:,.0f}\n\n30-day usage: {currency} {usage_fee:,.0f}\n60-day usage: {currency} {usage_fee_60:,.0f}\n\nAll rates are negotiable for the right partnership.\n\nBest,\n{name}",
    "Hi Emily,\n\nAttached is my rate card. For a bundle of {scope}, my rate would be {currency} {amount:,.0f}. This includes {revisions} revision(s) and a CTA with link.\n\nUsage rights for {usage_days} days are included. Extended usage or exclusivity can be discussed separately.\n\nLooking forward to hearing from you!\n{name}",
]

_MEETING_REQUEST_TEMPLATES = [
    "Hi Emily,\n\nThanks for reaching out! This sounds interesting. Before I share rates, I'd love to hop on a quick call to understand the campaign better. Are you available this week?\n\nBest,\n{name}",
    "Hey!\n\nI appreciate the opportunity. I'd prefer to discuss details and rates over a call if possible. Could you share some time slots that work?\n\n{name}",
    "Hi,\n\nI'm interested but have some questions about the creative direction and exclusivity terms. Would it be possible to schedule a brief meeting to go over the details?\n\nThanks,\n{name}",
]

_DECLINE_TEMPLATES = [
    "Hi Emily,\n\nThanks for thinking of me! Unfortunately I'm fully booked for {month} and won't be able to take on new collaborations at this time.\n\nBest of luck with the campaign!\n{name}",
    "Hey,\n\nAppreciate the outreach but this isn't the right fit for my audience. Best of luck!\n\n{name}",
    "Hi,\n\nThank you for the offer. I'm not taking on paid collaborations right now. Please feel free to reach out again in the future.\n\nBest,\n{name}",
]

_OOO_TEMPLATES = [
    "Thank you for your email. I am currently out of the office and will return on {return_date}. I will respond to your email upon my return.\n\nBest regards,\n{name}",
    "Hi! I'm away from {start_date} to {return_date} with limited email access. I'll get back to you when I return.\n\n{name}",
]

_COUNTER_OFFER_TEMPLATES = [
    "Hi Emily,\n\nThanks for the counter offer. I appreciate the consideration. I could come down to {currency} {amount:,.0f} for the {scope} package, but that's my lowest rate for this type of campaign.\n\nLet me know if that works.\n\nBest,\n{name}",
    "Hey,\n\nI understand the budget constraints. How about we meet in the middle at {currency} {amount:,.0f}? I can also include an extra story set if that helps.\n\n{name}",
    "Hi,\n\nI've reviewed the offer and I can adjust to {currency} {amount:,.0f} if we extend the usage rights to {usage_days} days. Would that work for your team?\n\nBest regards,\n{name}",
]


def _gen_thread_id(rng: SimulationRNG) -> str:
    return format(rng.randint(0, 2**64 - 1), "016x")


def _gen_message_id(rng: SimulationRNG) -> str:
    return format(rng.randint(0, 2**64 - 1), "016x")


def generate_reply(creator: SyntheticCreator, outreach_date: datetime,
                   rng: SimulationRNG,
                   force_type: Optional[ReplyType] = None
                   ) -> Optional[SyntheticReply]:
    """Stage 5: Generate a synthetic inbound reply."""

    # Determine reply type using realistic distributions
    # From real data: ~31% total reply rate, of which:
    #   ~40% send rates directly, ~25% express interest first,
    #   ~15% request a meeting, ~12% decline, ~5% OOO, ~3% bounce
    if force_type:
        reply_type = force_type
    else:
        roll = rng.random()
        if roll >= REPLY_RATE:
            return None  # no reply (69%)
        # Among those who reply, distribute:
        reply_roll = rng.random()
        if reply_roll < 0.03:
            reply_type = ReplyType.BOUNCE
        elif reply_roll < 0.08:
            reply_type = ReplyType.OUT_OF_OFFICE
        elif reply_roll < 0.20:
            reply_type = ReplyType.DECLINED
        elif reply_roll < 0.35:
            reply_type = ReplyType.MEETING_REQUEST
        elif reply_roll < 0.60:
            reply_type = ReplyType.INTERESTED
        else:
            reply_type = ReplyType.RATES_RECEIVED

    # Reply timing: 1-14 days after outreach, weighted toward early
    days_to_reply = max(1, int(rng.gauss(3, 4)))
    days_to_reply = min(days_to_reply, 14)
    reply_time = outreach_date + timedelta(
        days=days_to_reply,
        hours=rng.randint(8, 20),
        minutes=rng.randint(0, 59),
    )
    from_email = creator.agency_email or creator.email
    thread_id = _gen_thread_id(rng)
    message_id = _gen_message_id(rng)
    name = creator.greeting_name
    month_names = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]
    month = month_names[reply_time.month - 1]

    pricing = None

    if reply_type == ReplyType.INTERESTED:
        body = rng.choice(_INTERESTED_TEMPLATES).format(name=name, month=month)
    elif reply_type == ReplyType.RATES_RECEIVED:
        pricing = _gen_pricing_quote(creator, rng)
        body = _format_rates_body(creator, pricing, rng)
    elif reply_type == ReplyType.MEETING_REQUEST:
        body = rng.choice(_MEETING_REQUEST_TEMPLATES).format(name=name)
    elif reply_type == ReplyType.DECLINED:
        body = rng.choice(_DECLINE_TEMPLATES).format(name=name, month=month)
    elif reply_type == ReplyType.OUT_OF_OFFICE:
        return_date = (reply_time + timedelta(days=rng.randint(3, 14))).strftime("%B %d")
        start_date = reply_time.strftime("%B %d")
        body = rng.choice(_OOO_TEMPLATES).format(
            name=name, return_date=return_date, start_date=start_date)
    elif reply_type == ReplyType.BOUNCE:
        body = f"Mail delivery failed: the email account {creator.email} does not exist."
    else:
        body = ""

    return SyntheticReply(
        creator_id=creator.id,
        reply_type=reply_type.value,
        timestamp=reply_time.isoformat(),
        from_email=from_email,
        subject="Re: Paid Collaboration Opportunity",
        body=body,
        thread_id=thread_id,
        message_id=message_id,
        pricing=pricing,
    )


def _gen_pricing_quote(creator: SyntheticCreator,
                       rng: SimulationRNG) -> SyntheticPricingQuote:
    """Generate a realistic pricing quote based on tier."""
    lo, hi = RATE_RANGES_USD[creator.tier]
    currency = rng.choices(CURRENCIES, weights=CURRENCY_WEIGHTS, k=1)[0]

    # Adjust for non-USD currencies roughly
    fx = {"USD": 1, "EUR": 0.92, "GBP": 0.79, "CAD": 1.36,
          "AUD": 1.53, "KRW": 1320, "JPY": 149, "BRL": 4.95}
    multiplier = fx.get(currency, 1)
    amount = round(rng.uniform(lo, hi) * multiplier, -2)  # round to nearest 100

    scope = rng.choice(SCOPES)
    rate_basis = rng.choice(RATE_BASES)
    revisions = rng.choices([1, 2, 3, None], weights=[0.5, 0.3, 0.1, 0.1], k=1)[0]
    exclusivity = rng.choices([0, 30, 60, 90, None],
                              weights=[0.3, 0.3, 0.2, 0.1, 0.1], k=1)[0]
    usage = rng.choices(["paid_ads", "organic_only", "paid_ads_organic", None],
                        weights=[0.3, 0.3, 0.2, 0.2], k=1)[0]

    # Confidence: most are clear, some are ambiguous
    confidence = rng.choices(
        [0.95, 0.85, 0.70, 0.50],
        weights=[0.60, 0.20, 0.15, 0.05], k=1)[0]

    raw_quote = _gen_raw_quote_text(creator, amount, currency, scope, rng)

    return SyntheticPricingQuote(
        creator_id=creator.id,
        scope=scope,
        rate_basis=rate_basis,
        amount=amount,
        currency=currency,
        revisions_included=revisions,
        exclusivity_days=exclusivity,
        usage_rights=usage,
        raw_quote=raw_quote,
        confidence=confidence,
    )


def _gen_raw_quote_text(creator: SyntheticCreator, amount: float,
                        currency: str, scope: str,
                        rng: SimulationRNG) -> str:
    """Generate the verbatim quote text as a creator might write it."""
    scope_text = scope.replace("_", " ")
    templates = [
        f"My rate for {scope_text} is {currency} {amount:,.0f}.",
        f"I charge {currency} {amount:,.0f} for a {scope_text} package.",
        f"For the {scope_text}, I would need {currency} {amount:,.0f}.",
        f"Standard rate: {amount:,.0f} {currency} ({scope_text}).",
        f"I can do {scope_text} for {amount:,.0f} {currency}, plus usage.",
    ]
    return rng.choice(templates)


def _format_rates_body(creator: SyntheticCreator,
                       pricing: SyntheticPricingQuote,
                       rng: SimulationRNG) -> str:
    """Format a rates reply email body."""
    name = creator.greeting_name
    platform1 = creator.platform_primary
    platform2 = creator.platforms[1] if len(creator.platforms) > 1 else "Stories"
    amount = pricing.amount
    currency = pricing.currency

    # Sometimes give a detailed rate card, sometimes a simple quote
    if rng.random() < 0.3:
        # Detailed rate card (like Amy Darley)
        reel_rate = amount
        tt_rate = round(amount * rng.uniform(0.3, 0.6), -2)
        yt_rate = round(amount * rng.uniform(1.5, 3.0), -2)
        usage_fee = round(amount * rng.uniform(0.2, 0.5), -2)
        usage_fee_60 = round(usage_fee * 1.5, -2)
        return rng.choice(_RATES_TEMPLATES[2:3]).format(
            name=name, currency=currency,
            reel_rate=reel_rate, tt_rate=tt_rate, yt_rate=yt_rate,
            usage_fee=usage_fee, usage_fee_60=usage_fee_60)
    else:
        usage_days = rng.choice([30, 60])
        usage_fee = round(amount * rng.uniform(0.1, 0.3), -2)
        excl_fee = round(amount * rng.uniform(0.1, 0.3), -2)
        revisions = pricing.revisions_included or 1
        scope = pricing.scope.replace("_", " ")
        return rng.choice(_RATES_TEMPLATES[:2] + _RATES_TEMPLATES[3:]).format(
            name=name, platform1=platform1, platform2=platform2,
            amount1=amount, amount2=round(amount * 0.6, -2),
            amount=amount, currency=currency,
            scope=scope, usage_days=usage_days, usage_fee=usage_fee,
            excl_fee=excl_fee, revisions=revisions)


# ---------------------------------------------------------------------------
# Negotiation generation
# ---------------------------------------------------------------------------

def generate_negotiation(creator: SyntheticCreator,
                         initial_quote: SyntheticPricingQuote,
                         budget_limit: float,
                         rng: SimulationRNG) -> SyntheticNegotiation:
    """Stage 6: Generate a multi-round negotiation sequence."""
    rounds = []
    current_amount = initial_quote.amount
    currency = initial_quote.currency
    state = NegotiationState.INITIAL_QUOTE

    rounds.append({
        "state": state.value,
        "amount": current_amount,
        "currency": currency,
        "actor": "creator",
        "notes": initial_quote.raw_quote,
    })

    escalated = False
    # Check if initial quote is way over budget
    if current_amount > budget_limit * 2:
        escalated = True
        state = NegotiationState.ESCALATED
        rounds.append({
            "state": state.value,
            "amount": current_amount,
            "currency": currency,
            "actor": "system",
            "notes": f"Quote {current_amount:,.0f} exceeds 2x budget limit {budget_limit:,.0f}. Auto-escalated.",
        })
    elif current_amount > budget_limit:
        # Counter-offer within range
        counter = round(budget_limit * rng.uniform(0.85, 1.0), -2)
        state = NegotiationState.COUNTER_SENT
        rounds.append({
            "state": state.value,
            "amount": counter,
            "currency": currency,
            "actor": "agent",
            "notes": f"Counter-offer at {currency} {counter:,.0f} (budget: {budget_limit:,.0f})",
        })

        # Creator response: accept, revise, or walk
        roll = rng.random()
        if roll < 0.4:
            # Accept counter
            state = NegotiationState.TERMS_AGREED
            current_amount = counter
            rounds.append({
                "state": state.value,
                "amount": counter,
                "currency": currency,
                "actor": "creator",
                "notes": "Creator accepted counter-offer.",
            })
        elif roll < 0.75:
            # Revised quote (meet in middle)
            revised = round((current_amount + counter) / 2, -2)
            state = NegotiationState.REVISED_QUOTE
            current_amount = revised
            rounds.append({
                "state": state.value,
                "amount": revised,
                "currency": currency,
                "actor": "creator",
                "notes": rng.choice(_COUNTER_OFFER_TEMPLATES).format(
                    name=creator.greeting_name, currency=currency,
                    amount=revised, scope=initial_quote.scope.replace("_", " "),
                    usage_days=rng.choice([30, 60])),
            })
            # Agent decides: accept if within 10% of budget, else escalate
            if revised <= budget_limit * 1.1:
                state = NegotiationState.TERMS_AGREED
                rounds.append({
                    "state": state.value,
                    "amount": revised,
                    "currency": currency,
                    "actor": "agent",
                    "notes": f"Revised quote within 10% of budget. Accepted.",
                })
            else:
                escalated = True
                state = NegotiationState.ESCALATED
                rounds.append({
                    "state": state.value,
                    "amount": revised,
                    "currency": currency,
                    "actor": "system",
                    "notes": f"Revised quote {revised:,.0f} still above threshold. Escalated to human.",
                })
        else:
            # Creator declines counter, walks away
            state = NegotiationState.ESCALATED
            escalated = True
            rounds.append({
                "state": state.value,
                "amount": current_amount,
                "currency": currency,
                "actor": "creator",
                "notes": "Creator declined counter-offer.",
            })
    else:
        # Within budget — accept
        state = NegotiationState.TERMS_AGREED
        rounds.append({
            "state": state.value,
            "amount": current_amount,
            "currency": currency,
            "actor": "agent",
            "notes": f"Quote within budget ({budget_limit:,.0f}). Accepted.",
        })

    final_amount = current_amount if state == NegotiationState.TERMS_AGREED else None

    return SyntheticNegotiation(
        creator_id=creator.id,
        rounds=rounds,
        final_state=state.value,
        final_amount=final_amount,
        budget_limit=budget_limit,
        escalated=escalated,
    )


# ---------------------------------------------------------------------------
# Meeting generation
# ---------------------------------------------------------------------------

def generate_meeting(creator: SyntheticCreator, trigger_date: datetime,
                     rng: SimulationRNG,
                     pricing_discussed: bool = False
                     ) -> SyntheticMeeting:
    """Stage 6: Generate a meeting scheduling event."""
    proposed_at = trigger_date + timedelta(hours=rng.randint(1, 24))
    # Propose 2-3 slots over the next 3-5 business days
    slots = []
    for _ in range(rng.randint(2, 3)):
        slot_day = proposed_at + timedelta(days=rng.randint(2, 5))
        # Skip weekends
        while slot_day.weekday() >= 5:
            slot_day += timedelta(days=1)
        hour = rng.choice([10, 11, 14, 15, 16])
        slot_day = slot_day.replace(hour=hour, minute=0)
        slots.append(slot_day.isoformat())

    # Outcome
    outcome_roll = rng.random()
    if outcome_roll < 0.75:
        state = MeetingState.COMPLETED
        confirmed_slot = rng.choice(slots)
        notes = "Discussed campaign scope, creative direction, and timeline."
        if pricing_discussed:
            notes += " Creator confirmed rate verbally."
    elif outcome_roll < 0.85:
        state = MeetingState.RESCHEDULED
        confirmed_slot = rng.choice(slots)
        notes = "Rescheduled to next week."
    elif outcome_roll < 0.95:
        state = MeetingState.NO_SHOW
        confirmed_slot = rng.choice(slots)
        notes = "Creator did not join. Follow-up email sent."
    else:
        state = MeetingState.CONFIRMED
        confirmed_slot = rng.choice(slots)
        notes = None

    agreed_terms = None
    if state == MeetingState.COMPLETED and pricing_discussed:
        lo, hi = RATE_RANGES_USD[creator.tier]
        agreed_terms = {
            "amount": round(rng.uniform(lo, hi), -2),
            "currency": "USD",
            "scope": rng.choice(SCOPES),
            "usage_days": rng.choice([30, 60]),
        }

    return SyntheticMeeting(
        creator_id=creator.id,
        state=state.value,
        proposed_at=proposed_at.isoformat(),
        slots=slots,
        confirmed_slot=confirmed_slot,
        outcome_notes=notes,
        pricing_discussed=pricing_discussed,
        agreed_terms=agreed_terms,
    )


# ---------------------------------------------------------------------------
# Contract generation
# ---------------------------------------------------------------------------

def generate_contract(creator: SyntheticCreator, agreement_date: datetime,
                      rng: SimulationRNG) -> SyntheticContract:
    """Stage 7: Generate a contract flow simulation."""
    # NDA first
    nda_sent = agreement_date + timedelta(hours=rng.randint(1, 8))
    nda_signed_delay = timedelta(days=rng.randint(1, 5))

    # Contract after NDA
    contract_sent = nda_sent + nda_signed_delay + timedelta(hours=rng.randint(1, 24))
    contract_viewed = contract_sent + timedelta(hours=rng.randint(1, 48))

    acceptance_method = rng.choices(
        ["email_return", "click_to_accept"], weights=[0.4, 0.6], k=1)[0]

    # Signing delay varies
    signing_roll = rng.random()
    nudge_count = 0
    if signing_roll < 0.60:
        # Signs promptly
        signed_delay = timedelta(days=rng.randint(1, 3))
    elif signing_roll < 0.85:
        # Needs one nudge
        nudge_count = 1
        signed_delay = timedelta(days=rng.randint(4, 7))
    elif signing_roll < 0.95:
        # Needs two nudges
        nudge_count = 2
        signed_delay = timedelta(days=rng.randint(7, 14))
    else:
        # Never signs (contract flow incomplete)
        return SyntheticContract(
            creator_id=creator.id,
            nda_state="nda_signed",
            contract_state="contract_sent",
            sent_at=contract_sent.isoformat(),
            viewed_at=contract_viewed.isoformat(),
            signed_at=None,
            acceptance_method=acceptance_method,
            nudge_count=3,
        )

    signed_at = contract_viewed + signed_delay

    return SyntheticContract(
        creator_id=creator.id,
        nda_state="nda_signed",
        contract_state="contract_verified",
        sent_at=contract_sent.isoformat(),
        viewed_at=contract_viewed.isoformat(),
        signed_at=signed_at.isoformat(),
        acceptance_method=acceptance_method,
        nudge_count=nudge_count,
    )


# ---------------------------------------------------------------------------
# End-to-end scenario generation
# ---------------------------------------------------------------------------

def generate_scenario(creator: SyntheticCreator,
                      campaign_start: datetime,
                      budget_per_creator: float,
                      rng: SimulationRNG,
                      force_reply_type: Optional[ReplyType] = None,
                      ) -> SimulationScenario:
    """Generate a complete end-to-end scenario for one creator.

    Simulates the full pipeline from outreach through contract close,
    with realistic branching at each stage.
    """
    timeline = []
    outreach_date = campaign_start + timedelta(hours=rng.randint(0, 4))

    # Stage 3: Initial outreach
    timeline.append({
        "event": "outreach_sent",
        "timestamp": outreach_date.isoformat(),
        "details": {"template": "initial", "to": creator.email},
    })

    # Stage 4: Follow-up sequence
    followups_sent = 0
    reply = generate_reply(creator, outreach_date, rng,
                           force_type=force_reply_type)

    if reply is None:
        # No reply to initial — send follow-ups
        for step in range(1, 3):
            fu_date = outreach_date + timedelta(days=3 * step)
            # Skip weekends
            while fu_date.weekday() >= 5:
                fu_date += timedelta(days=1)
            timeline.append({
                "event": f"followup_{step}_sent",
                "timestamp": fu_date.isoformat(),
                "details": {"template": f"followup_{step}"},
            })
            followups_sent += 1

            # Check for reply after each follow-up
            reply = generate_reply(creator, fu_date, rng,
                                   force_type=force_reply_type)
            if reply is not None:
                break

    negotiation = None
    meeting = None
    contract = None
    final_stage = "sequence_complete_no_reply"

    if reply:
        timeline.append({
            "event": "reply_received",
            "timestamp": reply.timestamp,
            "details": {
                "type": reply.reply_type,
                "from": reply.from_email,
            },
        })

        reply_date = datetime.fromisoformat(reply.timestamp)

        if reply.reply_type in ("declined", "unsubscribe", "bounce"):
            final_stage = "closed"

        elif reply.reply_type == "out_of_office":
            final_stage = "paused_ooo"

        elif reply.reply_type == "meeting_request":
            # Schedule meeting first, then negotiate
            meeting = generate_meeting(creator, reply_date, rng,
                                       pricing_discussed=True)
            timeline.append({
                "event": "meeting_scheduled",
                "timestamp": meeting.proposed_at,
                "details": {"slots": meeting.slots, "state": meeting.state},
            })

            if meeting.state == "completed" and meeting.agreed_terms:
                # Terms agreed on call — skip email negotiation
                final_stage = "terms_agreed"
                negotiation = SyntheticNegotiation(
                    creator_id=creator.id,
                    rounds=[{
                        "state": "terms_agreed",
                        "amount": meeting.agreed_terms["amount"],
                        "currency": meeting.agreed_terms["currency"],
                        "actor": "meeting",
                        "notes": "Terms agreed during call.",
                    }],
                    final_state="terms_agreed",
                    final_amount=meeting.agreed_terms["amount"],
                    budget_limit=budget_per_creator,
                    escalated=False,
                )
            else:
                final_stage = "meeting_" + meeting.state

        elif reply.reply_type == "interested":
            # Interested but no rates yet — wait for rates
            final_stage = "awaiting_rates"
            # Simulate a follow-up where rates come
            if rng.random() < 0.7:
                rates_reply = generate_reply(
                    creator,
                    reply_date + timedelta(days=rng.randint(1, 5)),
                    rng,
                    force_type=ReplyType.RATES_RECEIVED,
                )
                if rates_reply and rates_reply.pricing:
                    reply = rates_reply  # update to latest
                    timeline.append({
                        "event": "rates_received",
                        "timestamp": rates_reply.timestamp,
                        "details": {
                            "amount": rates_reply.pricing.amount,
                            "currency": rates_reply.pricing.currency,
                            "confidence": rates_reply.pricing.confidence,
                        },
                    })

        if reply.reply_type == "rates_received" and reply.pricing:
            # Stage 6: Negotiation
            negotiation = generate_negotiation(
                creator, reply.pricing, budget_per_creator, rng)

            for r in negotiation.rounds:
                timeline.append({
                    "event": f"negotiation_{r['state']}",
                    "timestamp": reply_date.isoformat(),  # simplified
                    "details": r,
                })

            final_stage = negotiation.final_state

            # Maybe a meeting during negotiation
            if (not meeting and not negotiation.escalated
                    and rng.random() < MEETING_REQUEST_RATE):
                meeting = generate_meeting(
                    creator, reply_date + timedelta(days=2), rng)
                timeline.append({
                    "event": "meeting_during_negotiation",
                    "timestamp": meeting.proposed_at,
                    "details": {"state": meeting.state},
                })

        # Stage 7: Contract (only if terms agreed)
        if final_stage == "terms_agreed" and negotiation and negotiation.final_amount:
            agreement_date = reply_date + timedelta(days=rng.randint(1, 3))
            contract = generate_contract(creator, agreement_date, rng)
            timeline.append({
                "event": "nda_sent",
                "timestamp": contract.sent_at,
                "details": {"nda_state": contract.nda_state},
            })
            timeline.append({
                "event": "contract_sent",
                "timestamp": contract.sent_at,
                "details": {
                    "state": contract.contract_state,
                    "method": contract.acceptance_method,
                    "nudges": contract.nudge_count,
                },
            })
            if contract.signed_at:
                timeline.append({
                    "event": "contract_signed",
                    "timestamp": contract.signed_at,
                    "details": {"method": contract.acceptance_method},
                })
                final_stage = "contract_complete"
            else:
                final_stage = "contract_pending"

    return SimulationScenario(
        creator=creator,
        outreach_sent=True,
        followups_sent=followups_sent,
        reply=reply,
        negotiation=negotiation,
        meeting=meeting,
        contract=contract,
        final_stage=final_stage,
        timeline=timeline,
    )


# ---------------------------------------------------------------------------
# Campaign simulation runner
# ---------------------------------------------------------------------------

def run_campaign_simulation(
    campaign_id: str = "SIM-01",
    num_creators: int = 50,
    budget_per_creator: float = 5000.0,
    seed: int = 42,
    client_brief: Optional[dict] = None,
) -> dict:
    """Run a full campaign simulation and return structured results.

    Returns a dict with:
      - campaign_id, config
      - creators: list of SyntheticCreator
      - scenarios: list of SimulationScenario
      - summary: aggregate stats
      - eval_data: structured data ready for eval JSONL export
    """
    rng = SimulationRNG(seed)
    campaign_start = datetime(2027, 1, 15, 9, 0, tzinfo=timezone.utc)

    # Stage 1-2: Source and qualify
    creators = generate_prospect_list(campaign_id, num_creators, seed,
                                      client_brief)

    # Stage 3-7: Run each creator through the pipeline
    scenarios = []
    for c in creators:
        scenario = generate_scenario(c, campaign_start, budget_per_creator, rng)
        scenarios.append(scenario)

    # Aggregate summary
    stage_counts = {}
    for s in scenarios:
        stage_counts[s.final_stage] = stage_counts.get(s.final_stage, 0) + 1

    reply_types = {}
    for s in scenarios:
        if s.reply:
            rt = s.reply.reply_type
            reply_types[rt] = reply_types.get(rt, 0) + 1

    negotiation_outcomes = {}
    for s in scenarios:
        if s.negotiation:
            ns = s.negotiation.final_state
            negotiation_outcomes[ns] = negotiation_outcomes.get(ns, 0) + 1

    meetings_scheduled = sum(1 for s in scenarios if s.meeting)
    contracts_sent = sum(1 for s in scenarios if s.contract)
    contracts_signed = sum(1 for s in scenarios
                          if s.contract and s.contract.signed_at)

    total_spend = sum(
        s.negotiation.final_amount or 0 for s in scenarios
        if s.negotiation and s.negotiation.final_state == "terms_agreed"
    )

    # Build eval data
    eval_pricing = []
    eval_classification = []
    for s in scenarios:
        if s.reply:
            eval_classification.append({
                "input": s.reply.body,
                "expected": {"label": s.reply.reply_type},
                "creator_id": s.creator.id,
                "tags": [s.creator.tier, s.creator.region],
            })
            if s.reply.pricing:
                eval_pricing.append({
                    "input": s.reply.body,
                    "expected": {
                        "amount": s.reply.pricing.amount,
                        "currency": s.reply.pricing.currency,
                        "scope": s.reply.pricing.scope,
                        "rate_basis": s.reply.pricing.rate_basis,
                        "confidence": s.reply.pricing.confidence,
                    },
                    "creator_id": s.creator.id,
                    "tags": [s.creator.tier, s.reply.pricing.currency],
                })

    summary = {
        "campaign_id": campaign_id,
        "num_creators": num_creators,
        "budget_per_creator": budget_per_creator,
        "stage_distribution": stage_counts,
        "reply_type_distribution": reply_types,
        "negotiation_outcomes": negotiation_outcomes,
        "meetings_scheduled": meetings_scheduled,
        "contracts_sent": contracts_sent,
        "contracts_signed": contracts_signed,
        "total_agreed_spend": total_spend,
        "avg_agreed_rate": round(total_spend / max(contracts_signed, 1), 2),
    }

    return {
        "campaign_id": campaign_id,
        "config": {
            "num_creators": num_creators,
            "budget_per_creator": budget_per_creator,
            "seed": seed,
            "client_brief": client_brief,
        },
        "creators": [asdict(c) for c in creators],
        "scenarios": [_scenario_to_dict(s) for s in scenarios],
        "summary": summary,
        "eval_data": {
            "pricing_extraction": eval_pricing,
            "inbound_classification": eval_classification,
        },
    }


def _scenario_to_dict(s: SimulationScenario) -> dict:
    """Convert scenario to serializable dict."""
    return {
        "creator_id": s.creator.id,
        "outreach_sent": s.outreach_sent,
        "followups_sent": s.followups_sent,
        "reply": asdict(s.reply) if s.reply else None,
        "negotiation": asdict(s.negotiation) if s.negotiation else None,
        "meeting": asdict(s.meeting) if s.meeting else None,
        "contract": asdict(s.contract) if s.contract else None,
        "final_stage": s.final_stage,
        "timeline": s.timeline,
    }


# ---------------------------------------------------------------------------
# Export utilities
# ---------------------------------------------------------------------------

def export_eval_jsonl(results: dict, output_dir: str) -> dict[str, str]:
    """Export eval datasets as JSONL files ready for CI.

    Returns a dict of {track_name: file_path}.
    """
    import os
    os.makedirs(output_dir, exist_ok=True)
    paths = {}
    for track, examples in results["eval_data"].items():
        path = os.path.join(output_dir, f"{track}.jsonl")
        with open(path, "w") as f:
            for ex in examples:
                f.write(json.dumps(ex, ensure_ascii=False) + "\n")
        paths[track] = path
    return paths


def export_campaign_json(results: dict, output_path: str) -> str:
    """Export full campaign simulation as JSON."""
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    return output_path


def print_summary(results: dict) -> None:
    """Print a human-readable campaign simulation summary."""
    s = results["summary"]
    print(f"\n{'='*60}")
    print(f"Campaign Simulation: {s['campaign_id']}")
    print(f"{'='*60}")
    print(f"Creators sourced:    {s['num_creators']}")
    print(f"Budget per creator:  ${s['budget_per_creator']:,.0f}")
    print()
    print("Stage Distribution:")
    for stage, count in sorted(s["stage_distribution"].items(),
                                key=lambda x: -x[1]):
        pct = count / s["num_creators"] * 100
        bar = "#" * int(pct / 2)
        print(f"  {stage:<35} {count:>3} ({pct:4.1f}%) {bar}")
    print()
    print("Reply Types:")
    for rt, count in sorted(s["reply_type_distribution"].items(),
                             key=lambda x: -x[1]):
        print(f"  {rt:<25} {count:>3}")
    print()
    if s["negotiation_outcomes"]:
        print("Negotiation Outcomes:")
        for ns, count in sorted(s["negotiation_outcomes"].items(),
                                 key=lambda x: -x[1]):
            print(f"  {ns:<25} {count:>3}")
        print()
    print(f"Meetings scheduled:  {s['meetings_scheduled']}")
    print(f"Contracts sent:      {s['contracts_sent']}")
    print(f"Contracts signed:    {s['contracts_signed']}")
    print(f"Total agreed spend:  ${s['total_agreed_spend']:,.0f}")
    print(f"Avg agreed rate:     ${s['avg_agreed_rate']:,.0f}")
    print()
    print(f"Eval examples generated:")
    for track, examples in results["eval_data"].items():
        print(f"  {track}: {len(examples)} examples")
    print(f"{'='*60}\n")


# ---------------------------------------------------------------------------
# Temporal simulation: day-by-day event stream
# ---------------------------------------------------------------------------

def generate_temporal_campaign(
    campaign_id: str = "SIM-TEMPORAL-01",
    num_creators: int = 50,
    budget_per_creator: float = 5000.0,
    seed: int = 42,
    duration_days: int = 60,
    client_brief: Optional[dict] = None,
) -> dict:
    """Generate a day-by-day event stream from campaign simulation.

    Post-processes standard simulation results into a temporal view:
    each day has a list of events that occurred, allowing time-series
    testing and agent step-by-step replay.

    Returns everything from run_campaign_simulation plus:
      - daily_events: [{day: "2027-01-15", day_num: 0, events: [...]}]
      - eval_data extended with negotiation_outcome, meeting_state, contract_state tracks
    """
    results = run_campaign_simulation(
        campaign_id=campaign_id,
        num_creators=num_creators,
        budget_per_creator=budget_per_creator,
        seed=seed,
        client_brief=client_brief,
    )

    # Collect all timeline events across all scenarios
    all_events = []
    for scenario in results["scenarios"]:
        creator_id = scenario["creator_id"]
        for event in scenario.get("timeline", []):
            all_events.append({
                "creator_id": creator_id,
                "event": event["event"],
                "timestamp": event["timestamp"],
                "details": event.get("details", {}),
            })

    # Sort by timestamp and group by day
    all_events.sort(key=lambda e: e["timestamp"])
    campaign_start = datetime(2027, 1, 15, tzinfo=timezone.utc)
    daily: dict[str, list] = {}
    for event in all_events:
        ts = datetime.fromisoformat(event["timestamp"])
        day_key = ts.strftime("%Y-%m-%d")
        if day_key not in daily:
            daily[day_key] = []
        daily[day_key].append(event)

    # Build ordered daily_events list
    daily_events = []
    for day_num in range(duration_days):
        day = (campaign_start + timedelta(days=day_num)).strftime("%Y-%m-%d")
        daily_events.append({
            "day": day,
            "day_num": day_num,
            "events": daily.get(day, []),
        })

    results["daily_events"] = daily_events

    # Add new eval tracks
    eval_negotiation = []
    eval_meeting = []
    eval_contract = []

    for scenario in results["scenarios"]:
        cid = scenario["creator_id"]
        neg = scenario.get("negotiation")
        if neg:
            eval_negotiation.append({
                "id": f"{cid}-negotiation",
                "input": json.dumps(neg),
                "expected": {"outcome": neg.get("final_state", "unknown")},
                "tags": ["negotiation"],
            })
        mtg = scenario.get("meeting")
        if mtg:
            eval_meeting.append({
                "id": f"{cid}-meeting",
                "input": json.dumps(mtg),
                "expected": {"state": mtg.get("state", "unknown")},
                "tags": ["meeting"],
            })
        ctr = scenario.get("contract")
        if ctr:
            eval_contract.append({
                "id": f"{cid}-contract",
                "input": json.dumps(ctr),
                "expected": {"state": ctr.get("state", "unknown")},
                "tags": ["contract"],
            })

    results["eval_data"]["negotiation_outcome"] = eval_negotiation
    results["eval_data"]["meeting_state"] = eval_meeting
    results["eval_data"]["contract_state"] = eval_contract

    # Update summary
    results["summary"]["temporal"] = {
        "duration_days": duration_days,
        "total_events": len(all_events),
        "active_days": sum(1 for d in daily_events if d["events"]),
        "peak_day": max(daily_events, key=lambda d: len(d["events"]))["day"]
        if any(d["events"] for d in daily_events) else None,
    }

    return results


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    import os

    parser = argparse.ArgumentParser(
        description="Run a synthetic campaign simulation")
    parser.add_argument("--campaign-id", default="SIM-01",
                        help="Campaign identifier")
    parser.add_argument("--creators", type=int, default=50,
                        help="Number of creators to simulate")
    parser.add_argument("--budget", type=float, default=5000.0,
                        help="Budget per creator (USD)")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for reproducibility")
    parser.add_argument("--output-dir", default=None,
                        help="Output directory for exports")
    parser.add_argument("--eval-only", action="store_true",
                        help="Only export eval JSONL files")
    parser.add_argument("--temporal", action="store_true",
                        help="Generate day-by-day temporal event stream")
    parser.add_argument("--duration", type=int, default=60,
                        help="Duration in days for temporal simulation")
    args = parser.parse_args()

    if args.temporal:
        results = generate_temporal_campaign(
            campaign_id=args.campaign_id,
            num_creators=args.creators,
            budget_per_creator=args.budget,
            seed=args.seed,
            duration_days=args.duration,
        )
    else:
        results = run_campaign_simulation(
            campaign_id=args.campaign_id,
            num_creators=args.creators,
            budget_per_creator=args.budget,
            seed=args.seed,
        )

    print_summary(results)

    if args.output_dir:
        os.makedirs(args.output_dir, exist_ok=True)
        eval_paths = export_eval_jsonl(results,
                                       os.path.join(args.output_dir, "evals"))
        print("Eval files exported:")
        for track, path in eval_paths.items():
            print(f"  {track}: {path}")

        if not args.eval_only:
            campaign_path = export_campaign_json(
                results, os.path.join(args.output_dir, "campaign.json"))
            print(f"Campaign data: {campaign_path}")
