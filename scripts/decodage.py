"""Lot 3.1 : LLM seul (sans RAG) sur les 15 tâches, n essais par tâche et par température.

Appelle Ollama (http://localhost:11434), extrait le code de la réponse et le teste avec
`executer_test` d'evaluer.py (même sous-processus que `evaluer.py taches --rejouer`).
Les tests ne sont jamais envoyés au modèle. Reprend là où il s'est arrêté.

    .venv/Scripts/python scripts/decodage.py --modele qwen3:1.7b --temperatures 0 0.4 0.8 1.2
    .venv/Scripts/python scripts/decodage.py --modele qwen3:1.7b-q8_0 --prefixe q8_0 --temperatures 0
"""
import argparse
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluer import executer_test  # noqa: E402

OLLAMA = "http://localhost:11434"
SYSTEME = (
    "Tu es un assistant Python expert de la bibliothèque SimPy 4.1.2. "
    "Réponds uniquement par un bloc de code Python complet (```python ... ```) qui contient les imports "
    "nécessaires et définit la fonction demandée. N'écris ni tests, ni exemple d'appel, ni explication."
)


def ollama(chemin, donnees=None, delai=600):
    req = urllib.request.Request(OLLAMA + chemin, method="POST" if donnees is not None else "GET",
                                 data=json.dumps(donnees).encode() if donnees is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read())


NUM_GPU = None  # None : GPU (RTX 3050 Laptop 4 Go) ; 0 : CPU seul avec --cpu


def generer(modele, enonce, temperature, graine, num_predict=1024):
    t0 = time.perf_counter()
    r = ollama("/api/chat", {
        "model": modele, "stream": False, "think": False,
        "messages": [{"role": "system", "content": SYSTEME}, {"role": "user", "content": enonce}],
        "options": {"temperature": temperature, "seed": graine, "num_predict": num_predict, "num_ctx": 4096,
                    **({} if NUM_GPU is None else {"num_gpu": NUM_GPU})},
    })
    latence = time.perf_counter() - t0
    return r["message"]["content"], latence, r


def extraire_code(texte):
    blocs = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", texte, flags=re.S)
    if blocs:
        return max(blocs, key=len).strip()
    # bloc ouvert mais jamais refermé (sortie coupée) : retirer aussi l'étiquette de langue. Avant le lot 7,
    # le mot « python » restait en tête du code et faisait échouer l'essai (NameError), voir resultats/lot7.md.
    texte = re.sub(r"```(?:python|py)?[ \t]*\n?", "", texte)
    return texte.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modele", default="qwen3:1.7b")
    ap.add_argument("--prefixe", default="llm_seul", help="début du nom de configuration")
    ap.add_argument("--temperatures", type=float, nargs="+", default=[0.0, 0.4, 0.8, 1.2])
    ap.add_argument("--essais", type=int, default=5)
    ap.add_argument("--sortie", default=str(ROOT / "resultats/decodage.jsonl"))
    ap.add_argument("--cpu", action="store_true", help="num_gpu: 0")
    a = ap.parse_args()
    global NUM_GPU
    NUM_GPU = 0 if a.cpu else None

    taches = [json.loads(l) for l in (ROOT / "data/taches.jsonl").read_text("utf-8").splitlines() if l.strip()]
    sortie = Path(a.sortie)
    faits = set()
    if sortie.exists():
        for l in sortie.read_text("utf-8").splitlines():
            if l.strip():
                r = json.loads(l)
                faits.add((r["config"], r["tid"], r["essai"]))
    version = ollama("/api/version")["version"]
    info = ollama("/api/show", {"model": a.modele})["details"]
    print(f"{a.modele} ({info.get('parameter_size')}, {info.get('quantization_level')}), Ollama {version}", flush=True)

    with sortie.open("a", encoding="utf-8") as f:
        for temp in a.temperatures:
            config = f"{a.prefixe}_T{temp:.1f}"
            reussis = 0
            for t in taches:
                for essai in range(a.essais):
                    if (config, t["id"], essai) in faits:
                        continue
                    texte, latence, brut = generer(a.modele, t["enonce"], temp, graine=1000 + essai)
                    code = extraire_code(texte)
                    ok = executer_test(code, t["tests"], 20)
                    reussis += ok
                    n_tok = brut.get("eval_count", 0)
                    duree = brut.get("eval_duration", 0) / 1e9
                    f.write(json.dumps({
                        "config": config, "tid": t["id"], "essai": essai, "reussi": ok, "code": code,
                        "sortie": texte, "etapes": 1, "latence_s": round(latence, 3),
                        "modele": a.modele, "quantification": info.get("quantization_level"),
                        "temperature": temp, "graine": 1000 + essai, "ollama": version,
                        "tokens_sortie": n_tok, "materiel": "CPU" if NUM_GPU == 0 else "GPU", "debit_tok_s": round(n_tok / duree, 2) if duree else None,
                    }, ensure_ascii=False) + "\n")
                    f.flush()
                    print(f"{config} {t['id']} essai {essai}: {'OK' if ok else 'échec'} ({latence:.1f} s)", flush=True)
            print(f"== {config} : {reussis} nouveaux succès", flush=True)


if __name__ == "__main__":
    main()
