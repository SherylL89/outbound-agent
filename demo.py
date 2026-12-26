"""Synthetic demonstration. All state disappears on exit."""
from pilot import Pilot
from workflow import MailCheck, claim_reply, display, jobs_at

NOW = "2026-11-11T20:00:00Z"


def example():
    config = dict(
        workflow="production", mode="production", approval_flow="single_confirmation",
        timezone="America/New_York", holidays=[], send_hours={"start": 9, "end": 22},
        activated_at=NOW, connections={"simulated_mail": True, "simulated_chat": True},
        slack_channel="reviews", mailbox="team@example.org", escalation_user="admin",
        allowed_recipients=["creator@example.org"], released_reply_creators=["demo"],
        owners={"reviewer": "Example reviewer"},
        registered_threads={"demo": dict(email="creator@example.org", thread_id="conversation",
                                         message_ids=["in-1"], reply_subject="Re: Project", slack_ts="100")})
    ledger = Pilot(":memory:", config)
    with ledger.tx():
        ledger.db.execute("INSERT INTO creators(id,name,email,batch,owner,gmail_thread) VALUES(?,?,?,?,?,?)",
                          ("demo", "Example", "creator@example.org", "demo", "reviewer", "conversation"))
    ledger.ingest({"id": "in-1", "thread_id": "conversation", "from": "creator@example.org",
                   "subject": "Project", "received_at": NOW, "labels": ["interested"],
                   "confidence": 1, "evidence": "Can you share the timeline?"})
    action = ledger.propose("demo", "reply", {
        "from": config["mailbox"], "to": "creator@example.org", "subject": "Re: Project",
        "body": "Thanks for your interest. We are confirming the timeline.", "reply_message_id": "in-1"}, NOW)
    return ledger, action


def simulate_review(ledger, action):
    ledger.publish(action["id"], "101")
    ledger.confirm(action["id"], dict(id="102", actor="reviewer", channel="reviews",
                   thread_ts="100", at=NOW, text=display(action).split("reply with ")[-1]))
    return MailCheck("conversation", "team@example.org", NOW, NOW, "in-1", True, True)


if __name__ == "__main__":
    db, draft = example()
    print("OFFLINE SIMULATION", jobs_at(NOW), display(draft), sep="\n")
    checked = simulate_review(db, draft)
    reservation = claim_reply(db, draft["id"], checked, NOW)
    db.commit(draft["id"], reservation["claim_token"], "simulated-receipt", "conversation", NOW)
    print("Simulated final status:", db.action(draft["id"])["status"], "| External messages: 0")
    db.db.close()
