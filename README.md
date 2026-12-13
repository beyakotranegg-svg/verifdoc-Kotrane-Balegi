# verifdoc-Kotrane-Balegi
Assistant local de documentation SimPy qui prouve ce qu'il affirme : RAG (BM25, dense, hybride RRF), agent avec outils et bac à sable sécurisé, LoRA et quantification, avec des mesures pour chaque étape. Projet LLM, ENSTA Bretagne

## Lot 3 : inférence et adaptation (commandes)

**Matériel.** Les mesures du lot 3 ont été faites sur le PC AMD Ryzen 5 5600H (16 Go, Windows 11), CPU seul : `num_gpu: 0` pour Ollama, `device=cpu` pour torch. Les scripts qui exécutent du SimPy se lancent avec `.venv/Scripts/python` : `evaluer.py` exécute les tests avec `python -I`, qui ne voit que les paquets de cet environnement. Le LoRA et les figures utilisent un Python qui dispose de torch, transformers, matplotlib et psutil.

```
ollama pull qwen3:1.7b
ollama pull qwen3:1.7b-q8_0
.venv/Scripts/python scripts/decodage.py --temperatures 0 0.4 0.8 1.2              # environ 1 h sur CPU
.venv/Scripts/python scripts/decodage.py --modele qwen3:1.7b-q8_0 --prefixe q8_0 --temperatures 0
.venv/Scripts/python scripts/erreurs_decodage.py
python scripts/quantification.py                     # seul sur la machine (débit, latence, mémoire)
python scripts/lora.py                               # environ 1 h 30 sur CPU ; adaptateur dans sorties_lora/ (non versionné)
.venv/Scripts/python evaluer.py taches data/taches.jsonl resultats/decodage.jsonl --rejouer
.venv/Scripts/python evaluer.py format resultats/format.jsonl --bib simpy
python scripts/figures_lot3.py                       # tableaux et figures du lot 3 à partir de resultats/
```
