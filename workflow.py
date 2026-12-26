"""Offline decision layer. No connector, scheduler or external side effects."""
import json
from dataclasses import dataclass
from zoneinfo import ZoneInfo

from pilot import fingerprint, stamp


def jobs_at(instant):
    """Return work for one scheduled minute. Never replay missed sends."""
    local = stamp(instant).astimezone(ZoneInfo("America/New_York"))
    if local.weekday() >= 5:
        return ()
    if (local.hour, local.minute) == (20, 0):
        return ("slack",)
    if local.hour not in (9, 12, 15, 19):
        return ()
    if local.minute == 30:
        return ("slack",)
    if local.minute != 0:
        return ()
    jobs = ["inbox", "tracker"]
    if local.hour == 15:
        jobs += ["slack", "digest", "due_reminders"]
        if local.weekday() == 0:
            jobs.append("weekly_report")
    return tuple(jobs)


def owner_for_reply(category, cycle, cursor):
    """Caller must persist owner + cursor atomically, once per new creator."""
    if category != "substantive":
        return None, cursor
    if not cycle or cursor < 0 or not all(cycle):
        raise ValueError("Invalid reviewer rotation")
    return cycle[cursor % len(cycle)], cursor + 1


def display(action):
    payload = json.loads(action["payload"])
    if fingerprint(payload) != action["hash"]:
        raise ValueError("Payload changed")
    if set(payload) - {"from", "to", "subject", "body", "reply_message_id"}:
        raise ValueError("Unsupported or undisplayed field")
    for key in ("from", "to", "subject"):
        if not payload[key].strip() or any(c in payload[key] for c in "\r\n"):
            raise ValueError("Invalid header")
    return (f"From: {payload['from']}\nTo: {payload['to']}\nSubject: {payload['subject']}\n\n"
            f"{payload['body']}\n\nTo authorize sending, reply with "
            f"CONFIRM {action['id']} v{action['version']} {action['hash'][:12]}")


@dataclass(frozen=True)
class MailCheck:
    thread: str
    mailbox: str
    inbound_checked_at: str
    sent_checked_at: str
    latest_inbound_id: str
    sent_clear: bool
    documents_ready: bool


def claim_reply(ledger, action_id, check, now):
    """Simulate reservation after a trusted adapter supplies reconciliation evidence."""
    a = ledger.action(action_id)
    cfg = ledger.config
    binding = cfg["registered_threads"][a["creator"]]
    if a["kind"] != "reply" or cfg.get("approval_flow") != "single_confirmation":
        raise ValueError("Only single-confirmation replies supported")
    if not binding.get("slack_ts") or binding["slack_ts"] != a["slack_ts"]:
        raise ValueError("Review thread mismatch")
    if check.thread != binding["thread_id"] or not check.thread:
        raise ValueError("Mail thread mismatch")
    if not check.latest_inbound_id or check.latest_inbound_id != json.loads(a["payload"])["reply_message_id"]:
        raise ValueError("Rebuild reply against latest inbound")
    if check.sent_clear is not True or check.documents_ready is not True:
        raise ValueError("Unresolved sent-mail or document check")
    for value in (check.inbound_checked_at, check.sent_checked_at):
        if not value or not 0 <= (stamp(now) - stamp(value)).total_seconds() <= 120:
            raise ValueError("Invalid reconciliation time")
    display(a)
    return ledger.claim(action_id, check.mailbox, check.inbound_checked_at, now)
