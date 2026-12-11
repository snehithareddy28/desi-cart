## Parse benchmark (test, 120 lists)

| system | item F1 | qty acc | brand acc | size acc | exact list | p50 latency | tokens |
|---|---|---|---|---|---|---|---|
| rules | 0.802 | 0.866 | 0.973 | 1.000 | 0.483 | 0 ms | 0 |
| llm[claude-haiku-5-5] | 0.941 | 0.981 | 0.990 | 1.000 | 0.858 | 4817 ms | 356309 |
| llm+hints[claude-haiku-5-5] | 0.968 | 0.991 | 0.986 | 1.000 | 0.908 | 4867 ms | 380749 |

Exact-list accuracy by slice:

| system | all | hi | te | kn | ta | en | fraction | brand | size_hint | postfix_qty | no_sep | dozen | hard |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rules | 0.48 | 0.52 | 0.45 | 0.40 | 0.42 | 0.50 | 0.55 | 0.48 | 0.27 | 0.46 | 0.52 | 0.80 | 0.36 |
| llm[claude-haiku-5-5] | 0.86 | 0.83 | 0.80 | 1.00 | 0.83 | 1.00 | 0.84 | 0.82 | 0.64 | 0.84 | 0.96 | 1.00 | 0.68 |
| llm+hints[claude-haiku-5-5] | 0.91 | 0.89 | 0.95 | 0.93 | 0.92 | 0.88 | 0.94 | 0.86 | 0.91 | 0.90 | 1.00 | 1.00 | 0.82 |
