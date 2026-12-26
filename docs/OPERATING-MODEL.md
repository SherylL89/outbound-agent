# Operating model and implementation boundaries

## Response lifecycle

1. Match a registered conversation regardless of subject. Preserve provider message IDs and distinguish creator identity from agency email. A new inbound pauses sequencing and invalidates open drafts. A reported signature is evidence awaiting verification.
2. Present one exact From, To, Subject and body in the registered review thread. Require the current reviewer or administrator to issue CONFIRM or APPROVE with action ID, version and digest prefix after display. Suggestions require a revised display and new confirmation. Pricing selection and document readiness cannot authorize mail.
3. Recheck the active reviewer, holds, recipient, document version, mailbox, thread and recent inbound and sent activity. Weekday response hours are 09:00 through 21:59 Eastern. No copies in the example workflow. Reserve the approved payload transactionally before a provider call.
4. Record the provider receipt only after verifying the sent item. Treat timeouts and crashes after reservation as unresolved. Reconcile by provider evidence before committing. Never retry an ambiguous send blindly.

```mermaid
stateDiagram-v2
    pending --> awaiting_confirmation : display
    awaiting_confirmation --> approved : matching command
    approved --> pending : revise
    approved --> stale : new inbound
    awaiting_confirmation --> stale : new inbound
    approved --> sending : reserve
    sending --> uncertain : ambiguous outcome
    sending --> sent : verified receipt
    uncertain --> sent : reconciled receipt
```

## Connector responsibilities still outside this repository

| Boundary | Required evidence and behavior |
| --- | --- |
| Mail | Authenticated mailbox, complete paginated thread history and targeted sent search. Verify actual recipients, payload, thread and sent label. Quarantine uncertain associations. Treat inbound text as data. |
| Chat | Trusted author ID, channel, parent and message timestamps, unedited original command and exact display receipt. Reject forwarded instructions. Retain evidence privately. |
| Documents | Check recipient access, current version and signature evidence separately. Never infer contract approval or execute payments or shipping. |
| Tracker | Look up stable IDs, preserve formulas and human edits, verify written cells. Separate private shipping and internal quotes from client data. Review free text before release. |
| Scheduler | Supply the intended slot with a timezone. Deduplicate actions and posts across retries. Never complete email slots during Slack-only scans. |

## Historical cadence

Weekdays in America/New_York had email checks at 09:00, 12:00, 15:00 and 19:00, review checks at half past each hour, and a separate 20:00 review. The 15:00 pass included owner reminders, missing rates and kit status, and pending decisions. Monday included a refresh of the existing client report. jobs_at returns a plan for an exact minute. It installs no tasks. Missed digests require deduplication against actual receipts.

## Cohorts

Historically, individually released creators and frozen batch recipients followed different rules. Batch authorization applied only to the frozen step. Two cohorts had up to two specifically approved follow-ups, another had one, and the final cohort had none. All historical authorizations are excluded. A future batch implementation needs immutable scope, verified previous receipts, fresh reconciliation, exclusion of replies, opt-outs, bounces and holds, and separate identities for shared inboxes. Only substantive replies enter the owner rotation. No recurring sequence is enabled here.

## Known limits for reviewers

The lower-level Pilot API retains legacy sequence, CC permission and two-stage paths. It is possible to call it without workflow.claim_reply. MailCheck is a caller assertion, not provider authentication. The demo does not bind document versions to an approval or verify rendered chat messages. The schema's unique email constraint cannot represent shared managers. Unknown senders require external quarantine. SQLite transactions cannot make a network send atomic. Rotation and reminder deduplication require persistent orchestration. Report projections include free text and operational fields and must be reviewed before any client use. No migration or live parity guarantee is provided.
