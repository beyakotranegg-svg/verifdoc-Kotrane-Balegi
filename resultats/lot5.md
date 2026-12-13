# Lot 5 — Agent et bac à sable (SimPy 4.1.2)

Tous les chiffres se retrouvent avec les commandes ci-dessous ; le tableau principal est celui d'`evaluer.py`
(tests rejoués), les autres viennent de `scripts/resume_agent.py` (sans relancer de modèle).

```
python -m scripts.agent                                                    # génération (GPU)
.venv/Scripts/python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --rejouer
.venv/Scripts/python scripts/resume_agent.py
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

## 5. Ce qu'il reste à écrire (par le binôme)

Interprétation des écarts entre configurations, lien avec l'hypothèse du journal, et classement de ces
échecs pour le lot 7.
