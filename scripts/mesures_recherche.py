"""Lots 4.3 et 4.5 : python -m scripts.mesures_recherche"""
import json
from collections import defaultdict
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from evaluer import est_pertinent
from scripts.decoupage import ROOT, lire


def main():
    dossier = ROOT / "resultats"
    questions = {q["id"]: q for q in lire("questions.jsonl")}
    groupes = defaultdict(list)
    vus = set()
    for r in map(json.loads, (dossier / "recherche.jsonl").read_text("utf8").splitlines()):
        q = questions[r["qid"]]
        cle = r["config"], r["qid"]
        if cle in vus:
            raise ValueError(f"Doublon {cle}")
        vus.add(cle)
        if not q["preuves"]:
            continue
        rang = next((i for i, p in enumerate(r["passages"][:10], 1)
                     if any(est_pertinent(p, pr) for pr in q["preuves"])), None)
        for categorie in ("ensemble", q["type"]):
            groupes[r["config"], categorie].append(rang)
    configs = {c for c, _ in vus}
    if len(configs) != 6 or len(vus) != len(configs) * len(questions):
        raise ValueError("Grille de recherche incomplète")

    lignes = []
    for (config, cat), rangs in sorted(groupes.items()):
        rappels = [mean(r is not None and r <= k for r in rangs) for k in range(1, 11)]
        lignes.append(dict(config=config, type=cat, n=len(rangs), rappel_1=rappels[0],
                           rappel_5=rappels[4], mrr_10=mean(1/r if r else 0 for r in rangs),
                           rappels_k_1_a_10=rappels))
    (dossier / "recherche_par_type.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lignes), encoding="utf8")

    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(10, 4.8), layout="constrained")
    couleurs = {"dense": "#00796B", "bm25": "#B54A22", "rrf": "#5244A3"}
    for ax, mode in zip(axes, ("symbole", "fenetre")):
        for methode, couleur in couleurs.items():
            r = next(r for r in lignes if r["config"] == f"{mode}_{methode}" and r["type"] == "ensemble")
            ax.plot(range(1, 11), [100 * x for x in r["rappels_k_1_a_10"]],
                    label=methode.upper(), color=couleur, marker="o", markersize=4, linewidth=2)
        ax.set(title="Par symbole ou section" if mode == "symbole" else "Par fenêtre",
               xlabel="Nombre de passages retenus (k)", xticks=range(1, 11), ylim=(0, 100))
        ax.grid(axis="y", alpha=0.25)
        ax.legend(loc="lower right", frameon=False)
    axes[0].set_ylabel("Questions avec une preuve dans les k premiers (%)")
    fig.suptitle("SimPy — Effet du nombre de passages sur le rappel", fontsize=15)
    (ROOT / "figures").mkdir(exist_ok=True)
    fig.savefig(ROOT / "figures/lot4_rappel.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
