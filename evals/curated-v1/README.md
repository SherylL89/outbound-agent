# Cold outreach benchmark v1

This fixed, English-language challenge set measures the offline rules in eval_runner.py. It contains 64 original, fictional messages authored and checked by the assistant. No production messages or simulator output were used. The assistant reviewed each input and cross-checked the labels in a second pass before scoring. There has been no independent human sign-off. The balanced mix deliberately emphasizes difficult cases and does not estimate live accuracy.

## Label decisions

- Classify the sender’s main intent. A permanent opt-out takes priority over a polite refusal. A refusal of one campaign leaves future contact open. Automatic absence messages and delivery failures take priority over incidental wording.
- A concrete scheduling request outranks general enthusiasm or a promise to send pricing later. A quote following a past meeting counts as pricing. A question about the client's budget alone is uncertain. Silence is outside the scope of a reply classifier.
- Extract the current fee for the proposed work in its stated currency. Prefer the revised price, combined offer or full fee over earlier numbers, reference rates, add-ons, deposits and client budgets. Use the quoted platform combination. A sponsor segment is an integration and a whole video about one product is dedicated.
- Return no quote when the message lacks a price or currency, only asks about a budget, or lists mutually exclusive alternatives without a primary offer. The runner represents this as a null amount.
- Four examples cover each of eight reply labels. Four quotes cover each of seven scopes, with four additional no-quote cases. Classification requires an exact label. Extraction requires matching scope and currency with a 5% amount tolerance, or a correct abstention.

## Repeat the check

From the repository root, run both commands in order. A nonzero score exit means at least one track missed its threshold.

```sh
(cd evals/curated-v1 && shasum -a 256 -c SHA256SUMS) &&
python3 eval_runner.py --eval-dir evals/curated-v1 --threshold classification=0.80 extraction=0.70
```

Keep generated datasets in a separate directory. Preserve v1 and create a new version for corrections or expanded coverage. Once used to tune rules, these cases are regression tests. Reserve new unseen messages for future independent assessment.

See [baseline results](baseline.md) for the original predictions and [rerun results](rerun.md) for the corrected predictions.
