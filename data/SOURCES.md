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

## Guide utilisateur et exemples (complément du corpus)

`data/corpus/simpy_guide.jsonl` (48 entrées) est produit par `scripts/completer_corpus.py` à partir de la même archive source officielle de SimPy 4.1.2 (licence MIT, empreinte SHA-256 ci-dessus), qui autorise la copie et la redistribution avec la notice de licence :
- `docs/simpy_intro/` (introduction) et `docs/topical_guides/` (guides thématiques), découpés à leurs titres de premier niveau : une entrée par section ;
- `docs/examples/*.rst` : une entrée par exemple ; le code (`code/*.py`) et la sortie attendue (`code/*.out`) remplacent les directives `literalinclude`.

Écartés : `docs/about/` (historique, remerciements), `docs/api_reference/` (déjà couvert par les docstrings), `porting_from_simpy2.rst` (il décrit une API de SimPy 2 qui n'existe plus et risquerait de suggérer des noms obsolètes), les pages d'index et les sections de navigation « What's Next ».
Nettoyage : rôles Sphinx (`:class:`~simpy.events.Timeout``) remplacés par le nom affiché (`Timeout`), liens remplacés par leur texte, directives de mise en page (labels, `currentmodule`, `toctree`, `code-block`) retirées.
Chaque ligne garde le format du corpus du kit (`id`, `type` = `guide` ou `exemple`, `module` = fichier source, `signature`, `doc`) avec en plus `source` et `licence`.
Les scripts des lots 2 et 4 déjà mesurés lisent seulement `simpy.jsonl` ; leurs chiffres ne changent donc pas.

## Taille du corpus

Mesurée par `scripts/tokenisation.py` (docstrings) et `python scripts/completer_corpus.py --taille` (tout le corpus), entrées non vides encodées séparément, sans jetons spéciaux. Chiffres dans `resultats/tokenisation.jsonl` et `resultats/taille_corpus.json`.

Symboles documentés dans `simpy.jsonl` : 100 (38 classes, 32 méthodes, 16 propriétés, 11 modules, 3 fonctions).

| Mesure | Docstrings (`simpy.jsonl`) | Guide et exemples (`simpy_guide.jsonl`) | Total |
|---|---:|---:|---:|
| Entrées | 100 | 48 | 148 |
| Caractères (espaces et sauts de ligne compris) | 27 759 | 116 480 | 144 239 |
| Mots (blocs séparés par des blancs) | 4 009 | 16 047 | 20 056 |
| Tokens Qwen3-1.7B | 6 381 | 28 409 | 34 790 |
| Tokens SmolLM2-360M-Instruct | 6 861 | 30 366 | 37 227 |

## Données LoRA

`data/lora/train.jsonl` (261 exemples) et `data/lora/test.jsonl` (30 exemples) sont produits par `scripts/generer_lora.py` (graine 42), au format `messages`. Les faits viennent uniquement du corpus ci-dessus et de l'introspection de SimPy 4.1.2 installé :
- rôle (première phrase de la docstring), signature, valeur par défaut et nature (méthode ou propriété) de chaque symbole documenté ;
- refus pour 32 noms plausibles dont l'absence est vérifiée par `getattr` ;
- 18 exemples de code écrits à la main, exécutés par le script, dont la sortie est comparée à la sortie attendue.
Le jeu de test est stratifié (6 `inexistant`, 6 `code` sur 3 tâches entièrement retenues hors entraînement) et ne partage aucun exemple avec l'entraînement. Le champ `relu` passe à `true` (avec `relu_par`) quand un membre a relu l'exemple à la main.
