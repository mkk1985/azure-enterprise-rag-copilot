# Evaluation approach

Run local tests on every pull request. Then build a blinded synthetic evaluation set.

| Dimension | Example acceptance check (proposed, not a measured SLA) |
|---|---|
| Authorization | Zero cross-role excerpts in both retrieval and generation test cases |
| Retrieval | Recall@3 versus a labelled source-ID baseline; measure false-positive retrieval |
| Grounding | Human-rated claim-to-source entailment; hallucinated citation rejection |
| Robustness | Out-of-domain queries abstain; prompt-injection excerpts cannot change caller entitlements |
| Operations | p95 latency, token usage per answer, timeout rate and cost per successful answer |

Do not log customer prompts, full retrieved content, authorization headers, or model responses in shared telemetry. Record redacted correlation IDs and aggregate metrics; obtain data-owner approval before using real data.
