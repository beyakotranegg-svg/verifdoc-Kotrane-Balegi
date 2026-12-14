# verifdoc-Kotrane-Balegi
Assistant local de documentation SimPy qui prouve ce qu'il affirme : RAG (BM25, dense, hybride RRF), agent avec outils et bac à sable sécurisé, LoRA et quantification, avec des mesures pour chaque étape. Projet LLM, ENSTA Bretagne

## Installation

### 1. Prérequis

- Python 3.14.7 (version utilisée pour le projet)
- Git pour cloner le dépôt
- 16 Go de RAM recommandés
- GPU NVIDIA facultatif pour les expériences qui proposent l'option `--cpu`
- Ollama pour relancer les expériences de génération avec Qwen3

### 2. Créer et activer l'environnement virtuel

Depuis la racine du dépôt, dans PowerShell sous Windows, exécutez les commandes suivantes. Si le dossier `.venv` existe déjà, passez directement à la commande d'activation.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Installer les dépendances

```powershell
python -m pip install -r requirements.txt
```

### 4. Installer les modèles de génération

Pour reproduire les tableaux et figures à partir des résultats enregistrés, passez directement à l'étape 5. Pour relancer les expériences avec Qwen3, installez [Ollama](https://ollama.com/), puis téléchargez les deux versions du modèle.

```powershell
ollama pull qwen3:1.7b
ollama pull qwen3:1.7b-q8_0
```

### 5. Vérifier l'installation

```powershell
python -c "import simpy; print(simpy.__version__)"
python scripts/reproduire.py --rapide
```

La première commande doit afficher `4.1.2`. La seconde régénère les tableaux et les figures.

## Reproduire les tableaux et figures du rapport

Aucun modèle n'est relancé : tout est recalculé à partir de `resultats/`. Le script se lance avec le Python qui a matplotlib ; il appelle de lui-même le `.venv` (ou `VERIFDOC_PY`) pour ce qui importe SimPy.

```
python scripts/reproduire.py --rapide     # environ 10 s : tableaux dans resultats/tableaux/, figures dans figures/
python scripts/reproduire.py              # environ 4 min : réexécute en plus le code final des tâches (--rejouer)
```

## Lot 3 : inférence et adaptation (commandes)

**Matériel.** Les mesures du lot 3 ont été faites sur le PC AMD Ryzen 5 5600H (16 Go, Windows 11) avec son GPU NVIDIA GeForce RTX 3050 Laptop (4 Go de VRAM) : Ollama sur GPU, `device=cuda` pour torch. L'option `--cpu` de `decodage.py`, `quantification.py` et `lora.py` force le CPU seul (`num_gpu: 0` pour Ollama, `device=cpu` pour torch). Les scripts qui exécutent du SimPy se lancent avec `.venv/Scripts/python` : `evaluer.py` exécute les tests avec `python -I`, qui ne voit que les paquets de cet environnement. Le LoRA et les figures utilisent un Python qui dispose de torch, transformers, matplotlib et psutil.

```
ollama pull qwen3:1.7b
ollama pull qwen3:1.7b-q8_0
.venv/Scripts/python scripts/decodage.py --temperatures 0 0.4 0.8 1.2              # environ 25 min sur GPU, 1 h avec --cpu
.venv/Scripts/python scripts/decodage.py --modele qwen3:1.7b-q8_0 --prefixe q8_0 --temperatures 0
.venv/Scripts/python scripts/erreurs_decodage.py
python scripts/quantification.py                     # seul sur la machine (débit, latence, mémoire) ; GPU par défaut, --cpu sinon
python scripts/lora.py                               # environ 20 min sur GPU, 1 h 30 avec --cpu ; adaptateur dans sorties_lora/ (non versionné)
.venv/Scripts/python evaluer.py taches data/taches.jsonl resultats/decodage.jsonl --rejouer
.venv/Scripts/python evaluer.py format resultats/format.jsonl --bib simpy
python scripts/figures_lot3.py                       # tableaux et figures du lot 3 à partir de resultats/
```

## Lot 5 : agent et bac à sable (commandes)

**Deux interpréteurs.** L'orchestrateur `scripts/agent.py` tourne avec le Python qui a torch, pour la recherche dense E5 du lot 4. Tout ce qui touche SimPy passe par le Python du `.venv` (ou celui de la variable `VERIFDOC_PY`), dans un sous-processus : les outils `signature` et `lister_membres` (`scripts/introspection.py`), l'outil `executer_python` (`scripts/bac_a_sable.py`) et les tests.

```
ollama pull qwen3:1.7b
python -m scripts.agent                                   # llm_seul, rag_un_coup, agent sur GPU (--cpu pour num_gpu: 0) ; reprise automatique
.venv/Scripts/python evaluer.py taches data/taches.jsonl resultats/taches.jsonl --rejouer
.venv/Scripts/python scripts/resume_agent.py --rejouer    # tableaux de resultats/lot5.md
python scripts/bac_a_sable.py                             # essais rapides du bac à sable
```

Les trajectoires complètes de l'agent (messages, appels d'outils, durées par étape) sont dans `resultats/trajectoires_agent.jsonl`.

## Lot 7 : analyse d'erreurs (commandes)

```
.venv/Scripts/python scripts/analyse_erreurs.py     # environ 1 min, sans modèle : corrections C1 à C10 rejouées sur resultats/
```

Échecs analysés : `data/echecs_lot7.jsonl` ; chiffres : `resultats/corrections_lot7.json` ; analyse et recommandation : `resultats/lot7.md`.
