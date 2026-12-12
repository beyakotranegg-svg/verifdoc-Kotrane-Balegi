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
