"""Lot 3.2 : débit, latence et mémoire de deux quantifications du même modèle (Ollama, GPU par défaut).

À lancer SEUL sur la machine (aucune autre génération en cours), sinon débit et latence sont faussés.
Le pass@1 se lit dans resultats/decodage.jsonl (configs llm_seul_T0.0 et q8_0_T0.0).

    python scripts/quantification.py          # GPU (RTX 3050 Laptop, 4 Go de VRAM)
    python scripts/quantification.py --cpu    # CPU seul
"""
import argparse
import json
import platform
import statistics
import time
import urllib.request
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
OLLAMA = "http://localhost:11434"
MODELES = ["qwen3:1.7b", "qwen3:1.7b-q8_0"]
N_REPETITIONS = 3


def ollama(chemin, donnees=None):
    req = urllib.request.Request(OLLAMA + chemin, method="POST" if donnees is not None else "GET",
                                 data=json.dumps(donnees).encode() if donnees is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.loads(r.read())


def rss_ollama():
    """Mémoire résidente (octets) des processus Ollama : serveur ollama.exe et exécuteur llama-server.exe
    (sous Windows, c'est llama-server qui charge les poids)."""
    total = 0
    for p in psutil.process_iter(["name", "memory_info"]):
        nom = (p.info["name"] or "").lower()
        if ("ollama" in nom or "llama-server" in nom) and p.info["memory_info"]:
            total += p.info["memory_info"].rss
    return total


def decharger_tout():
    for m in ollama("/api/ps").get("models", []):
        ollama("/api/generate", {"model": m["name"], "keep_alive": 0})
    time.sleep(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpu", action="store_true", help="num_gpu: 0")
    a = ap.parse_args()
    a.gpu = not a.cpu
    options_materiel = {} if a.gpu else {"num_gpu": 0}
    sortie = ROOT / "resultats/quantification.jsonl"
    taches = [json.loads(l) for l in (ROOT / "data/taches.jsonl").read_text("utf-8").splitlines() if l.strip()]
    invites = [t["enonce"] for t in taches[:5]]
    version = ollama("/api/version")["version"]
    lignes = []
    for modele in MODELES:
        decharger_tout()
        rss_avant = rss_ollama()
        show = ollama("/api/show", {"model": modele})
        n_params = show.get("model_info", {}).get("general.parameter_count")
        taille_fichier = next((m["size"] for m in ollama("/api/tags")["models"] if m["name"] == modele), None)
        mesures = []
        for rep in range(N_REPETITIONS):
            for i, invite in enumerate(invites):
                t0 = time.perf_counter()
                r = ollama("/api/generate", {
                    "model": modele, "prompt": invite, "stream": False, "think": False, "keep_alive": "10m",
                    "options": {"temperature": 0, "seed": 1, "num_predict": 200, "num_ctx": 4096, **options_materiel}})
                lat = time.perf_counter() - t0
                m = {"modele": modele, "repetition": rep, "invite": i, "latence_s": round(lat, 3),
                     "chargement_s": round(r.get("load_duration", 0) / 1e9, 3),
                     "tokens_invite": r.get("prompt_eval_count"), "tokens_sortie": r.get("eval_count"),
                     "debit_invite_tok_s": round(r["prompt_eval_count"] / (r["prompt_eval_duration"] / 1e9), 2)
                     if r.get("prompt_eval_duration") else None,
                     "debit_sortie_tok_s": round(r["eval_count"] / (r["eval_duration"] / 1e9), 2)}
                mesures.append(m)
                print(m, flush=True)
        ps = next(m for m in ollama("/api/ps")["models"] if m["name"] == modele)
        rss_charge = rss_ollama()
        chaudes = [m for m in mesures if not (m["repetition"] == 0 and m["invite"] == 0)]
        resume = {
            "type": "resume", "modele": modele, "materiel": "GPU" if a.gpu else "CPU", "quantification": show["details"]["quantization_level"],
            "ollama": version, "processeur": platform.processor(), "parametres": n_params,
            "taille_fichier_octets": taille_fichier, "memoire_ollama_ps_octets": ps["size"],
            "memoire_vram_octets": ps.get("size_vram", 0), "rss_ollama_delta_octets": rss_charge - rss_avant,
            "debit_sortie_med_tok_s": statistics.median(m["debit_sortie_tok_s"] for m in chaudes),
            "debit_invite_med_tok_s": statistics.median(m["debit_invite_tok_s"] for m in chaudes if m["debit_invite_tok_s"]),
            "latence_med_s": statistics.median(m["latence_s"] for m in chaudes),
            "latence_premiere_requete_s": mesures[0]["latence_s"], "chargement_s": mesures[0]["chargement_s"],
            "bits_par_poids_effectifs": round(8 * taille_fichier / n_params, 2) if n_params and taille_fichier else None,
        }
        print(json.dumps(resume, indent=2), flush=True)
        lignes += [dict(type="mesure", **m) for m in mesures] + [resume]
    decharger_tout()
    sortie.write_text(
        "".join(json.dumps(l, ensure_ascii=False) + "\n" for l in lignes), "utf-8")


if __name__ == "__main__":
    main()
