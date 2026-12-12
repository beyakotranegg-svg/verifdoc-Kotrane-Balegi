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
