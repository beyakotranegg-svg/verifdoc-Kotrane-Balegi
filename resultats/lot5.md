# Lot 5 — Agent et bac à sable (SimPy 4.1.2)

Tous les chiffres se retrouvent avec les commandes ci-dessous ; le tableau principal est celui d'`evaluer.py`
(tests rejoués), les autres viennent de `scripts/resume_agent.py` (sans relancer de modèle).

```
python -m scripts.agent                                                    # génération (GPU)
.venv/Scripts/python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --rejouer
.venv/Scripts/python scripts/resume_agent.py
.venv/Scripts/python scripts/erreurs_agent.py                              # classement des échecs (§5.3)
```

**Machine.** RTX 3050 Laptop (4 Go de VRAM) pour Ollama (`qwen3:1.7b` en Q4_K_M, digest `8f68893c685c`,
100 % GPU d'après `ollama ps`), Ollama 0.40.22 ; l'encodeur E5 de la recherche reste sur CPU. Les trois
configurations ont tourné à la suite, sur la même machine, le 13/12.

## 1. Outils (schéma JSON, paramètre `tools` d'Ollama)

| Outil | Ce qu'il fait | D'où vient la vérité |
|---|---|---|
| `rechercher_doc(requete, k)` | recherche dense E5 sur le découpage par symbole (meilleur rappel@5 du lot 4 : 0,735) | index du lot 4 |
| `signature(symbole)` | existe ou non, genre, `inspect.signature`, début de docstring | SimPy installé (`scripts/introspection.py`) |
| `lister_membres(nom)` | membres publics d'un module ou d'une classe | SimPy installé (`dir`, `inspect.getattr_static`) |
| `executer_python(code)` | exécution dans le bac à sable (`scripts/bac_a_sable.py`) | sous-processus isolé |

Boucle : au plus 8 appels au modèle ; à la 8e, les outils sont retirés et le code final est exigé. Les tests ne
sont jamais montrés au modèle. Trajectoires complètes : `resultats/trajectoires_agent.jsonl`.

## 2. Protocole

- 15 tâches × 5 essais × 3 configurations, température 0,4, graines 1000 à 1004, `think: false`, `num_ctx` 8192
  pour les trois (un contexte différent forçait Ollama à recharger le modèle entre deux configurations).
- `llm_seul` : invite système du lot 3, une génération. `rag_un_coup` : même invite + 5 passages de la
  recherche dense pour l'énoncé, une génération. `agent` : boucle d'outils ci-dessus.
- Le code est extrait du dernier bloc ```python, puis testé ; `evaluer.py --rejouer` recalcule chaque test
  indépendamment : **0 désaccord** sur 225 essais.

## 3. Résultats

| config | essais | pass@1 | pass@5 | pass^5 | tâches résolues ≥ 1 fois | étapes moy. | latence méd. (s) | latence p95 (s) |
|---|---|---|---|---|---|---|---|---|
| llm_seul | 75 | 0,027 | 0,067 | 0,000 | 1 (T06) | 1,00 | 3,4 | 9,2 |
| rag_un_coup | 75 | 0,053 | 0,133 | 0,000 | 2 (T01, T08) | 1,00 | 3,7 | 7,2 |
| agent | 75 | 0,053 | 0,067 | 0,000 | 1 (T06) | 3,68 | 12,7 | 22,4 |

Succès par tâche (sur 5) : T01 — RAG 3 ; T06 — LLM seul 2, agent 4 ; T08 — RAG 1. Aucune autre tâche n'est
résolue, et aucune des 5 tâches difficiles (T11 à T15) ne l'est, dans aucune configuration.

### Usage des outils par l'agent (75 essais)

| outil | appels | par essai |
|---|---|---|
| rechercher_doc | 71 | 0,95 |
| signature | 54 | 0,72 |
| lister_membres | 45 | 0,60 |
| executer_python | 35 | 0,47 |

- Aucun essai sans appel d'outil, aucun arrêt par la limite de 8 étapes.
- `signature` a renvoyé « n'existe pas » 7 fois sur 54 : l'outil a bien détecté des noms inventés.
- `executer_python` : 30 exécutions sans erreur, 5 avec erreur. Mais **29 des 30 « sans erreur » n'affichent
  rien** : le modèle définit la fonction sans l'appeler, donc l'essai ne vérifie rien. Aucun des essais qui a
  exécuté du code n'a réussi les tests.

## 4. Constats (mis au point pendant les essais, voir le journal du 13/12)

- **Sans consigne explicite, l'agent n'appelle aucun outil.** Avec l'énoncé seul, qwen3:1.7b a répondu
  directement dans 3 essais sur 3 (T01, T05, T11), en inventant par exemple `simpy.sleep`. Une phrase ajoutée à
  l'énoncé (« Commence par appeler un outil… ») a suffi pour que les 75 essais utilisent les outils.
- **Format des arguments.** Le modèle envoyait le code à `executer_python` avec des `\n` littéraux (5 appels sur
  5 dans un essai sur T01), d'où une erreur de syntaxe à chaque fois. L'outil convertit maintenant ces `\n` et le
  signale dans sa réponse.

## 5. Interprétation

### 5.1 Les écarts entre configurations

**Les trois configurations ne se distinguent pas.** Sur 75 essais, `llm_seul` réussit 2 fois, `rag_un_coup`
4 fois et `agent` 4 fois. Les succès se concentrent sur trois tâches faciles (T01, T06, T08), et 12 tâches sur
15 ne sont résolues par aucune configuration. Un écart de 2 réussites sur 75 relève du bruit d'échantillonnage.
On ne peut donc pas classer les configurations, seulement constater qu'aucune ne fonctionne sur ces tâches
avec un modèle de 1,7 B.

**Ce qui varie, ce sont les tâches résolues, pas leur nombre.**
- Le RAG est la seule configuration qui résout T01 (3/5) et T08 (1/5). Sur T01, les 5 codes du RAG
  attendent le délai avec `yield`, comme dans les exemples des passages, alors qu'aucun des 5 codes de
  `llm_seul` ne le fait : sans `yield`, le processus n'attend pas et la simulation ne renvoie pas le bon temps.
- L'agent échoue sur T01 dans les 5 essais. Sa première recherche porte sur `simuler_attente`, le nom de la
  fonction à écrire, qui n'existe pas dans la documentation. Ensuite, il passe une `lambda` à `env.process`, ce
  qui donne 5 `ValueError: ... is not a generator`. Sur ses 71 recherches, 15 portent ainsi sur le nom de la
  fonction demandée plutôt que sur un concept SimPy.
- L'agent fait mieux sur T06 (4/5 contre 2/5 pour `llm_seul`, 0/5 pour le RAG), mais pas grâce à SimPy : dans
  les 5 essais, il appelle `rechercher_doc` puis `signature` sur `stock_restant`, le nom de la fonction à
  écrire, et n'obtient rien d'utile. Le gain vient donc de la génération elle-même (contexte plus long, autre
  tirage), pas des outils. Avec 5 essais, il faut le lire comme du bruit.

**Coût.** L'agent fait 3,7 appels au modèle par essai et multiplie la latence médiane par 3,7 (12,7 s contre
3,4 s), sans gagner un seul succès sur le RAG. Le RAG coûte 0,3 s de plus que `llm_seul` en médiane.

### 5.2 Lien avec l'hypothèse du journal (13/12)

| Prévision | Mesure | Verdict |
|---|---|---|
| `llm_seul` : pass@1 ≈ 0,07, pass@5 ≈ 0,13 | 0,027 / 0,067 | réfuté (plus bas que prévu) |
| `rag_un_coup` : pass@1 ≈ 0,15, pass@5 ≈ 0,27 | 0,053 / 0,133 | réfuté (plus bas que prévu) |
| `agent` : pass@1 ≈ 0,25, pass@5 ≈ 0,40 | 0,053 / 0,067 | réfuté |
| Agent > RAG d'au moins une tâche | 1 tâche contre 2 | réfuté |
| Médiane de 4 étapes | 4 (de 2 à 7) | confirmé |
| ≥ 20 % des essais à la limite de 8 étapes | 0 % | réfuté |
| Latence de l'agent ≥ 12 s | 12,7 s | confirmé |
| T11 à T15 non résolues | 0 succès sur 25 essais difficiles, dans chaque configuration | confirmé |
| Échecs « API inventée » minoritaires avec l'agent | 66 % des échecs de l'agent, contre 45 % pour `llm_seul` | réfuté |

Le premier critère de réfutation écrit avant la mesure est atteint : le pass@1 de l'agent est égal à celui du
RAG. **L'hypothèse est réfutée sur son point central.** Les deux autres critères ne le sont pas : la médiane
est de 4 étapes, et l'agent ne gagne rien sur les tâches difficiles.

Le mécanisme supposé (point 3 : « le modèle voit le `TypeError` et corrige ») n'a presque pas joué, pour
trois raisons visibles dans les trajectoires :
1. **L'exécution ne teste rien.** 29 des 30 exécutions « sans erreur » définissent la fonction sans l'appeler.
   Le bac à sable ne peut donc renvoyer d'erreur que si le code plante dès sa définition.
2. **Le code livré n'est pas le code exécuté.** Sur les 33 essais qui ont appelé `executer_python`, le code
   final est identique au dernier code exécuté dans 3 cas seulement. Le modèle réécrit sa réponse après
   l'exécution, et cette nouvelle version n'est jamais vérifiée.
3. **La réponse finale se dégrade.** 16 des 71 échecs de l'agent (23 %) viennent d'un code incomplet : un
   fragment comme `env.now`, `import simpy` oublié (7 `NameError: name 'simpy'`) ou le mot « python » laissé
   en tête du bloc. Après plusieurs messages d'outils, le modèle de 1,7 B perd la consigne « une fonction
   complète ». Cette famille d'échecs ne pèse que 4 à 10 % dans les deux autres configurations.

**Ce qui nous a surpris** : l'agent a moins d'`AssertionError` (4, contre 22 pour `llm_seul`). Ce n'est pas
parce que sa logique est meilleure : son code plante avant d'arriver aux tests. Une baisse des erreurs de
logique peut donc signaler un code qui va moins loin, et non un code plus juste.

### 5.3 Classement des échecs pour le lot 7

`scripts/erreurs_agent.py` rejoue les 215 essais échoués et range chaque erreur dans une famille. Les règles
sont écrites dans le script et appliquées dans l'ordre. Le détail par essai se trouve dans
`resultats/taches_erreurs.jsonl`.

| config | échecs | réponse incomplète | API SimPy | autre erreur Python | logique |
|---|---|---|---|---|---|
| llm_seul | 73 | 7 (10 %) | 33 (45 %) | 11 (15 %) | 22 (30 %) |
| rag_un_coup | 71 | 3 (4 %) | 41 (58 %) | 12 (17 %) | 15 (21 %) |
| agent | 71 | 16 (23 %) | 47 (66 %) | 4 (6 %) | 4 (6 %) |

- **Réponse incomplète** : pas de `def`, pas d'`import simpy`, `SyntaxError`, ou le mot « python » laissé dans
  le bloc. Ce défaut peut se détecter sans exécuter le code : on vérifie que la fonction demandée est bien
  définie et que le code compile, et sinon on redemande la réponse.
- **API SimPy** : c'est la famille la plus fréquente partout. Ce sont des constructeurs appelés sans `env`
  (`Store`, `Resource`, `Container`), des noms inventés (`simpy.util`, `any_of` importé depuis `simpy`,
  `Environment.resource`), un `env` jamais créé, ou une `lambda` passée à `env.process`. Le RAG ne fait pas
  baisser cette famille (41 contre 33), et l'agent non plus (47) : avoir accès à la documentation ne suffit
  pas, encore faut-il que le modèle la relise au bon moment.
- **Autre erreur Python** : en majorité la signature de la fonction mal recopiée de l'énoncé (T15 :
  `fin_reparation()` avec des arguments manquants, 9 essais), plus des variables non définies.
- **Logique** : le code tourne, mais le résultat est faux. C'est surtout le cas de `llm_seul` sur les tâches
  difficiles (14 sur 22). Le bac à sable ne peut pas voir ces erreurs, puisque les tests sont cachés au modèle.

**Pistes pour le lot 7** (non mesurées) :
1. Laisser le programme, et non le modèle, exécuter le code final dans le bac à sable avant de le livrer, en
   appelant la fonction sur un exemple tiré de l'énoncé. Cela répond aux causes 1 et 2 du §5.2.
2. Vérifier par introspection chaque symbole `simpy.*` du code final, et renvoyer au modèle les noms
   inexistants. C'est la décision prise au lot 3 pour le LoRA, qui n'a pas encore été branchée sur l'agent.
3. Contrôler la forme de la réponse finale (fonction définie, import présent, compilation) avant de compter
   un essai.
4. Pour les échecs de logique, aucun outil actuel ne suffit. Il faudrait que le modèle écrive ses propres
   exemples à partir de l'énoncé, ce qu'un modèle de 1,7 B fait mal (voir la cause 1).
