## Configurations (15 tâches × 5 essais)

| config | essais | pass@1 | pass@5 | pass^5 | tâches résolues ≥ 1 fois | étapes moy. | latence méd. (s) | latence p95 (s) |
|---|---|---|---|---|---|---|---|---|
| llm_seul | 75 | 0.027 | 0.067 | 0.000 | 1 | 1.000 | 3.391 | 9.167 |
| rag_un_coup | 75 | 0.053 | 0.133 | 0.000 | 2 | 1.000 | 3.697 | 7.222 |
| agent | 75 | 0.053 | 0.067 | 0.000 | 1 | 3.680 | 12.708 | 22.436 |

## Succès par tâche (sur 5 essais)

| tâche | difficulté | llm_seul | rag_un_coup | agent |
|---|---|---|---|---|
| T01 | facile | 0 | 3 | 0 |
| T02 | facile | 0 | 0 | 0 |
| T03 | facile | 0 | 0 | 0 |
| T04 | facile | 0 | 0 | 0 |
| T05 | facile | 0 | 0 | 0 |
| T06 | facile | 2 | 0 | 4 |
| T07 | facile | 0 | 0 | 0 |
| T08 | moyenne | 0 | 1 | 0 |
| T09 | moyenne | 0 | 0 | 0 |
| T10 | moyenne | 0 | 0 | 0 |
| T11 | difficile | 0 | 0 | 0 |
| T12 | difficile | 0 | 0 | 0 |
| T13 | difficile | 0 | 0 | 0 |
| T14 | difficile | 0 | 0 | 0 |
| T15 | difficile | 0 | 0 | 0 |

## Agent : usage des outils

| outil | appels | appels par essai |
|---|---|---|
| rechercher_doc | 71 | 0.947 |
| signature | 54 | 0.720 |
| lister_membres | 45 | 0.600 |
| executer_python | 35 | 0.467 |

| indicateur | valeur |
|---|---|
| essais sans aucun appel d'outil | 0 |
| essais arrêtés par la limite d'étapes | 0 |
| code final repris du dernier executer_python | 0 |
| executer_python : statuts | ok 30, erreur 5 |
| essai qui a exécuté du code puis réussi | 0 |
