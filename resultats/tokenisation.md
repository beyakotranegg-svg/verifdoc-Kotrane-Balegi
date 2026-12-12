# Lot 2.1 — Tokenisation

Depuis la racine du dépôt, activer le venv puis exécuter `python -m pip install -r requirements.txt` et `python scripts/tokenisation.py`. Le premier lancement télécharge les tokenizers et configurations publics. Les révisions sont fixées dans le script. Avec les fichiers en cache, définir `HF_HUB_OFFLINE=1` pour travailler hors ligne.

Le fichier `resultats/tokenisation.jsonl` contient les totaux, les découpages et le prompt complet. Une entrée est une docstring non vide, une question seule ou une solution Python. Les entrées sont encodées séparément sans jetons spéciaux. Chaque ratio divise les totaux de la catégorie. Les caractères incluent les espaces et les sauts de ligne. Un mot est un bloc délimité par des blancs, donc `env.timeout(5)` compte comme un mot malgré sa ponctuation.

## Trois découpages observés

- `env.timeout(5)` prend 5 tokens avec Qwen3 et 6 avec SmolLM2. Qwen3 regroupe le point et le nom de méthode dans `.timeout`.
- `initial_time` prend 2 tokens avec Qwen3 et 3 avec SmolLM2. Le premier conserve `_time` ensemble, le second isole le séparateur.
- `Durée : 10 ms` prend 7 tokens avec Qwen3 et 8 avec SmolLM2. Le début du mot se découpe en `Dur` ou en `D` et `ur`. Les deux séparent les chiffres et conservent l’espace avec l’unité. Les chaînes de tokens brutes représentent des octets, ce qui explique les marques d’espace et la représentation des accents.

## Coût du contexte

Le prompt de Q01 contient cinq passages fixes sur Environment. Les pourcentages utilisent max_position_embeddings dans les configurations Hugging Face. Le contexte effectivement alloué par Ollama peut différer. Le gabarit de chat et la réponse sont exclus. Cette expérience mesure la longueur du texte, sans évaluer la qualité de la recherche ni celle des réponses.

## Chiffres (copiés de `resultats/tokenisation.jsonl`)

| Texte | Mots | Caractères | Tokens Qwen3 | Tokens SmolLM2 | Tokens/mot Qwen3 | Tokens/mot SmolLM2 | Tokens/car. Qwen3 | Tokens/car. SmolLM2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Documentation (anglais, 100 entrées) | 4 009 | 27 759 | 6 381 | 6 861 | 1,59 | 1,71 | 0,230 | 0,247 |
| Questions (français, 40) | 441 | 2 901 | 715 | 932 | 1,62 | 2,11 | 0,246 | 0,321 |
| Code Python (15 solutions) | 417 | 4 516 | 1 187 | 1 427 | 2,85 | 3,42 | 0,263 | 0,316 |

| Prompt RAG de Q01 (5 passages) | Tokens | Fenêtre de contexte (config HF) | Part de la fenêtre |
|---|---:|---:|---:|
| Qwen3-1.7B | 328 | 40 960 | 0,80 % |
| SmolLM2-360M-Instruct | 373 | 8 192 | 4,55 % |

L'écart entre les deux tokenizers est le plus fort sur le français (+30 % de tokens pour SmolLM2) : son vocabulaire, entraîné surtout sur de l'anglais, découpe davantage les mots accentués. Sur la documentation anglaise l'écart n'est que de 7,5 %.
