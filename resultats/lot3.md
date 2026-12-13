# Lot 3 — Inférence et adaptation (SimPy 4.1.2)

Tous les chiffres se retrouvent avec les commandes indiquées. Les tableaux et figures sont regénérés sans
relancer de modèle par `python scripts/figures_lot3.py` (figures dans `figures/`).

Machine des mesures : PC portable AMD Ryzen 5 5600H, 6 cœurs / 12 threads, 16 Go de RAM
(« AMD64 Family 25 Model 80 », valeur de `platform.processor()`, enregistrée dans `resultats/quantification.jsonl`),
avec un GPU **NVIDIA GeForce RTX 3050 Laptop (4 Go de VRAM)**, Windows 11, Ollama 0.40.22.
Le décodage, la quantification et le LoRA ont été mesurés **sur ce GPU** (champ `materiel: "GPU"` dans
`resultats/decodage.jsonl` et `resultats/quantification.jsonl`, `device: "cuda"` dans `resultats/lora_info.json`).
Chaque script a une option `--cpu` (`num_gpu: 0` pour Ollama, `device=cpu` pour torch).

## 1. Décodage : LLM seul, pass@1 et pass@5 selon la température

- Modèle : `qwen3:1.7b` (Q4_K_M), `think: false`, sans RAG, invite système fixe (`scripts/decodage.py`) ;
  les tests ne sont jamais envoyés au modèle.
- 15 tâches × 5 essais (graines 1000 à 1004) × 4 températures = 300 générations, `resultats/decodage.jsonl`.
- Commande de vérification (tests rejoués, à lancer avec le Python où SimPy est installé) :
  `.venv/Scripts/python evaluer.py taches data/taches.jsonl resultats/decodage.jsonl --rejouer`
  → **0 désaccord** entre `reussi` déclaré et tests rejoués.

| température | pass@1 | pass@5 | pass^5 | tâches résolues au moins une fois | codes distincts par tâche (sur 5) |
|---|---|---|---|---|---|
| 0,0 | 0,000 | 0,000 | 0,000 | 0 | 1,73 |
| 0,4 | 0,040 | 0,133 | 0,000 | 2 (T04 1/5, T06 2/5) | 4,53 |
| 0,8 | 0,040 | 0,067 | 0,000 | 1 (T06 3/5) | 4,80 |
| 1,2 | 0,040 | 0,067 | 0,000 | 1 (T06 3/5) | 5,00 |

![pass@k selon la température](../figures/lot3_temperature.png)

**Pourquoi les deux courbes ne se comportent pas pareil.** pass@1 mesure la qualité *moyenne* d'un tirage :
ici il reste plat (0,040) dès que T > 0, parce que les 3 réussites sur 75 essais se déplacent d'une tâche à
l'autre sans augmenter. pass@5 mesure la *couverture* : il suffit qu'un des 5 tirages réussisse, donc il
profite de la diversité. À T = 0,4, la diversité (4,53 codes distincts par tâche contre 1,73 à T = 0) fait
apparaître une solution juste sur T04 (1 fois sur 5) et T06 (2 fois sur 5), d'où pass@5 = 0,133 alors que
pass@1 = 0,040. Au-delà, la diversité continue d'augmenter (5,00 codes distincts à T = 1,2), mais T04 n'est plus
résolu : pass@5 redescend à 0,067. À T = 0, aucune tâche n'est résolue, pas même T06, qui l'est 3 fois sur 5 à
T = 0,8 : la sortie la plus probable n'est pas la bonne, et seul l'échantillonnage permet de l'atteindre.
pass^5 reste à 0 partout : aucune tâche n'est réussie à chaque essai.

**Ce qui limite ici, c'est le modèle, pas le décodage.** 13 tâches sur 15 ne sont résolues à aucune
température : la diversité ne sert à rien si aucune des sorties plausibles n'est juste. Les 355 échecs se
répartissent entre logique fausse (`AssertionError`) et erreurs d'API, c'est-à-dire des hallucinations de
symboles (`scripts/erreurs_decodage.py`, `resultats/decodage_erreurs.jsonl`) :

| exception | T=0,0 | T=0,4 | T=0,8 | T=1,2 | Q8_0 T=0 | total |
|---|---|---|---|---|---|---|
| AssertionError | 29 | 20 | 18 | 20 | 43 | 130 |
| TypeError | 20 | 27 | 20 | 15 | 9 | 91 |
| ImportError | 6 | 10 | 12 | 10 | 5 | 43 |
| NameError | 6 | 5 | 6 | 10 | 1 | 28 |
| AttributeError | 4 | 1 | 10 | 11 | 1 | 27 |
| SyntaxError | 5 | 3 | 2 | 0 | 5 | 15 |
| RuntimeError | 5 | 2 | 1 | 1 | 0 | 9 |
| ModuleNotFoundError | 0 | 0 | 1 | 3 | 0 | 4 |
| UnboundLocalError | 0 | 2 | 1 | 0 | 0 | 3 |
| RecursionError | 0 | 1 | 1 | 0 | 0 | 2 |
| IndentationError | 0 | 1 | 0 | 1 | 0 | 2 |
| Timeout | 0 | 0 | 0 | 1 | 0 | 1 |

Quand T monte, ce ne sont pas les erreurs de syntaxe qui augmentent (5 → 0), mais les symboles introuvables :
`AttributeError` passe de 4 à 11 et `ModuleNotFoundError` apparaît (0 → 3). La température fait sortir le
modèle des noms d'API les plus probables, qui sont plus souvent les vrais.

**T = 0 n'est pas déterministe.** Avec 5 graines différentes à T = 0, on obtient en moyenne 1,73 codes
distincts par tâche en Q4_K_M (1,67 en Q8_0). L'hypothèse de 5 sorties identiques est donc fausse pour Ollama.
Conséquence : à T = 0, pass@5 peut dépasser pass@1 (c'est le cas en Q8_0 : T03 réussi
1 fois sur 5).

## 2. Quantification Q4_K_M contre Q8_0

- Même modèle (`qwen3:1.7b` et `qwen3:1.7b-q8_0`, 2 031 739 904 paramètres d'après `ollama show`).
- Débit, latence et mémoire : `python scripts/quantification.py`, lancé seul sur la machine, sur GPU ;
  5 énoncés × 3 répétitions, 200 tokens de sortie, T = 0 ; médiane sans la première requête (chargement).
  Fichier `resultats/quantification.jsonl`.
- pass@1 : configurations `llm_seul_T0.0` et `q8_0_T0.0` de `resultats/decodage.jsonl` (15 × 5, T = 0).

| quantif. | fichier (Go) | bits/poids effectifs | calcul à la main (Go) | mémoire `ollama ps` (Go) | dont VRAM (Go) | RSS ajoutée (Go) | débit sortie (tok/s) | débit invite (tok/s) | latence méd. 200 tok (s) | pass@1 T=0 |
|---|---|---|---|---|---|---|---|---|---|---|
| Q4_K_M | 1,359 | 5,35 | 1,353 | 1,707 | 1,707 | 0,965 | 99,2 | 910 | 4,14 | 0,000 |
| Q8_0 | 2,220 | 8,74 | 2,214 | 2,768 | 2,344 | 1,187 | 63,2 | 749 | 5,29 | 0,147 |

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
  `ollama ps` donne 0,35 Go (Q4_K_M) et 0,55 Go (Q8_0) de plus que le fichier. L'ordre de grandeur est celui
  du cache KV, gardé en fp16 : 28 couches × 2 (K et V) × 8 têtes KV × 128 × 4 096 positions × 2 octets = **0,47 Go**.
- **Q8_0 ne tient pas entièrement dans les 4 Go de VRAM** à côté du reste : `ollama ps` place 2,34 Go sur
  2,77 Go en VRAM, et le reste (0,42 Go) en RAM, calculé par le CPU. Q4_K_M est entièrement en VRAM.
- La RSS ajoutée (processus `llama-server.exe`) ne mesure plus les poids sur GPU : elle compte les tampons côté
  CPU et la copie de chargement.

**Lecture.** Le rapport de taille Q8/Q4 (1,63 pour le fichier) se retrouve presque à l'identique dans le
débit de sortie (99,2 / 63,2 = 1,57) : chaque token généré relit tous les poids, donc le décodage est limité
par la bande passante mémoire, ici celle de la VRAM, plus la part de Q8_0 restée en RAM. Le débit de l'invite
ne baisse que de 18 % : il est limité par le calcul, que le GPU parallélise. Côté justesse, Q8_0 résout
T01 (5/5) et T06 (5/5) à T = 0, plus T03 une fois sur 5, là où Q4_K_M ne résout rien à T = 0 : pass@1 = 0,147
contre 0,000. Avec 15 tâches et 2 tâches d'écart, cela reste une indication, pas une preuve.

## 3. LoRA : réponse toujours au format JSON {reponse, symboles, code}

- `python scripts/lora.py` : LoRA écrit à la main (boucle PyTorch, sans peft) sur
  `HuggingFaceTB/SmolLM2-360M-Instruct` (révision `a10cc151`), sur le GPU RTX 3050 (`device: cuda`,
  torch 2.15.0+cu132). `--cpu` force le CPU.
- Adaptateurs sur `q_proj`, `k_proj`, `v_proj`, `o_proj` des 32 couches (128 matrices), r = 8, α = 16,
  dropout 0,05, AdamW lr 2 × 10⁻⁴, 10 % d'échauffement puis décroissance linéaire, lots de 4, 3 époques
  (177 pas, 1 159 s). Perte sur les seuls tokens de la réponse de l'assistant.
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
se stabilise. La perte d'entraînement lissée finit vers 0,4, un peu sous la validation : il y a un début de
sur-apprentissage, mais pas de remontée de la validation.

![pertes LoRA](../figures/lot3_lora_pertes.png)

**Avant et après, sur les 30 exemples de test** (`.venv/Scripts/python evaluer.py format resultats/format.jsonl --bib simpy`) :

| config | n | JSON valide | symboles existants | nb symboles |
|---|---|---|---|---|
| smollm2-360m_base | 30 | 0,000 | n.d. | 0 |
| smollm2-360m_lora | 30 | 0,800 | 0,864 | 22 |

- **Avant** : 0 JSON valide sur 30. Le modèle de base répond en prose (environ 940 caractères en moyenne).
- **Après** : 24 sorties sur 30 sont des JSON valides. Les 6 invalides : 4 exemples `code` sur 6
  (`any_of` et `peek`), où la génération boucle et sort de l'objet (`from collections import defaultdict`
  répété jusqu'à 384 tokens) ; 1 exemple `defaut` coupé avant la fin de l'objet ; 1 exemple `inexistant`
  (`set_priority`) dont l'objet n'a pas de champ `symboles`.
- **Les 3 symboles inexistants viennent tous des 6 questions `inexistant`.** Le modèle recopie le nom inventé
  dans `symboles` (`simpy.Resource.acquire`, `simpy.Environment.sleep`, `simpy.Timer`). Sur les 6 : 1 seule
  réponse est conforme (`Resource.utilization` : refus et liste vide) ; 3 écrivent « n'existe pas dans SimPy
  4.1.2 » dans `reponse` mais listent quand même le nom inventé ou sortent du format (la forme du refus est
  apprise, pas la règle « liste vide ») ; 2 inventent une explication (`Resource.acquire`,
  `util.repeat_every`).
- **« Symboles existants » surestime la justesse** : les 5 réponses `signature` citent un vrai symbole, mais
  la signature donnée est inventée (`step(context: Context[...], actions: List[Action]) -> Unit`). Le LoRA
  apprend le *format* ; il ne donne pas la *connaissance*. Celle-ci doit venir du RAG (lot 4) ou de
  l'introspection (lot 5).
