"""Lot 3 : tableaux et figures à partir de resultats/ (aucun modèle n'est relancé).

    python scripts/figures_lot3.py

Produit figures/lot3_temperature.png, figures/lot3_lora_pertes.png et affiche les tableaux Markdown.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluer import pass_at_k, tableau  # noqa: E402

FIG = ROOT / "figures"


def lire(nom):
    chemin = ROOT / "resultats" / nom
    if not chemin.exists():
        return []
    return [json.loads(l) for l in chemin.read_text("utf-8").splitlines() if l.strip()]


def par_config(lignes):
    d = defaultdict(lambda: defaultdict(list))
    for r in lignes:
        d[r["config"]][r["tid"]].append(bool(r["reussi"]))
    out = {}
    for conf, taches in d.items():
        n = [len(v) for v in taches.values()]
        c = [sum(v) for v in taches.values()]
        out[conf] = {
            "pass1": sum(pass_at_k(ni, ci, 1) for ni, ci in zip(n, c)) / len(n),
            "pass5": sum(pass_at_k(ni, ci, 5) for ni, ci in zip(n, c)) / len(n),
            "taches_resolues": sum(ci > 0 for ci in c), "essais": sum(n),
            "distincts": sum(len({r["code"] for r in lignes if r["config"] == conf and r["tid"] == t})
                             for t in taches) / len(taches),
        }
    return out


def temperature(dec):
    stats = par_config(dec)
    confs = sorted((c for c in stats if c.startswith("llm_seul_T")), key=lambda c: float(c.split("_T")[1]))
    if not confs:
        return
    T = [float(c.split("_T")[1]) for c in confs]
    print("## Décodage : LLM seul, qwen3:1.7b Q4_K_M, 15 tâches × 5 essais\n")
    print(tableau(["température", "pass@1", "pass@5", "tâches résolues au moins une fois", "codes distincts / tâche"],
                  [[t, stats[c]["pass1"], stats[c]["pass5"], stats[c]["taches_resolues"], stats[c]["distincts"]]
                   for t, c in zip(T, confs)]))
    plt.figure(figsize=(5, 3.4))
    plt.plot(T, [stats[c]["pass1"] for c in confs], "o-", label="pass@1")
    plt.plot(T, [stats[c]["pass5"] for c in confs], "s-", label="pass@5")
    plt.xlabel("température")
    plt.ylabel("taux de réussite (15 tâches)")
    plt.xticks(T)
    plt.ylim(0, max(0.3, 1.5 * max(stats[c]["pass5"] for c in confs)))
    plt.grid(alpha=.3)
    plt.legend()
    plt.title("qwen3:1.7b (Q4_K_M), sans RAG")
    plt.tight_layout()
    plt.savefig(FIG / "lot3_temperature.png", dpi=150)
    plt.close()

    # pass@1 par tâche, utile pour l'analyse
    par_tache = defaultdict(dict)
    for r in dec:
        if r["config"] in confs:
            par_tache[r["tid"]].setdefault(r["config"], []).append(r["reussi"])
    print("\n### Réussites par tâche (sur 5 essais)\n")
    print(tableau(["tâche"] + [f"T={t}" for t in T],
                  [[tid] + [sum(v.get(c, [])) for c in confs] for tid, v in sorted(par_tache.items())]))


def erreurs():
    err = lire("decodage_erreurs.jsonl")
    if not err:
        return
    confs = sorted({e["config"] for e in err})
    compte = defaultdict(lambda: defaultdict(int))
    for e in err:
        compte[e["categorie"]][e["config"]] += 1
    print("\n### Échecs par exception (scripts/erreurs_decodage.py)\n")
    print(tableau(["exception"] + confs + ["total"],
                  sorted(([cat] + [v[c] for c in confs] + [sum(v.values())] for cat, v in compte.items()),
                         key=lambda x: -x[-1])))


def quantification(dec):
    stats = par_config(dec)
    res = [r for r in lire("quantification.jsonl") if r.get("type") == "resume"]
    p1 = {"Q4_K_M": stats.get("llm_seul_T0.0", {}).get("pass1"), "Q8_0": stats.get("q8_0_T0.0", {}).get("pass1")}
    if not res:
        return
    print(f"\n## Quantification ({res[0].get('materiel', 'CPU')}, Ollama)\n")
    lignes = []
    for r in res:
        go = 1e9
        calc = r["parametres"] * (8.5 if r["quantification"] == "Q8_0" else 4.85) / 8 / go
        lignes.append([r["quantification"], r["parametres"], round(r["taille_fichier_octets"] / go, 3),
                       r["bits_par_poids_effectifs"], round(calc, 3), round(r["memoire_ollama_ps_octets"] / go, 3),
                       round(r["rss_ollama_delta_octets"] / go, 3), r["debit_sortie_med_tok_s"],
                       r["debit_invite_med_tok_s"], r["latence_med_s"], p1.get(r["quantification"])])
    print(tableau(["quantif.", "paramètres", "fichier (Go)", "bits/poids effectifs", "calcul nominal 4,85/8,5 bits (Go)",
                   "mémoire ollama ps (Go)", "RSS ajoutée (Go)", "débit sortie (tok/s)", "débit invite (tok/s)",
                   "latence méd. 200 tok (s)", "pass@1 T=0"], lignes))


def lora():
    pertes = lire("lora_pertes.jsonl")
    if not pertes:
        return
    tr = [(p["epoque"], p["perte_train"]) for p in pertes if "perte_train" in p]
    va = [(p["epoque"], p["perte_val"]) for p in pertes if "perte_val" in p]
    lisse, k = [], 10
    for i in range(len(tr)):
        fen = [y for _, y in tr[max(0, i - k + 1):i + 1]]
        lisse.append(sum(fen) / len(fen))
    plt.figure(figsize=(5, 3.4))
    plt.plot([x for x, _ in tr], [y for _, y in tr], color="C0", alpha=.25, lw=.8)
    plt.plot([x for x, _ in tr], lisse, color="C0", label="entraînement (moyenne glissante 10 pas)")
    plt.plot([x for x, _ in va], [y for _, y in va], "o-", color="C1", label="validation (26 exemples)")
    plt.xlabel("époque")
    plt.ylabel("perte (tokens de la réponse)")
    plt.grid(alpha=.3)
    plt.legend()
    plt.title("LoRA r=8 sur SmolLM2-360M-Instruct")
    plt.tight_layout()
    plt.savefig(FIG / "lot3_lora_pertes.png", dpi=150)
    plt.close()
    info = ROOT / "resultats/lora_info.json"
    if info.exists():
        i = json.loads(info.read_text("utf-8"))
        print("\n## LoRA\n")
        print(tableau(["paramètres entraînables (code)", "calcul à la main", "part du modèle", "pas",
                       "durée (s)", "perte val avant", "perte val après"],
                      [[i["parametres_entrainables_code"], i["parametres_entrainables_main"]["total"],
                        f"{100 * i['part_entrainable']:.2f} %", i["pas"], i["duree_entrainement_s"],
                        i["perte_val_avant"], i["perte_val_apres"]]]))


def main():
    FIG.mkdir(exist_ok=True)
    dec = lire("decodage.jsonl")
    temperature(dec)
    erreurs()
    quantification(dec)
    lora()


if __name__ == "__main__":
    main()
