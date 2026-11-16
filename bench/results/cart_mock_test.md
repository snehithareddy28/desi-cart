## Cart benchmark (mock catalogue, test split, 120 lists)

| view | config | lines | product | amount | line | asked | confident-wrong | whole list | searches/line |
|---|---|---|---|---|---|---|---|---|---|
| matcher | full | 219 | 0.954 | 0.954 | 0.954 | 0.096 | 0.037 | 0.917 | 1.03 |
| matcher | -goto | 219 | 0.954 | 0.954 | 0.954 | 0.096 | 0.037 | 0.917 | 1.03 |
| matcher | -size | 219 | 0.968 | 0.959 | 0.959 | 0.123 | 0.032 | 0.925 | 1.03 |
| matcher | -typeword | 219 | 0.950 | 0.950 | 0.950 | 0.087 | 0.050 | 0.908 | 1.03 |
| matcher | -fallback | 219 | 0.954 | 0.954 | 0.954 | 0.096 | 0.037 | 0.917 | 1.0 |
| matcher | fuzzy-name-only | 219 | 0.858 | 0.849 | 0.849 | 0.014 | 0.151 | 0.742 | 1.02 |
| matcher | search-top1 | 219 | 0.653 | 0.644 | 0.644 | 0.014 | 0.356 | 0.492 | 1.0 |
| e2e (rules parser) | full | 219 | 0.817 | 0.731 | 0.731 | 0.046 | 0.119 | 0.492 | 0.87 |
