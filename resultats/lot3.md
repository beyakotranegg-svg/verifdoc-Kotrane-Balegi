# Lot 3 — Inférence et adaptation (SimPy 4.1.2)

Tous les chiffres se retrouvent avec les commandes indiquées. Les tableaux et figures sont regénérés sans
relancer de modèle par `python scripts/figures_lot3.py` (figures dans `figures/`).

Machine des mesures : CPU seul (`num_gpu: 0` pour Ollama, `device=cpu` pour torch), processeur
AMD Ryzen 5 5600H, 6 cœurs / 12 threads, 16 Go de RAM (« AMD64 Family 25 Model 80 », valeur de `platform.processor()`, enregistrée dans `resultats/quantification.jsonl`
et `resultats/lora_info.json`), Windows 11, Ollama 0.40.22. GPU non utilisé (VRAM 0).

## 1. Décodage : LLM seul, pass@1 et pass@5 selon la température

- Modèle : `qwen3:1.7b` (Q4_K_M), `think: false`, sans RAG, invite système fixe (`scripts/decodage.py`) ;
  les tests ne sont jamais envoyés au modèle.
- 15 tâches × 5 essais (graines 1000 à 1004) × 4 températures = 300 générations, `resultats/decodage.jsonl`.
- Commande de vérification (tests rejoués, à lancer avec le Python où SimPy est installé) :
  `.venv/Scripts/python evaluer.py taches data/taches.jsonl resultats/decodage.jsonl --rejouer`
  → **0 désaccord** entre `reussi` déclaré et tests rejoués.

| température | pass@1 | pass@5 | pass^5 | tâches résolues au moins une fois | codes distincts par tâche (sur 5) |
|---|---|---|---|---|---|
| 0,0 | 0,067 | 0,067 | 0,067 | 1 (T06) | 1,87 |
| 0,4 | 0,067 | 0,067 | 0,067 | 1 (T06) | 3,93 |
| 0,8 | 0,067 | 0,067 | 0,067 | 1 (T06) | 4,53 |
| 1,2 | 0,080 | 0,133 | 0,067 | 2 (T06, T01 1/5) | 4,87 |

![pass@k selon la température](../figures/lot3_temperature.png)

**Pourquoi les deux courbes ne se comportent pas pareil.** pass@1 mesure la qualité *moyenne* d'un tirage :
augmenter la température déplace de la masse de probabilité vers des tokens moins probables, ce qui ne peut
pas améliorer en moyenne un modèle déjà calibré (ici pass@1 reste plat, puis ne gagne que 0,013 à T = 1,2
grâce à un seul essai réussi sur T01). pass@5 mesure la *couverture* : il suffit qu'un des 5 tirages
réussisse, donc il profite de la diversité (`codes distincts` passe de 1,87 à 4,87 par tâche). Les deux
courbes ne s'écartent que lorsque la diversité fait apparaître une solution que le tirage le plus probable
n'atteint pas : c'est le cas uniquement à T = 1,2 (T01 résolu 1 fois sur 5, d'où pass@1 = 0,2 mais
pass@5 = 1 sur cette tâche). À T = 0, pass@1 = pass@5 = pass^5 par construction quand les 5 sorties
sont identiques.

**Ce qui limite ici, c'est le modèle, pas le décodage.** 13 tâches sur 15 ne sont résolues à aucune
température : la diversité ne sert à rien si aucune des sorties plausibles n'est juste. Les échecs sont
dominés par des erreurs d'API, c'est-à-dire des hallucinations de symboles (`scripts/erreurs_decodage.py`,
`resultats/decodage_erreurs.jsonl`) :

| exception | T=0,0 | T=0,4 | T=0,8 | T=1,2 | Q8_0 T=0 | total | exemple |
|---|---|---|---|---|---|---|---|
| AssertionError | 18 | 16 | 28 | 17 | 30 | 109 | logique de simulation fausse (le code tourne) |
| TypeError | 16 | 25 | 19 | 19 | 6 | 85 | `Process.__init__() takes 3 positional arguments but 4 were given` |
| NameError | 13 | 7 | 7 | 6 | 13 | 46 | variable ou fonction jamais définie |
| AttributeError | 13 | 8 | 5 | 9 | 8 | 43 | `module 'simpy' has no attribute 'util'` |
| ImportError | 5 | 7 | 7 | 9 | 5 | 33 | `cannot import name 'any_of' from 'simpy'` |
| ValueError | 5 | 5 | 2 | 2 | 0 | 14 | `None is not a generator` (processus sans `yield`) |
| SyntaxError | 0 | 0 | 2 | 4 | 4 | 10 | apparaît surtout quand T monte |

Quand T monte, les `SyntaxError` apparaissent (0 → 4) : la température dégrade d'abord la forme.

**Observation inattendue : T = 0 n'est pas déterministe.** Avec 5 graines différentes à T = 0, on obtient
en moyenne 1,87 codes distincts par tâche (1,53 en Q8_0, qui réussit d'ailleurs T03 4 fois sur 5). L'hypothèse
de 5 sorties identiques était donc fausse pour Ollama sur CPU. La cause n'a pas été isolée ; une piste est que
les calculs en flottants ne se font pas toujours dans le même ordre selon le parallélisme. Conséquence :
à T = 0, pass@5 peut dépasser pass@1, même si cela n'arrive pas ici en Q4_K_M.

## 2. Quantification Q4_K_M contre Q8_0

- Même modèle (`qwen3:1.7b` et `qwen3:1.7b-q8_0`, 2 031 739 904 paramètres d'après `ollama show`).
- Débit, latence et mémoire : `python scripts/quantification.py`, lancé seul sur la machine ; 5 énoncés × 3
  répétitions, 200 tokens de sortie, T = 0 ; médiane sans la première requête (chargement).
  Fichier `resultats/quantification.jsonl`.
- pass@1 : configurations `llm_seul_T0.0` et `q8_0_T0.0` de `resultats/decodage.jsonl` (15 × 5, T = 0).

| quantif. | fichier (Go) | bits/poids effectifs | calcul à la main (Go) | mémoire `ollama ps` (Go) | RSS llama-server (Go) | débit sortie (tok/s) | débit invite (tok/s) | latence méd. 200 tok (s) | pass@1 T=0 |
|---|---|---|---|---|---|---|---|---|---|
| Q4_K_M | 1,359 | 5,35 | 1,232 | 1,887 | 2,055 | 24,5 | 115 | 10,6 | 0,067 |
| Q8_0 | 2,220 | 8,74 | 2,159 | 2,747 | 2,912 | 17,6 | 59 | 14,2 | 0,120 |

**Calcul à la main de la mémoire des poids** (N = 2,032 × 10⁹ paramètres) :

- Q8_0 : blocs de 32 poids sur 8 bits + 1 échelle fp16 → (32 × 8 + 16) / 32 = **8,5 bits/poids**.
  2,032 × 10⁹ × 8,5 / 8 = **2,16 Go**, contre 2,22 Go pour le fichier (écart 3 %).
  Avec la valeur nominale de 4,85 bits souvent citée pour Q4_K_M, on obtiendrait 1,23 Go, alors que le
  fichier fait 1,36 Go (5,35 bits effectifs). L'écart vient de ce que Q4_K_M n'est pas un seul format.
- Calcul tenseur par tenseur (types lus avec l'API `/api/show` et `verbose: true`, comme
  `ollama show --verbose`) :

  | modèle | répartition des paramètres | bits | calcul | fichier |
  |---|---|---|---|---|
  | Q4_K_M | 1 485,6 M en Q4_K (4,5 bits) + 487,3 M en Q6_K (6,5625 bits, dont `output.weight` 151 936 × 2 048) + 58,7 M en F16 + 0,1 M en F32 | 6 685 + 3 198 + 940 + 4 = 10 827 M bits | **1,353 Go** | 1,359 Go |
  | Q8_0 | 1 972,9 M en Q8_0 (8,5 bits) + 58,7 M en F16 + 0,1 M en F32 | 16 770 + 940 + 4 = 17 713 M bits | **2,214 Go** | 2,220 Go |

  L'écart restant (moins de 0,5 %) correspond aux métadonnées GGUF (vocabulaire, gabarit).
- En mémoire, il faut ajouter le cache KV et les tampons de calcul (contexte de 4 096 tokens) :
  `ollama ps` donne environ 0,53 Go de plus que le fichier dans les deux cas, indépendamment de la
  quantification des poids. C'est cohérent avec le cache KV, gardé en fp16 :
  28 couches × 2 (K et V) × 8 têtes KV × 128 × 4 096 positions × 2 octets = **0,47 Go**.
  La RSS du processus `llama-server.exe` est encore 0,17 Go au-dessus de `ollama ps`
  (exécutable, bibliothèques, tampons).

**Lecture.** Le rapport de taille Q8/Q4 (1,63 pour le fichier) se retrouve presque à l'identique dans le
débit de sortie (24,5 / 17,6 = 1,40) : sur CPU, chaque token généré relit tous les poids, donc le décodage
est limité par la bande passante mémoire. Le débit de l'invite est divisé par 2 : il est limité par le
calcul, et le déquantage Q8_0 n'y est pas plus rapide. Q8_0 gagne 0,053 de pass@1 (T03 réussi 4 fois sur 5
au lieu de 0), soit moins d'une tâche sur 15 : avec 15 tâches, l'écart n'est pas significatif.

## 3. LoRA : réponse toujours au format JSON {reponse, symboles, code}

- `python scripts/lora.py` : LoRA écrit à la main (boucle PyTorch, sans peft) sur
  `HuggingFaceTB/SmolLM2-360M-Instruct` (révision `a10cc151`), CPU.
- Adaptateurs sur `q_proj`, `k_proj`, `v_proj`, `o_proj` des 32 couches (128 matrices), r = 8, α = 16,
  dropout 0,05, AdamW lr 2 × 10⁻⁴, 10 % d'échauffement puis décroissance linéaire, lots de 4, 3 époques
  (177 pas, 3 938 s). Perte sur les seuls tokens de la réponse de l'assistant.
- Données : 235 exemples d'entraînement et 26 de validation (10 % de `data/lora/train.jsonl`, graine 42) ;
  les 30 exemples de `data/lora/test.jsonl` ne servent qu'à la mesure avant/après (génération gloutonne,
  384 tokens au plus).
- Adaptateur : `sorties_lora/adaptateur_r8.pt` (non versionné). Infos : `resultats/lora_info.json`.

**Nombre de paramètres entraînables, à la main.** d_model = 960 ; 15 têtes de requête et 5 têtes KV de
dimension 64, donc d_kv = 5 × 64 = 320. Une matrice adaptée ajoute r (d_in + d_out) paramètres :

| matrice | d_in → d_out | r (d_in + d_out) |
|---|---|---|
| q_proj | 960 → 960 | 8 × 1 920 = 15 360 |
| k_proj | 960 → 320 | 8 × 1 280 = 10 240 |
| v_proj | 960 → 320 | 8 × 1 280 = 10 240 |
| o_proj | 960 → 960 | 8 × 1 920 = 15 360 |
| **par couche** | | **51 200** |
| **× 32 couches** | | **1 638 400** |

Le code affiche **1 638 400** : c'est identique. Cela représente 0,45 % des 361 821 120 paramètres du modèle.

**Courbes de perte** (`resultats/lora_pertes.jsonl`) : la perte de validation passe de 1,801 avant
adaptation à 0,512 après 3 époques. Elle descend surtout pendant la première époque (0,80 à 1 époque), puis
se stabilise (0,556 → 0,512 pendant la dernière époque). La perte d'entraînement lissée finit vers 0,4, un peu
sous la validation : il y a un début de sur-apprentissage, mais pas de remontée de la validation.

![pertes LoRA](../figures/lot3_lora_pertes.png)

**Avant et après, sur les 30 exemples de test** (`.venv/Scripts/python evaluer.py format resultats/format.jsonl --bib simpy`) :

| config | n | JSON valide | symboles existants | nb symboles |
|---|---|---|---|---|
| smollm2-360m_base | 30 | 0,000 | n.d. | 0 |
| smollm2-360m_lora | 30 | 0,833 | 0,792 | 24 |

- **Avant** : 0 JSON valide sur 30. Le modèle de base répond en prose française, souvent en boucle jusqu'à la
  limite (314 tokens en moyenne), et invente sans hésiter (« `Timer` est un module de Python qui… »).
- **Après** : 25 sorties sur 30 sont des JSON valides. Les 5 invalides sont 4 exemples `code` sur 6, où la
  génération boucle et sort de l'objet (`from collections import defaultdict` répété jusqu'à 384 tokens), et
  1 exemple `defaut`, où deux chaînes sont collées sans `+`.
- **Les 5 symboles inexistants viennent tous des 6 questions `inexistant`.** Le modèle recopie le nom inventé
  dans `symboles` (`simpy.Resource.acquire`, `simpy.Timer`…). Sur les 6 : 1 seule réponse est conforme
  (`Resource.utilization` : refus et liste vide) ; 3 écrivent « n'existe pas dans SimPy 4.1.2 » dans
  `reponse` mais listent quand même le nom inventé (la forme du refus est apprise, pas la règle « liste
  vide ») ; 2 inventent une explication (« `simpy.util.repeat_every` a pour argument… »).
- **« Symboles existants » surestime la justesse** : les 5 réponses `signature` citent un vrai symbole, mais
  la signature donnée est inventée (`step(context: Context[...], events: List[Event]) -> Unit`). Le LoRA apprend
  le *format* ; il ne donne pas la *connaissance*. Celle-ci doit venir du RAG (lot 4) ou de l'introspection
  (lot 5).
