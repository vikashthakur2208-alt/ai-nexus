# AI Nexus evaluation results summary

- Generated: 2026-12-14  |  Mode: **mock**
- Providers: MOCK fake offline providers (not Meta AI)
- Questions: 40 (sha256 `76914a161a367c1f...`)

## Experiment A (Master only)
- Completed 40/40, failed 0, avg latency 0.000002s

## Experiment B (Master + Critic + revision)
- Completed 40/40, failed 0
- Paths: {'master_only': 33, 'revised': 7}  |  Verdicts: {'accept': 33, 'revise': 7}
- Model calls: 87 total, 2.175 per question, avg latency 0.000015s

## By category (n / B completed / B revised)
- ambiguous request: 10 / 10 / 0
- factual: 10 / 10 / 2
- false premise: 10 / 10 / 2
- multi-part instruction: 10 / 10 / 3

## Notes
- MOCK RUN: FAKE offline rule-based test providers (not Meta AI, no network, no model). Metrics are orchestration plumbing checks only.
- Blind human scoring per rubric.md is NOT done by this script; no accuracy/hallucination claim is made from this summary.
- 40-question pilot is preliminary, not proof of broad reliability.

Raw provider logs are intentionally not committed; aggregates only.
