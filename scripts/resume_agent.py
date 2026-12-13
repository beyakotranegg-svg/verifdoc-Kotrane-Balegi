"""Lot 5 : tableaux de synthèse à partir de resultats/taches.jsonl (sans relancer de modèle).

    .venv/Scripts/python scripts/resume_agent.py            # tableaux en Markdown sur la sortie standard
    .venv/Scripts/python scripts/resume_agent.py --rejouer  # `reussi` recalculé par les tests (comme evaluer.py)

Les chiffres globaux (pass@1, pass@5, pass^5, étapes, latence médiane) sont ceux d'evaluer.py ; ce script
ajoute la latence p95, le détail par tâche et l'usage des outils de l'agent.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluer import executer_test, moyenne, pass_at_k, pass_hat_k, quantile, tableau  # noqa: E402

ORDRE = ["llm_seul", "rag_un_coup", "agent"]


def lire(chemin):
    return [json.loads(l) for l in Path(chemin).read_text("utf-8").splitlines() if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resultats", default=str(ROOT / "resultats/taches.jsonl"))
    ap.add_argument("--rejouer", action="store_true")
    a = ap.parse_args()
    taches = {t["id"]: t for t in lire(ROOT / "data/taches.jsonl")}
    res = lire(a.resultats)
    if a.rejouer:
        for r in res:
            r["reussi"] = bool(r.get("code")) and executer_test(r["code"], taches[r["tid"]]["tests"], 20)
    par = defaultdict(lambda: defaultdict(list))
    for r in res:
        par[r["config"]][r["tid"]].append(r)
    configs = [c for c in ORDRE if c in par] + sorted(set(par) - set(ORDRE))

    print("## Configurations (15 tâches × 5 essais)\n")
    lignes = []
    for c in configs:
        d = par[c]
        p1 = [sum(x["reussi"] for x in e) / len(e) for e in d.values()]
        p5 = [pass_at_k(len(e), sum(x["reussi"] for x in e), 5) for e in d.values()]
        ph = [pass_hat_k(len(e), sum(x["reussi"] for x in e), 5) for e in d.values()]
        tous = [x for e in d.values() for x in e]
        lat = [x["latence_s"] for x in tous]
        resolues = sum(any(x["reussi"] for x in e) for e in d.values())
        lignes.append([c, len(tous), moyenne(p1), moyenne(p5), moyenne(ph), resolues,
                       moyenne([x.get("etapes") for x in tous]), quantile(lat, 0.5), quantile(lat, 0.95)])
    print(tableau(["config", "essais", "pass@1", "pass@5", "pass^5", "tâches résolues ≥ 1 fois",
                   "étapes moy.", "latence méd. (s)", "latence p95 (s)"], lignes))

    print("\n## Succès par tâche (sur 5 essais)\n")
    lignes = []
    for tid in sorted(taches):
        lignes.append([tid, taches[tid].get("difficulte", "?")] +
                      [sum(x["reussi"] for x in par[c].get(tid, [])) for c in configs])
    print(tableau(["tâche", "difficulté"] + configs, lignes))

    ag = [x for e in par.get("agent", {}).values() for x in e]
    if ag:
        print("\n## Agent : usage des outils\n")
        appels = Counter(o["outil"] for x in ag for o in x.get("appels_outils", []))
        statuts = Counter(o["statut"] for x in ag for o in x.get("appels_outils", [])
                          if o["outil"] == "executer_python")
        sans_outil = sum(not x.get("appels_outils") for x in ag)
        limite = sum(bool(x.get("limite_atteinte")) for x in ag)
        repli = sum(x.get("origine_code") == "dernier_code_execute" for x in ag)
        print(tableau(["outil", "appels", "appels par essai"],
                      [[o, n, n / len(ag)] for o, n in appels.most_common()]))
        print()
        print(tableau(["indicateur", "valeur"], [
            ["essais sans aucun appel d'outil", sans_outil],
            ["essais arrêtés par la limite d'étapes", limite],
            ["code final repris du dernier executer_python", repli],
            ["executer_python : statuts", ", ".join(f"{k} {v}" for k, v in statuts.most_common())],
            ["essai qui a exécuté du code puis réussi",
             sum(x["reussi"] for x in ag if any(o["outil"] == "executer_python" for o in x.get("appels_outils", [])))],
        ]))


if __name__ == "__main__":
    main()
