# Memory evaluation: recorded clips split

7 recorded clips (development, few episodes: read as a first look); 63 questions. Definitions: docs/phase_2.md.
Questions whose true answer is "unknown": 7.
Shortcut probe (guessing from the other episodes' answers, without looking): 59/63 = 0.937.

| variant | accuracy [95% CI] | wrong | unknown | false facts | differs from full | ms/observation | ms/question | KB |
|---|---|---|---|---|---|---|---|---|
| full | 0.968 [0.905, 1.000] | 0.032 | 0.111 | 6/73 | 0.000 | 0.08 | 0.20 | 109 |
| raw_history | 0.937 [0.841, 1.000] | 0.063 | 0.111 | - | 0.036 | 0.00 | 0.13 | 68 |
| current_frame | 0.698 [0.587, 0.778] | 0.206 | 0.206 | 4/53 | 0.339 | 0.09 | 0.09 | 28 |
| last_10 | 0.698 [0.587, 0.778] | 0.206 | 0.206 | 4/54 | 0.339 | 0.06 | 0.13 | 56 |
| masked | 0.111 [0.111, 0.111] | 0.000 | 1.000 | - | 1.000 | 0.08 | 0.01 | 109 |
| altered | 0.238 [0.222, 0.270] | 0.762 | 0.111 | - | 0.857 | 0.08 | 0.20 | 109 |
| no_verification | 0.937 [0.841, 1.000] | 0.063 | 0.111 | 11/87 | 0.036 | 0.08 | 0.23 | 109 |
| no_confidence | 0.968 [0.905, 1.000] | 0.032 | 0.111 | 6/73 | 0.000 | 0.08 | 0.23 | 106 |
| no_contradiction | 0.952 [0.889, 1.000] | 0.048 | 0.111 | 6/83 | 0.018 | 0.08 | 0.22 | 109 |
| no_retrieval | 0.476 [0.302, 0.635] | 0.222 | 0.413 | - | 0.554 | 0.08 | 0.12 | 109 |

## Full memory minus each variant (paired)

| variant | accuracy difference [95% CI] | only full right | only variant right | McNemar p |
|---|---|---|---|---|
| raw_history | +0.032 [+0.000, +0.079] | 2 | 0 | 0.5 |
| current_frame | +0.270 [+0.222, +0.333] | 17 | 0 | 1.5e-05 |
| last_10 | +0.270 [+0.222, +0.333] | 17 | 0 | 1.5e-05 |
| masked | +0.857 [+0.794, +0.889] | 54 | 0 | 1.1e-16 |
| altered | +0.730 [+0.667, +0.778] | 47 | 1 | 3.5e-13 |
| no_verification | +0.032 [+0.000, +0.079] | 2 | 0 | 0.5 |
| no_confidence | +0.000 [+0.000, +0.000] | 0 | 0 | 1 |
| no_contradiction | +0.016 [+0.000, +0.048] | 1 | 0 | 1 |
| no_retrieval | +0.492 [+0.349, +0.651] | 31 | 0 | 9.3e-10 |

## Accuracy by question type

| variant | changed (7) | count (7) | location (14) | order (14) | presence (14) | unseen (7) |
|---|---|---|---|---|---|---|
| full | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 1.00 |
| raw_history | 0.86 | 1.00 | 1.00 | 0.86 | 0.93 | 1.00 |
| current_frame | 0.00 | 1.00 | 0.86 | 0.43 | 0.86 | 1.00 |
| last_10 | 0.00 | 1.00 | 0.86 | 0.43 | 0.86 | 1.00 |
| masked | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| altered | 0.86 | 0.14 | 0.00 | 0.00 | 0.07 | 1.00 |
| no_verification | 0.86 | 1.00 | 1.00 | 0.86 | 0.93 | 1.00 |
| no_confidence | 0.86 | 1.00 | 1.00 | 1.00 | 0.93 | 1.00 |
| no_contradiction | 0.71 | 1.00 | 1.00 | 1.00 | 0.93 | 1.00 |
| no_retrieval | 0.71 | 0.14 | 0.57 | 0.21 | 0.43 | 1.00 |

## Wrong answers (full memory)

| clip | question | asked | right answer | memory said |
|---|---|---|---|---|
| moved_20261214-033646 | presence | {'entity': 'obj2'} | present | absent |
| moved_20261214-033646 | changed | {'since': 19} | ['obj1'] | ['obj1', 'obj2'] |

Vision adapter: 26.5 ms per processed frame (median 25.6, 574 frames).
