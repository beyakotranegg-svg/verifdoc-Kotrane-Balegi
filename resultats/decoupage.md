# Lot 4.1 — Découpage du corpus SimPy

Depuis la racine du dépôt avec le venv activé, lancer `python -m scripts.decoupage`. Le script utilise le tokenizer Qwen3-1.7B du lot 2, sans charger les poids. Une fois ce tokenizer en cache, la commande fonctionne hors connexion avec HF_HUB_OFFLINE=1.

Chaque passage contient le symbole et la signature en première ligne, puis un extrait de la docstring originale. Les bornes de caractères et de tokens commencent à zéro et excluent la borne de fin. Elles sont relatives à la docstring. Le champ tokens_total inclut aussi le titre. Chaque passage conserve un seul symbole pour permettre la vérification des preuves avec evaluer.py.

| Fichier dans data/passages | Taille maximale du corps | Chevauchement | Passages | Symboles découpés en plusieurs passages | Total avec titres |
|---|---:|---:|---:|---:|---:|
| symbole.jsonl | 256 tokens | 0 | 103 | 3 | 7 725 tokens |
| fenetre.jsonl | 64 tokens | 16 tokens | 163 | 31 | 9 657 tokens |

Le premier réglage conserve 97 docstrings entières. Le second avance de 48 tokens et garde le dernier extrait même s’il est court. Le chevauchement préserve du contexte aux frontières, au prix de répétitions. La taille repart de zéro pour chaque symbole.

Les deux jeux couvrent 100 symboles. Après construction, le script vérifie les 39 preuves des 34 questions documentées avec la fonction est_pertinent de l’évaluateur. Les six questions sans preuve restent disponibles pour tester les refus. Ce contrôle ne mesure ni le rang des passages ni la qualité des réponses.
