# Evaluation rubric (proposal section 12)

Primary question: Does the Critic step improve answers compared with the
Master alone, and at what cost?

## Conditions

- Experiment A: Master only.
- Experiment B: Master + Critic + revision, same prompts and generation settings.

## Test set

40 questions across 4 categories (10 each), frozen before running:
factual, multi-part instruction, ambiguous request, false premise.
See questions.json. A 40-question pilot is preliminary, not proof of
broad reliability.

## Metrics per answer pair

- Accuracy (1 to 5)
- Instruction-following (1 to 5)
- Clarity (1 to 5)
- Hallucination: any unsupported factual claim (yes/no)
- Errors introduced during revision (correct in A, wrong in B)
- Critic detection rate (flagged issues scorers confirm as real)
- Latency per request and cost per completed question

Scoring is blind: scorers see answer pairs with labels removed.
Report results either way, including cases where the Critic made an
answer worse. No results are recorded in this repo yet.
