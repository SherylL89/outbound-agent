# Agent council review

Paste the following into the council with this repository attached.

> Review this offline creator outreach agent for possible future deployment. Run the demo and tests in isolation. Use synthetic examples only. Do not connect accounts, schedule tasks, send messages, upload data or change production state. Review the current single-confirmation path separately from legacy paths.
>
> Assign independent perspectives on workflow correctness, privacy, reliability, integration design and operator experience. Trace one successful reply, a change after confirmation, a shared manager, a stale document, an unsubscribe and a timeout after provider acceptance. Try to reproduce each failure with a minimal test.
>
> For each finding give severity, file and function, evidence, affected invariant, smallest useful fix and an acceptance test. Distinguish reproduced defects from unimplemented adapter requirements. Resolve disagreements against the code and record any remaining uncertainty. End with a prioritized backlog and separate readiness decisions for offline review, read-only integration and supervised sending.

## Questions to settle

- Can any caller bypass the current policy or claim twice through another action? What happens on a crash between reservation and delivery?
- Can a reviewer change, edited prompt, new document or unrelated thread leave a stale approval usable?
- How should creator identity be modeled when multiple people share one manager?
- Can a client export leak raw fees, shipping details or internal notes? Which fields should be allowlisted?
- Where should a single active installation be enforced, and how should missed slots be reconciled across daylight saving changes?

A passing offline suite establishes only the covered local behavior. Require separate evidence for connector identity, live reconciliation, redaction, concurrency and recovery before recommending production use.
