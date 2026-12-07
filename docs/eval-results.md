# Eval results: local-shop (2026-12-07)

Average over runs. Team = Mapper + Planner + parallel Workers with personas + Judge + Reporter + Reproducer. Baseline = one agent with the same Judge.

| Setup | Runs | recall | precision | false_alarms | duplicates | llm_calls | tokens | seconds |
|---|---|---|---|---|---|---|---|---|
| team | 2 | 88% | 100% | 0.0 | 1.5 | 98 | 91,074 | 508 |
| baseline | 2 | 38% | 100% | 0.0 | 0.5 | 8.5 | 7,325 | 46 |

Each run:

| Setup | Run | Recall | Precision | Found | Missed |
|---|---|---|---|---|---|
| team | 20261207-171317-local-shop.json | 75% | 100% | B1 B2 B3 | B4 |
| team | 20261207-172255-local-shop.json | 100% | 100% | B1 B2 B3 B4 |  |
| baseline | baseline-20261207-171404 | 25% | 100% | B2 | B1 B3 B4 |
| baseline | baseline-20261207-172354 | 50% | 100% | B2 B3 | B1 B4 |
