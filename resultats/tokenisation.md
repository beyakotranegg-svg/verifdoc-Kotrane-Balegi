# Lot 2.1 — Tokenisation

Depuis la racine du dépôt, activer le venv puis exécuter `python -m pip install -r requirements.txt` et `python scripts/tokenisation.py`. Le premier lancement télécharge les tokenizers et configurations publics. Les révisions sont fixées dans le script. Avec les fichiers en cache, définir `HF_HUB_OFFLINE=1` pour travailler hors ligne.

Le fichier `resultats/tokenisation.jsonl` contient les totaux, les découpages et le prompt complet. Une entrée est une docstring non vide, une question seule ou une solution Python. Les entrées sont encodées séparément sans jetons spéciaux. Chaque ratio divise les totaux de la catégorie. Les caractères incluent les espaces et les sauts de ligne. Un mot est un bloc délimité par des blancs, donc `env.timeout(5)` compte comme un mot malgré sa ponctuation.

## Trois découpages observés

- `env.timeout(5)` prend 5 tokens avec Qwen3 et 6 avec SmolLM2. Qwen3 regroupe le point et le nom de méthode dans `.timeout`.
- `initial_time` prend 2 tokens avec Qwen3 et 3 avec SmolLM2. Le premier conserve `_time` ensemble, le second isole le séparateur.
- `Durée : 10 ms` prend 7 tokens avec Qwen3 et 8 avec SmolLM2. Le début du mot se découpe en `Dur` ou en `D` et `ur`. Les deux séparent les chiffres et conservent l’espace avec l’unité. Les chaînes de tokens brutes représentent des octets, ce qui explique les marques d’espace et la représentation des accents.

## Coût du contexte

Le prompt de Q01 contient cinq passages fixes sur Environment. Les pourcentages utilisent max_position_embeddings dans les configurations Hugging Face. Le contexte effectivement alloué par Ollama peut différer. Le gabarit de chat et la réponse sont exclus. Cette expérience mesure la longueur du texte, sans évaluer la qualité de la recherche ni celle des réponses.
