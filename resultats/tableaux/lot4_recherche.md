## Recherche (questions avec preuve)

| config | n | rappel@1 | rappel@5 | rappel@10 | MRR |
|---|---|---|---|---|---|
| fenetre_bm25 | 34 | 0.265 | 0.441 | 0.559 | 0.346 |
| fenetre_dense | 34 | 0.412 | 0.529 | 0.647 | 0.468 |
| fenetre_rrf | 34 | 0.294 | 0.500 | 0.647 | 0.377 |
| symbole_bm25 | 34 | 0.382 | 0.559 | 0.588 | 0.443 |
| symbole_dense | 34 | 0.412 | 0.735 | 0.882 | 0.529 |
| symbole_rrf | 34 | 0.353 | 0.588 | 0.794 | 0.461 |

## Rappel@5 par type de question

| config | comparaison | defaut | exception | parametre | reformulation |
|---|---|---|---|---|---|
| fenetre_bm25 | 0.600 | 0.667 | 0.625 | 0.429 | 0.000 |
| fenetre_dense | 0.400 | 0.500 | 0.750 | 0.429 | 0.500 |
| fenetre_rrf | 0.600 | 0.667 | 0.750 | 0.571 | 0.000 |
| symbole_bm25 | 0.800 | 0.667 | 0.750 | 0.714 | 0.000 |
| symbole_dense | 0.800 | 0.833 | 0.875 | 0.571 | 0.625 |
| symbole_rrf | 0.800 | 0.667 | 0.875 | 0.714 | 0.000 |
