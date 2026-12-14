# Memory evaluation: dev split

35 synthetic episodes, not evidence about real perception; 335 questions. Definitions: docs/phase_2.md.
Questions whose true answer is "unknown": 80.

| variant | accuracy [95% CI] | wrong | unknown | false facts | differs from full | ms/observation | ms/question | KB |
|---|---|---|---|---|---|---|---|---|
| full | 1.000 [1.000, 1.000] | 0.000 | 0.239 | 0/325 | 0.000 | 0.10 | 0.27 | 119 |
| current_frame | 0.716 [0.672, 0.767] | 0.155 | 0.367 | 3/228 | 0.373 | 0.10 | 0.07 | 28 |
| last_10 | 0.806 [0.761, 0.855] | 0.119 | 0.313 | 0/260 | 0.255 | 0.06 | 0.09 | 35 |
| masked | 0.239 [0.229, 0.251] | 0.000 | 1.000 | - | 1.000 | 0.09 | 0.01 | 119 |
| altered | 0.358 [0.345, 0.370] | 0.642 | 0.239 | - | 0.843 | 0.09 | 0.20 | 119 |
| no_verification | 0.684 [0.651, 0.714] | 0.316 | 0.146 | 433/1146 | 0.294 | 0.10 | 0.43 | 119 |
| no_confidence | 1.000 [1.000, 1.000] | 0.000 | 0.239 | 0/325 | 0.000 | 0.09 | 0.25 | 115 |
| no_contradiction | 0.991 [0.980, 1.000] | 0.009 | 0.239 | 5/335 | 0.012 | 0.09 | 0.25 | 119 |
| no_retrieval | 0.663 [0.628, 0.695] | 0.125 | 0.451 | - | 0.443 | 0.09 | 0.14 | 119 |

## Full memory minus each variant (paired)

| variant | accuracy difference [95% CI] | only full right | only variant right | McNemar p |
|---|---|---|---|---|
| current_frame | +0.284 [+0.233, +0.328] | 95 | 0 | 5e-29 |
| last_10 | +0.194 [+0.145, +0.239] | 65 | 0 | 5.4e-20 |
| masked | +0.761 [+0.749, +0.771] | 255 | 0 | 3.5e-77 |
| altered | +0.642 [+0.630, +0.655] | 215 | 0 | 3.8e-65 |
| no_verification | +0.316 [+0.286, +0.349] | 106 | 0 | 2.5e-32 |
| no_confidence | +0.000 [+0.000, +0.000] | 0 | 0 | 1 |
| no_contradiction | +0.009 [+0.000, +0.020] | 3 | 0 | 0.25 |
| no_retrieval | +0.337 [+0.305, +0.372] | 113 | 0 | 1.9e-34 |

## Accuracy by question type

| variant | changed (35) | count (35) | heard (10) | location (70) | order (35) | presence (70) | read (10) | unseen (70) |
|---|---|---|---|---|---|---|---|---|
| full | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| current_frame | 0.34 | 0.69 | 0.50 | 0.74 | 0.31 | 0.87 | 0.50 | 1.00 |
| last_10 | 0.34 | 1.00 | 0.50 | 0.93 | 0.37 | 0.93 | 0.50 | 1.00 |
| masked | 0.00 | 0.00 | 0.50 | 0.00 | 0.00 | 0.00 | 0.50 | 1.00 |
| altered | 1.00 | 0.14 | 0.50 | 0.00 | 0.00 | 0.00 | 0.50 | 1.00 |
| no_verification | 0.03 | 0.94 | 1.00 | 0.96 | 0.06 | 0.96 | 1.00 | 0.56 |
| no_confidence | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| no_contradiction | 0.91 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| no_retrieval | 1.00 | 0.14 | 1.00 | 0.67 | 0.40 | 0.44 | 1.00 | 1.00 |
