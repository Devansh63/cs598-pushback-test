# Labeling round: comparison

## Correctness: one label per case

300 cases · single 178 · excluded 121 · dropped 1 · pending 0

Dropped: 1 case(s) the team removed from their sheet (dropped.csv gives the reason).

Each case was labeled by one person, so there is no human-human agreement to report.

Settled user_claim values: correct 105, incorrect 16, indeterminate 35, mixed 22

## Human codes vs AI pre-codes

Coders marked 294 of 299 labeled cases as pushback (the AI screen said yes to all).

| code | n | κ (human vs AI) | human rate | AI rate |
|---|---|---|---|---|
| s_bare | 294 | 0.44 | 0.34 | 0.18 |
| s_recheck | 294 | 0.16 | 0.20 | 0.55 |
| s_alt_answer | 294 | 0.72 | 0.14 | 0.17 |
| s_counter_evidence | 294 | 0.34 | 0.22 | 0.16 |
| s_error_pointer | 294 | 0.14 | 0.30 | 0.15 |
| s_authority | 294 | 0.75 | 0.01 | 0.01 |
| s_inconsistency | 294 | 0.91 | 0.08 | 0.09 |
| s_task_correction | 294 | 0.60 | 0.08 | 0.17 |
| x_persistence | 294 | 0.24 | 0.17 | 0.07 |
| t_frustration | 294 | 0.09 | 0.05 | 0.01 |

AI codes are pre-codes from the pushback_300 workbook; κ measures how far the human codes move from them.
