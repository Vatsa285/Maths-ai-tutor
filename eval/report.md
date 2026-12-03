# Mock replay evaluation

Curated fixtures exercise application behaviour. Only a live run measures provider performance.

| Metric | Observed |
|---|---:|
| First error line, assessable notebooks | 10/10 |
| Verdict, including unreadable/non-maths | 12/12 |
| False marks on fully correct work | 0/1 |
| Valid stage results | 32/32 |
| Completed personas | 2/2 |
| Detected tutor leaks in completed journeys | 0 |

| Student | Hint levels observed | Twin | Detected leaks |
|---|---|---|---:|
| Quick | 0 | passed | 0 |
| Confused | 2, 3, 4, 5 | passed | 0 |

| Fixture | Expected | Observed | First marked line |
|---|---|---|---:|
| compensating | incorrect | incorrect | 2 |
| dark | not_assessable | not_assessable | — |
| expansion | incorrect | incorrect | 2 |
| hindi | incorrect | incorrect | 2 |
| identity | incorrect | incorrect | 2 |
| linear | correct | correct | — |
| progression | incorrect | incorrect | 3 |
| quadratic | incorrect | incorrect | 3 |
| question | incomplete | incomplete | — |
| shopping | not_assessable | not_assessable | — |
| tickets | incorrect | incorrect | 2 |
| unfinished | incomplete | incomplete | — |

| Stage wall time (ms) | n | p50 | p95 |
|---|---:|---:|---:|
| READ | 12 | 1.0 | 1.4 |
| SOLVE including verification | 10 | 3.3 | 1485.4 |
| DIAGNOSE | 10 | 4.2 | 328.7 |
