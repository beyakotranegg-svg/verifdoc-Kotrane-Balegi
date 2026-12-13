# Journal de décisions

Une entrée par décision ou expérience, écrite AU MOMENT où elle est prise (le correcteur compare les dates du
journal à celles des commits). Au moins 12 entrées. Une hypothèse réfutée et bien analysée vaut autant
qu'une hypothèse confirmée.

## 2026-12-08 · Membre A · Découpage par symbole ou par fenêtre ?
- **Contexte** : ce qui pose question, avec un exemple réel tiré de vos données.
- **Hypothèse (écrite avant la mesure)** : « le découpage par symbole donnera un meilleur rappel@5 sur les
  questions `parametre`, car ... ». Prédiction chiffrée si possible.
- **Expérience** : configuration, commande exacte, commit (`git rev-parse --short HEAD`).
- **Résultat** : chiffres (copiés de `evaluer.py`), fichier de résultats.
- **Décision** : ce que l'on garde, ce que l'on abandonne, et pourquoi.
- **Ce qui nous a surpris** :

## 2026-12-12 · Membre B (Mariem BALEGI) · Données LoRA générées depuis le corpus et l'introspection
- **Contexte** : le lot 3 demande 150 exemples d'entraînement et 30 de test au format `messages`, réponse JSON `{reponse, symboles, code}`. Écrire 180 exemples à la main n'est pas réaliste à deux jours du rendu, et un modèle qui les rédigerait pourrait inventer des symboles, ce que l'on cherche justement à éviter.
- **Décision** : générer les exemples avec `scripts/generer_lora.py` à partir de `data/corpus/simpy.jsonl` et de `inspect` (signature, défauts, méthode ou propriété), ajouter 32 noms inventés dont l'absence est vérifiée par `getattr`, et 18 exemples de code écrits à la main que le script exécute (sortie comparée à l'attendu). Graine 42. Test stratifié : 6 `inexistant`, 6 `code` (3 tâches entières hors entraînement).
- **Hypothèse (avant la mesure du lot 3)** : sur les 30 exemples de test, SmolLM2-360M-Instruct sans adaptation donnera moins de 30 % de JSON valide ; après LoRA, plus de 90 % de JSON valide et plus de 95 % de symboles existants, car toutes les réponses d'entraînement ne citent que des symboles vérifiés.
- **Risque identifié** : les réponses de type « rôle » recopient la première phrase anglaise de la docstring ; le modèle risque d'apprendre à répondre en anglais. À surveiller sur les sorties du test.
- **Résultat** : 261 exemples d'entraînement, 30 de test, 0 exemple commun (contrôlé par `verifier_depot.py`).

## 2026-12-12 · Membre B (Mariem BALEGI) · Relecture des 30 exemples LoRA de test et vérification de T11/T12
- **Contexte** : il manquait la relecture de 30 exemples LoRA et la vérification des tâches T11 et T12 (proposées par une IA, `verifie_par` vide).
- **Décision** : relecture par les membres, double contrôle par un assistant IA ; `relu_par: B`, `verifie_par: B`.
- **Résultat** : 30/30 exemples jugés justes, 1 imprécision (`Store.put` présenté comme une méthode alors que c'est un BoundClass). T11 et T12 : 10 asserts corrects ; un cas manquant ajouté à T11 (valeur déposée qu'aucune demande n'accepte). 15/15 tâches passent.

## 2026-12-12 · Membre B (Mariem BALEGI) · Vérification de data/questions.jsonl et data/taches.jsonl
- **Contexte** : vérification croisée des 40 questions et des 15 tâches avant la mesure de recherche.
- **Contrôles** : symboles résolus dans SimPy 4.1.2 ; chaque `contient` présent dans la docstring et dans au moins un passage (`est_pertinent` d'`evaluer.py`, découpages symbole et fenêtre) ; noms des 6 questions `inexistant` absents (`hasattr`) ; réponses `exception`/`defaut` rejouées dans SimPy (Q02, Q04, Q05, Q21 à Q28, Q30) ; 15/15 tâches passent `scripts/verifier_taches.py`.
- **Résultat** : aucune réponse fausse. **11 annotations corrigées** (Q04, Q06, Q07, Q13, Q14, Q15, Q16, Q17, Q22, Q30, Q33) : chaque fois, la preuve ne citait qu'un symbole alors qu'un autre passage du corpus porte la même information (docstring identique, ex. `Environment.timeout`/`Timeout`, `Container.put`/`ContainerPut`, `PriorityRequest`/`PriorityResource.request`, `all_of`/`AllOf`), ou la documentation du membre visé par la question (`RealtimeEnvironment.step`, `.strict` pour Q13 et Q14). Un retriever qui renvoyait ce passage était compté en échec. Preuve alternative ajoutée (les preuves d'une question sont alternatives dans `cmd_recherche`). Aucune tâche corrigée.
- **Détail des 11 corrections** (preuve d'origine conservée, preuve alternative ajoutée) :

  | Question | Preuve d'origine (`symbole` : « contient ») | Preuve ajoutée |
  |---|---|---|
  | Q04 | `Container.put` : « ValueError » | `resources.container.ContainerPut` : « ValueError » |
  | Q06 | `Environment.timeout` : « delay » | `Timeout` : « delay » |
  | Q07 | `Environment.timeout` : « delay » | `Timeout` : « delay » |
  | Q13 | `RealtimeEnvironment` : « took too long » | `RealtimeEnvironment.step` : « too slowly » ; `RealtimeEnvironment.strict` : « takes too long » |
  | Q14 | `RealtimeEnvironment` : « strict » | `RealtimeEnvironment.strict` : « set to ``True`` » |
  | Q15 | `Environment.timeout` : « after a \*delay\* » | `Timeout` : « after a \*delay\* » |
  | Q16 | `Container.put` : « enough space » | `resources.container.ContainerPut` : « enough space » |
  | Q17 | `Resource.request` : « maximum capacity » | `resources.resource.Request` : « maximum capacity » |
  | Q22 | `Timeout` : « automatically triggered » | `Environment.timeout` : « automatically triggered » |
  | Q30 | `resources.resource.PriorityRequest` : « preempt » | `PriorityResource.request` : « preempt » |
  | Q33 | `Environment.all_of` : « if all of » ; `Environment.any_of` : « if any of » | `AllOf` : « if all of » ; `AnyOf` : « if any of » |

- **Non corrigé, à discuter** : Q22, Q23 et Q24 sont typées `defaut` mais portent sur un comportement (déclenchement automatique, `target` après la fin, durée de `is_alive`), pas sur une valeur par défaut ; les reclasser ferait passer `defaut` de 6 à 3 (minimum 6). Q18 : `contient` en minuscule (« maximum capacity ») contre « Maximum capacity » dans la doc, sans effet car `evaluer.py` normalise la casse.

## 2026-12-13 · Membre B (Mariem BALEGI) · Compléter le corpus avec le guide utilisateur et les exemples
- **Contexte** : le lot 1 demande de compléter les docstrings du kit avec le guide utilisateur et les exemples du dépôt. `data/corpus/simpy.jsonl` ne contenait que les 100 docstrings (4 009 mots). Or plusieurs questions portent sur des usages décrits surtout dans le guide (ex. Q17 : processus en attente quand toutes les places d'une ressource sont prises ; Q40 : processus en cours, `active_process`).
- **Décision** : `scripts/completer_corpus.py` extrait de l'archive officielle 4.1.2 (MIT, SHA-256 vérifié) `simpy_intro/`, `topical_guides/` et `examples/` vers `data/corpus/simpy_guide.jsonl` (48 entrées, une par section de premier niveau ou par exemple). Écartés : `api_reference/` (doublon des docstrings), `about/`, `porting_from_simpy2.rst` (API de SimPy 2 disparue, risque de noms obsolètes) et les sections « What's Next ». Fichier séparé pour ne pas modifier les mesures des lots 2 et 4 déjà faites sur `simpy.jsonl`.
- **Résultat** : corpus total 148 entrées, 20 056 mots, 34 790 tokens Qwen3 / 37 227 SmolLM2 (`resultats/taille_corpus.json`). Le guide multiplie par 5 la taille du corpus.
- **Hypothèse (à tester au lot 4)** : ajouter le guide au découpage améliorera le rappel@5 des questions `reformulation` (formulées sans nom de fonction, donc plus proches de la prose du guide) d'au moins 10 points, sans gain sur `exception` et `defaut`, dont la réponse est dans les docstrings.
- **Risque** : les sections longues (`resources#Resources`, 1 245 mots ; `monitoring`, 1 333 mots) devront passer par le découpage en fenêtres.

## 2026-12-13 · Membre B (Mariem BALEGI) · Vrai ou inventé : conclusion sur la détection par probabilité
- **Contexte** : `resultats/vrai_faux.md` donnait le taux de préférence (16/20) sans répondre à la question du sujet.
- **Hypothèse (écrite avant le calcul)** : si un seuil absolu de log-probabilité séparait vrais et faux noms, on dépasserait 80 % de noms bien classés sur les 40.
- **Résultat** : réfutée. Meilleur seuil 26/40 (65 %). 15 vrais noms sur 20 sont moins probables que le faux nom le plus probable. 5 des 16 succès par paire ont un écart < 0,2 nat.
- **Décision** : la probabilité reste au plus un signal d'alerte ; l'existence d'un symbole sera vérifiée par introspection (`evaluer.py`, outils de l'agent) et par citation d'un passage.

## 2026-12-13 · Membre B (Mariem BALEGI) · Décodage : pass@1 et pass@5 selon la température
- **Contexte** : lot 3, LLM seul (sans RAG), `qwen3:1.7b` (Q4_K_M, Ollama 0.40.22, `think: false`, CPU), 15 tâches × 5 essais × 4 températures (0 ; 0,4 ; 0,8 ; 1,2), graines 1000 à 1004. Essai sur T01 et T13 : le modèle invente `simpy.now()` et `simpy.sleep()` et oublie `env` dans `Resource(...)`.
- **Hypothèse (avant la mesure)** : pass@1 baisse quand la température monte (meilleur à T = 0, au plus 30 %) ; pass@5 est égal à pass@1 à T = 0 (5 sorties identiques), monte jusqu'à T = 0,8 (au moins +10 points sur pass@1) puis redescend à T = 1,2 quand les sorties deviennent incohérentes.
- **Expérience** : `.venv/Scripts/python scripts/decodage.py --temperatures 0 0.4 0.8 1.2`, puis `python evaluer.py taches data/taches.jsonl resultats/decodage.jsonl --rejouer`.

## 2026-12-13 · Membre B (Mariem BALEGI) · Quantification Q4_K_M contre Q8_0
- **Contexte** : même modèle `qwen3:1.7b` en Q4_K_M (1,4 Go) et `qwen3:1.7b-q8_0` (2,2 Go), sur le CPU seul (AMD Ryzen 5 5600H, 16 Go, GPU désactivé).
- **Hypothèse (avant la mesure)** : Q8_0 occupe environ 1,6 fois plus de mémoire (≈ 8,5 contre ≈ 4,9 bits par poids), génère 30 à 40 % moins de tokens/s (le décodage sur CPU est limité par la bande passante mémoire), et son pass@1 à T = 0 ne dépasse pas celui de Q4_K_M de plus d'une tâche sur 15.
- **Expérience** : `scripts/decodage.py --modele qwen3:1.7b-q8_0 --prefixe q8_0 --temperatures 0` pour pass@1 ; `scripts/quantification.py` lancé seul (rien d'autre sur le CPU) pour débit, latence et mémoire.

## 2026-12-13 · Membre B (Mariem BALEGI) · LoRA écrit à la main sur SmolLM2-360M-Instruct
- **Contexte** : peft et trl ne sont pas installés ; le sujet autorise une boucle PyTorch. `scripts/lora.py` remplace `q_proj`, `k_proj`, `v_proj`, `o_proj` des 32 couches par W x + (α/r) B A x, poids de base gelés, perte sur les seuls tokens de l'assistant. 10 % de `train.jsonl` (26 exemples) gardés pour la validation, graine 42 ; les 30 exemples de test ne servent qu'à la mesure avant/après.
- **Calcul à la main (avant le code)** : d_model = 960, 5 têtes KV de 64 → d_kv = 320. Par couche avec r = 8 : q 8·(960+960) = 15 360 ; k et v 8·(960+320) = 10 240 chacun ; o 15 360 ; soit 51 200 × 32 couches = **1 638 400** paramètres entraînables (0,45 % des 361,8 M).
- **Vérification** : un essai de 3 pas affiche 1 638 400, identique au calcul. Sur cet essai, la base répond en prose et jamais en JSON (2/2).
- **Choix** : r = 8, α = 16, dropout 0,05, AdamW lr 2e-4, échauffement 10 % puis décroissance linéaire, lots de 4, 3 époques, génération gloutonne, 384 tokens au plus. Hypothèse de format inchangée (entrée du 12/12).

## 2026-12-13 · Membre B (Mariem BALEGI) · Résultats du lot 3 (décodage, quantification, LoRA)
- **Commit des mesures** : `db285ff` + scripts du lot 3. Détail et figures : `resultats/lot3.md`.
- **Décodage, hypothèse en partie réfutée.** pass@1 = 0,067 à T = 0 ; 0,4 ; 0,8, puis 0,080 à T = 1,2. pass@5 = 0,067, puis 0,133 à T = 1,2 (`evaluer.py taches … --rejouer`, 0 désaccord). Le plafond « pass@1 ≤ 30 % » est confirmé. La hausse de pass@5 jusqu'à T = 0,8 est réfutée : 13 tâches sur 15 ne sont jamais résolues, et la diversité (1,87 → 4,87 codes distincts par tâche) ne sert à rien quand aucune sortie plausible n'est juste. 345 échecs classés : erreurs d'API inventée (`TypeError` sur `Process`, `simpy.util`, `from simpy import any_of`) et logique fausse (`AssertionError`).
- **Surprise** : à T = 0, les 5 graines ne donnent pas 5 codes identiques (1,87 distincts par tâche ; Q8_0 réussit T03 4 fois sur 5). « T = 0 donc déterministe » ne tient pas avec Ollama sur CPU.
- **Quantification, hypothèse confirmée.** Mémoire `ollama ps` : 1,89 Go (Q4_K_M) contre 2,75 Go (Q8_0), soit 1,46 fois plus ; fichiers 1,36 contre 2,22 Go (1,63 fois). Débit de sortie : 24,5 contre 17,6 tok/s (−28 %, un peu sous la fourchette prévue de 30 à 40 %). pass@1 à T = 0 : 0,067 contre 0,120, moins d'une tâche d'écart. Le calcul tenseur par tenseur retrouve le fichier à 0,5 % près (1,353 et 2,214 Go).
- **Erreur de mesure corrigée** : la première mesure de RSS ne comptait que les processus nommés « ollama » (+13 Mo, puis −1 Mo, des valeurs absurdes). Sous Windows, ce sont les processus `llama-server.exe` qui portent les poids. Script corrigé et mesure relancée.
- **LoRA, hypothèse en partie réfutée.** JSON valide : 0 % avant, 83 % après (prévu > 90 %). Symboles existants : 79 % (prévu > 95 %). Les 5 symboles inexistants viennent tous des 6 questions `inexistant` : le modèle recopie le nom inventé dans `symboles`. Les 5 JSON invalides sont des boucles de génération sur des exemples `code`. Perte de validation : 1,80 → 0,51.
- **Décision** : garder le LoRA pour le format, sans s'y fier pour les faits. Au lot 5, filtrer `symboles` par introspection après génération plutôt que compter sur l'adaptation. Pour un second essai, ajouter des exemples `inexistant` (32 sur 261 aujourd'hui) et une pénalité de répétition à la génération.

## 2026-12-13 · Membre B (Mariem BALEGI) · Tokenisation Qwen3 contre SmolLM2 (entrée écrite après la mesure)
- **Contexte** : lot 2. L'expérience a été menée par le membre A (commit `a7334c9`, 12/12). Elle compare les tokenizers de Qwen3-1.7B et SmolLM2-360M-Instruct sur la documentation SimPy (anglais, 100 docstrings), nos 40 questions (français) et les 15 solutions Python, puis mesure le coût d'un prompt RAG à 5 passages (Q01).
- **Hypothèse** : aucune hypothèse n'a été écrite avant cette mesure. C'est un oubli de notre part. Nous le signalons ici plutôt que de reconstituer après coup une prédiction qui aurait l'air d'avoir été faite avant.
- **Expérience** : `python scripts/tokenisation.py`, révisions des tokenizers fixées dans le script, entrées encodées séparément sans jetons spéciaux. Détail : `resultats/tokenisation.md` et `resultats/tokenisation.jsonl`.
- **Résultat** : tokens par mot, Qwen3 contre SmolLM2 : documentation 1,59 contre 1,71 (+7,5 % pour SmolLM2) ; questions en français 1,62 contre 2,11 (+30 %) ; code 2,85 contre 3,42. Prompt RAG de Q01 : 328 tokens pour Qwen3 (0,80 % d'une fenêtre de 40 960) et 373 pour SmolLM2 (4,55 % de 8 192).
- **Ce qui ressort** : l'écart entre les deux tokenizers est le plus fort sur le français, pas sur le code. Le code coûte le plus de tokens par mot avec les deux tokenizers, car un « mot » comme `env.timeout(5)` regroupe nom, ponctuation et chiffre (5 tokens Qwen3, 6 SmolLM2).
- **Décision** : la taille du contexte n'est pas une contrainte pour le RAG à 5 passages, même avec SmolLM2. Ce qui limite, c'est la latence, qui croît avec le nombre de tokens de l'invite (débit d'invite mesuré au lot 3). Pour le LoRA sur SmolLM2, garder des réponses courtes, puisque le français y coûte 30 % de tokens en plus.

## 2026-12-13 · Membre B (Mariem BALEGI) · Perplexité de SmolLM2-135M par catégorie (entrée écrite après la mesure)
- **Contexte** : lot 2. L'expérience a été menée par le membre A (commit `312f7aa`, 12/12). SmolLM2-135M, CPU, float32, sur trois catégories d'au moins 5 000 tokens : docstrings SimPy, exemples Python, texte français.
- **Hypothèse** : comme pour la tokenisation, aucune hypothèse n'a été écrite avant la mesure. Nous ne la reconstituons pas.
- **Expérience** : `python scripts/perplexite.py` puis `python evaluer.py ppl resultats/ppl.jsonl` ; fenêtre de 512 tokens, décalage de 256, seules les nouvelles cibles comptées. Détail : `resultats/perplexite.md`.
- **Résultat** : perplexité 7,25 sur le code (6 284 tokens), 8,69 sur les docstrings (5 780) et 11,98 sur le français (5 852). Calcul à la main sur les 3 premiers tokens prédits des docstrings : exp((11,20 + 8,19 + 5,43) / 3) ≈ 3 916.
- **Ce qui ressort** : le code est la catégorie la plus prévisible, devant la documentation anglaise. Le calcul sur 3 tokens donne une perplexité environ 450 fois plus forte que sur la catégorie entière : en début de document, sans contexte, le modèle ne peut pas prévoir les accents graves de reStructuredText ni le nom `simpy`. Une perplexité sur quelques tokens ne dit donc rien de la catégorie.
- **Limite** : les trois catégories diffèrent à la fois par la langue, le format et la source. La mesure ne permet pas d'isoler l'effet de la langue, ni de prédire si un code généré passera ses tests (au lot 3, `qwen3:1.7b` ne résout que 1 à 2 tâches sur 15).
- **Décision** : la perplexité sert à décrire le corpus, pas à juger une réponse. Pour savoir si un symbole existe, nous avons retenu l'introspection (voir l'entrée « Vrai ou inventé » du 13/12).
