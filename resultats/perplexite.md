# Lot 2.2 — Perplexité sur SimPy

Depuis la racine du dépôt, après installation des dépendances dans le venv, exécuter `python scripts/perplexite.py` puis `python evaluer.py ppl resultats/ppl.jsonl`. Le premier lancement télécharge le modèle et les exemples. Voir [les sources](../data/SOURCES.md).

## Protocole

SmolLM2-135M évalue chaque catégorie séparément sur CPU en float32, en mode évaluation. Les documents sont séparés par deux sauts de ligne. Aucun token spécial n’est ajouté. Le premier token sert de contexte. Une première fenêtre de 512 tokens fournit 511 prédictions, puis le décalage est de 256 tokens au maximum. Seules les nouvelles cibles sont comptées. Le contexte peut donc traverser une frontière entre documents de la même catégorie.

| Catégorie | Tokens prédits | Perplexité |
|---|---:|---:|
| Exemples Python | 6 284 | 7,253 |
| Docstrings | 5 780 | 8,685 |
| Français | 5 852 | 11,982 |

La perplexité est l’inverse de la moyenne géométrique des probabilités attribuées aux tokens observés. Ici, les exemples Python sont les plus prévisibles. Les catégories diffèrent par la langue, le format et les sources. Ces mesures ne permettent pas d’isoler l’effet de la langue ou de prédire si un programme généré réussira ses tests.

## Calcul à reproduire sur trois tokens

Le premier token de documentation est « The ». Les trois prédictions suivantes sont enregistrées dans le champ `exemple` de la ligne docstrings. Chaque probabilité est conditionnée par tous les tokens précédents.

| Token | Probabilité | Logarithme naturel |
|---|---:|---:|
| 10120 (espace et deux accents graves) | 0.000013652607 | -11.201580 |
| 8045 (sim) | 0.00027768584 | -8.189020 |
| 1306 (py) | 0.0043936073 | -5.427605 |

La formule est PPL = exp(−(ln p₁ + ln p₂ + ln p₃) / 3). En remplaçant les logarithmes, on obtient exp((11,201580 + 8,189020 + 5,427605) / 3) ≈ 3915,64. Ce début de document avec très peu de contexte et une ponctuation rare illustre la sensibilité de la mesure sur trois tokens. Le score de la catégorie utilise les 5 780 prédictions.
