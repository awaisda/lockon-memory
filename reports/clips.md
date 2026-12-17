# Memory evaluation: recorded clips split

7 recorded clips (development, few episodes: read as a first look); 56 questions. Definitions: docs/phase_2.md.
Questions whose true answer is "unknown": 7.
Shortcut probe (guessing from the other episodes' answers, without looking): 52/56 = 0.929.

| variant | accuracy [95% CI] | wrong | unknown | false facts | differs from full | ms/observation | ms/question | KB |
|---|---|---|---|---|---|---|---|---|
| full | 0.964 [0.893, 1.000] | 0.036 | 0.125 | 6/73 | 0.000 | 0.11 | 0.34 | 109 |
| raw_history | 0.929 [0.821, 1.000] | 0.071 | 0.125 | - | 0.041 | 0.00 | 0.18 | 68 |
| current_frame | 0.679 [0.607, 0.750] | 0.232 | 0.214 | 4/53 | 0.367 | 0.09 | 0.12 | 28 |
| last_10 | 0.679 [0.607, 0.750] | 0.232 | 0.214 | 4/54 | 0.367 | 0.08 | 0.16 | 56 |
| masked | 0.125 [0.125, 0.125] | 0.000 | 1.000 | - | 1.000 | 0.14 | 0.01 | 109 |
| altered | 0.268 [0.250, 0.304] | 0.732 | 0.125 | - | 0.837 | 0.16 | 0.43 | 109 |
| no_verification | 0.929 [0.821, 1.000] | 0.071 | 0.125 | 11/87 | 0.041 | 0.11 | 0.32 | 109 |
| no_confidence | 0.964 [0.893, 1.000] | 0.036 | 0.125 | 6/73 | 0.000 | 0.18 | 0.49 | 106 |
| no_contradiction | 0.946 [0.875, 1.000] | 0.054 | 0.125 | 6/83 | 0.020 | 0.19 | 0.50 | 109 |
| no_retrieval | 0.482 [0.321, 0.625] | 0.250 | 0.393 | - | 0.551 | 0.18 | 0.24 | 109 |

## Full memory minus each variant (paired)

| variant | accuracy difference [95% CI] | only full right | only variant right | McNemar p |
|---|---|---|---|---|
| raw_history | +0.036 [+0.000, +0.089] | 2 | 0 | 0.5 |
| current_frame | +0.286 [+0.250, +0.357] | 16 | 0 | 3.1e-05 |
| last_10 | +0.286 [+0.250, +0.357] | 16 | 0 | 3.1e-05 |
| masked | +0.839 [+0.768, +0.875] | 47 | 0 | 1.4e-14 |
| altered | +0.696 [+0.625, +0.750] | 40 | 1 | 3.8e-11 |
| no_verification | +0.036 [+0.000, +0.089] | 2 | 0 | 0.5 |
| no_confidence | +0.000 [+0.000, +0.000] | 0 | 0 | 1 |
| no_contradiction | +0.018 [+0.000, +0.054] | 1 | 0 | 1 |
| no_retrieval | +0.482 [+0.375, +0.643] | 27 | 0 | 1.5e-08 |

## Accuracy by question type

| variant | changed (7) | count (7) | location (14) | order (7) | presence (14) | unseen (7) |
|---|---|---|---|---|---|---|
| full | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 1.00 |
| raw_history | 0.86 | 1.00 | 1.00 | 0.71 | 0.93 | 1.00 |
| current_frame | 0.00 | 1.00 | 0.86 | 0.00 | 0.86 | 1.00 |
| last_10 | 0.00 | 1.00 | 0.86 | 0.00 | 0.86 | 1.00 |
| masked | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| altered | 0.86 | 0.14 | 0.00 | 0.00 | 0.07 | 1.00 |
| no_verification | 0.86 | 1.00 | 1.00 | 0.71 | 0.93 | 1.00 |
| no_confidence | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 1.00 |
| no_contradiction | 0.71 | 1.00 | 1.00 | 1.00 | 0.93 | 1.00 |
| no_retrieval | 0.71 | 0.14 | 0.57 | 0.00 | 0.43 | 1.00 |

## Wrong answers (full memory)

| clip | question | asked | right answer | memory said |
|---|---|---|---|---|
| moved_20261214-033646 | presence | {'entity': 'obj2'} | present | absent |
| moved_20261214-033646 | changed | {'since': 19} | ['obj1'] | ['obj1', 'obj2'] |

Vision adapter: 27.5 ms per processed frame (median 26.1, 574 frames).
