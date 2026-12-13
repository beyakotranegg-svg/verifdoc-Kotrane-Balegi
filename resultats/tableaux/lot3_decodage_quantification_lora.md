## Décodage : LLM seul, qwen3:1.7b Q4_K_M, 15 tâches × 5 essais

| température | pass@1 | pass@5 | tâches résolues au moins une fois | codes distincts / tâche |
|---|---|---|---|---|
| 0.000 | 0.000 | 0.000 | 0 | 1.733 |
| 0.400 | 0.040 | 0.133 | 2 | 4.533 |
| 0.800 | 0.040 | 0.067 | 1 | 4.800 |
| 1.200 | 0.040 | 0.067 | 1 | 5.000 |

### Réussites par tâche (sur 5 essais)

| tâche | T=0.0 | T=0.4 | T=0.8 | T=1.2 |
|---|---|---|---|---|
| T01 | 0 | 0 | 0 | 0 |
| T02 | 0 | 0 | 0 | 0 |
| T03 | 0 | 0 | 0 | 0 |
| T04 | 0 | 1 | 0 | 0 |
| T05 | 0 | 0 | 0 | 0 |
| T06 | 0 | 2 | 3 | 3 |
| T07 | 0 | 0 | 0 | 0 |
| T08 | 0 | 0 | 0 | 0 |
| T09 | 0 | 0 | 0 | 0 |
| T10 | 0 | 0 | 0 | 0 |
| T11 | 0 | 0 | 0 | 0 |
| T12 | 0 | 0 | 0 | 0 |
| T13 | 0 | 0 | 0 | 0 |
| T14 | 0 | 0 | 0 | 0 |
| T15 | 0 | 0 | 0 | 0 |

### Échecs par exception (scripts/erreurs_decodage.py)

| exception | llm_seul_T0.0 | llm_seul_T0.4 | llm_seul_T0.8 | llm_seul_T1.2 | q8_0_T0.0 | total |
|---|---|---|---|---|---|---|
| AssertionError | 29 | 20 | 18 | 20 | 43 | 130 |
| TypeError | 20 | 27 | 20 | 15 | 9 | 91 |
| ImportError | 6 | 10 | 12 | 10 | 5 | 43 |
| NameError | 6 | 5 | 6 | 10 | 1 | 28 |
| AttributeError | 4 | 1 | 10 | 11 | 1 | 27 |
| SyntaxError | 5 | 3 | 2 | 0 | 5 | 15 |
| RuntimeError | 5 | 2 | 1 | 1 | 0 | 9 |
| ModuleNotFoundError | 0 | 0 | 1 | 3 | 0 | 4 |
| UnboundLocalError | 0 | 2 | 1 | 0 | 0 | 3 |
| RecursionError | 0 | 1 | 1 | 0 | 0 | 2 |
| IndentationError | 0 | 1 | 0 | 1 | 0 | 2 |
| Timeout | 0 | 0 | 0 | 1 | 0 | 1 |

## Quantification (GPU, Ollama)

| quantif. | paramètres | fichier (Go) | bits/poids effectifs | calcul nominal 4,85/8,5 bits (Go) | mémoire ollama ps (Go) | RSS ajoutée (Go) | débit sortie (tok/s) | débit invite (tok/s) | latence méd. 200 tok (s) | pass@1 T=0 |
|---|---|---|---|---|---|---|---|---|---|---|
| Q4_K_M | 2031739904 | 1.359 | 5.350 | 1.232 | 1.707 | 0.965 | 99.170 | 909.860 | 4.141 | 0.000 |
| Q8_0 | 2031739904 | 2.220 | 8.740 | 2.159 | 2.768 | 1.187 | 63.205 | 749.230 | 5.290 | 0.147 |

## LoRA

| paramètres entraînables (code) | calcul à la main | part du modèle | pas | durée (s) | perte val avant | perte val après |
|---|---|---|---|---|---|---|
| 1638400 | 1638400 | 0.45 % | 177 | 1159.300 | 1.801 | 0.512 |
