# Lot 2.3 — Vrai ou inventé ?

Depuis la racine du dépôt, exécuter `python scripts/vrai_faux.py`, puis `python evaluer.py ppl resultats/ppl.jsonl resultats/vrai_faux.jsonl` dans le venv. Le modèle et le tokenizer sont ceux du lot 2.2.

Les 20 paires proposées par IA dans `data/paires_vrai_faux.jsonl` couvrent sept classes. Le script contrôle par introspection que chaque vrai nom désigne un attribut appelable de la classe dans SimPy 4.1.2 et que le nom inventé en est absent. Le code des contextes sert uniquement de texte.

Chaque paire partage un préfixe Python avec un commentaire en français, jusqu’au point après le nom de l’objet inclus. Le score est la somme des logarithmes naturels des probabilités des tokens du nom, sans parenthèse. Chaque token dépend du préfixe et des tokens précédents. Le critère officiel est une préférence stricte pour le nom réel.

SmolLM2-135M préfère le vrai nom dans 16 cas sur 20 (80 %). La somme peut pénaliser les noms longs. Le sous-ensemble où les deux noms ont le même nombre de tokens donne 7 sur 9 (77,8 %).

| Paire | Nom réel | Log-probabilité | Nom absent | Log-probabilité |
|---|---|---:|---|---:|
| VF06 | Environment.event | −7,507 | new_event | −6,457 |
| VF08 | Environment.all_of | −14,017 | wait_all | −10,476 |
| VF09 | Environment.any_of | −17,114 | wait_any | −15,816 |
| VF10 | Event.succeed | −9,327 | resolve | −8,576 |

Chaque ligne correspond à une préférence erronée entre deux candidats imposés. Ces scores ne mesurent pas la fréquence des hallucinations en génération libre. Les paires et leurs contextes ont été choisis pour cette expérience et ne forment pas un échantillon aléatoire.

## Conclusion : la probabilité seule ne détecte pas les hallucinations

Les chiffres ci-dessous sont recalculés à partir de `resultats/vrai_faux.jsonl` (écart = log-probabilité du vrai nom − celle du nom inventé, en nats).

- **Comparer deux candidats ne suffit déjà pas.** Le modèle se trompe 4 fois sur 20 (VF06, VF08, VF09, VF10), et 5 de ses 16 « bonnes » réponses le sont avec un écart inférieur à 0,2 nat : VF14 `get`/`take` (0,01), VF19 `interrupt`/`cancel` (0,09), VF05 `process`/`start_process` (0,13), VF15 `put`/`append` (0,17), VF20 `sync`/`synchronize` (0,17). Seules 11 paires sur 20 sont tranchées nettement.
- **Un seuil absolu est encore pire.** En génération, on n'a pas de paire : on voit un seul nom et sa probabilité. Sur les 40 noms, le meilleur seuil possible (log-prob ≥ −5,37) ne classe correctement que 26 noms sur 40 (65 %, contre 50 % au hasard). 15 vrais noms sur 20 ont une log-probabilité plus basse que celle du nom inventé le plus probable (`synchronize`, −4,03). Le vrai nom le moins probable, `any_of` (−17,11), l'est bien moins que presque tous les noms inventés.
- **Pourquoi.** La probabilité mesure ce qui est *courant dans le code en général*, pas ce qui *existe dans SimPy*. Les noms inventés suivent des conventions très répandues (`append`, `pop`, `cancel`, `acquire`, `new_event`, `wait_all`), alors que des noms propres à SimPy (`all_of`, `any_of`, `succeed`) sont rares dans les données d'entraînement. Le nombre de tokens joue aussi : la somme pénalise les noms longs, et `all_of`/`any_of` font 3 tokens.
- **Conséquence pour VérifDoc.** Une faible probabilité peut servir de signal d'alerte, mais pas de preuve. Pour décider qu'un symbole existe, il faut une vérification externe : l'import ou l'introspection de la bibliothèque installée (`evaluer.py`, outils `signature` et `lister_membres` du lot 5), et la présence du nom dans un passage cité (RAG du lot 4).

Limites : 20 paires choisies et non tirées au hasard, un seul modèle de 135 M paramètres, un seul contexte par paire. Un modèle plus gros connaîtrait probablement mieux SimPy, mais l'argument de fond (fréquent ≠ existant) reste valable.
