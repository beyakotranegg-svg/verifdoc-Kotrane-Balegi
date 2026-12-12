# Sources des textes utilisés pour les mesures

## Documentation et exemples SimPy

- [SimPy 4.1.2 sur PyPI](https://pypi.org/project/simpy/4.1.2/), licence MIT. Le fichier LICENSE.rst est inclus dans la distribution source.
- `data/corpus/simpy.jsonl` contient la documentation extraite fournie dans le kit VérifDoc. Le script `scripts/nettoyer_corpus.py` traite les méthodes liées par BoundClass. La tokenisation porte sur 100 entrées. Pour la perplexité, les docstrings identiques sont dédupliquées en gardant la première occurrence (84 textes distincts).
- Les sept fichiers Python sous `docs/examples/code/` proviennent de [l’archive source officielle](https://files.pythonhosted.org/packages/4a/38/fb393d1a5c2f35b65609e8d3c39d1508ada6a767c7e624ffa16ed3e84ffd/simpy-4.1.2.tar.gz). Empreinte SHA-256 `76ef36b71e0436ba94e55febc001c78879e493a323f045bbcfbb0b216e9b1fbc`. Le script lit les fichiers en ordre alphabétique, commentaires compris, sans les exécuter. L’archive reste dans le cache local ignoré par Git.

## Français et code du projet

- Tokenisation initiale du lot 2.1 sur les questions seules et les solutions de `scripts/solutions_taches.py`.
- Pour la perplexité, les 40 couples question et réponse attendue de `data/questions.jsonl` sont suivis des 15 énoncés de `data/taches.jsonl`, puis de `data/ppl/simulation_fr.txt`. Ce dernier texte pédagogique sur une bibliothèque municipale a été généré par ChatGPT pour compléter la catégorie française. Il ne fait pas partie du jeu de questions. Les textes techniques contiennent des identifiants anglais.
- Ces textes servent à mesurer la prédiction du prochain token. Les réponses et les tests ne doivent pas être transmis au modèle lors des évaluations de génération.

## Modèle de perplexité

[SmolLM2-135M de Hugging Face](https://huggingface.co/HuggingFaceTB/SmolLM2-135M/tree/93efa2f097d58c2a74874c7e644dbc9b0cee75a2), modèle causal de base. Le script utilise le tokenizer de la même révision. Les poids restent dans le cache Hugging Face.
