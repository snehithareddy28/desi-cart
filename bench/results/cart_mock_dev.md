## Cart benchmark (mock catalogue, dev split, 129 lists)

| view | config | lines | product | amount | line | asked | confident-wrong | whole list | searches/line |
|---|---|---|---|---|---|---|---|---|---|
| matcher | full | 220 | 0.986 | 0.986 | 0.986 | 0.045 | 0.014 | 0.977 | 1.0 |
| matcher | -goto | 220 | 0.986 | 0.986 | 0.986 | 0.045 | 0.014 | 0.977 | 1.0 |
| matcher | -size | 220 | 0.986 | 0.982 | 0.982 | 0.068 | 0.005 | 0.969 | 1.0 |
| matcher | -typeword | 220 | 0.968 | 0.968 | 0.968 | 0.045 | 0.032 | 0.946 | 1.0 |
| matcher | -fallback | 220 | 0.986 | 0.986 | 0.986 | 0.045 | 0.014 | 0.977 | 1.0 |
| matcher | fuzzy-name-only | 220 | 0.941 | 0.936 | 0.936 | 0.032 | 0.064 | 0.891 | 1.0 |
| matcher | search-top1 | 220 | 0.745 | 0.741 | 0.741 | 0.032 | 0.259 | 0.682 | 1.0 |
| e2e (rules parser) | full | 220 | 0.982 | 0.950 | 0.950 | 0.045 | 0.045 | 0.899 | 1.05 |
