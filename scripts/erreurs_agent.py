"""Lot 5 : classe les essais échoués de resultats/taches.jsonl (sans relancer de modèle).

Réexécute chaque code échoué avec ses tests (fonction `erreur` du lot 3, même isolation qu'evaluer.py),
puis range l'erreur dans une des quatre familles ci-dessous. Écrit resultats/taches_erreurs.jsonl et
affiche le tableau du §5 de resultats/lot5.md.

    .venv/Scripts/python scripts/erreurs_agent.py

Familles (règles appliquées dans cet ordre) :
- `reponse_incomplete` : le code livré n'est pas un programme complet (pas de `def`, mot « python » laissé
  en tête du bloc, `import simpy` absent, `SyntaxError`) ;
- `api_simpy` : SimPy mal appelé ou inventé (`ImportError`, `AttributeError`, `env` jamais créé, constructeur
  ou événement SimPy appelé de travers, `yield` d'un objet qui n'est pas un événement) ;
- `python_general` : autre erreur Python à l'exécution (variable non définie, mauvais déballage, etc.) ;
- `logique` : le code tourne mais donne un résultat faux (`AssertionError`) ou ne termine pas.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluer import tableau  # noqa: E402
from scripts.erreurs_decodage import erreur  # noqa: E402

ORDRE = ["llm_seul", "rag_un_coup", "agent"]
FAMILLES = ["reponse_incomplete", "api_simpy", "python_general", "logique"]
# noms de SimPy dont l'apparition dans un message d'erreur désigne un appel à SimPy
SIMPY = re.compile(r"\b(Store|FilterStore|PriorityStore|Resource|PriorityResource|PreemptiveResource|Container|"
                   r"Release|Request|PriorityRequest|Put|Get|Process|Timeout|Event|Environment|Interrupt|Interruption|AllOf|AnyOf|"
                   r"Condition)\b|simpy|is not a generator|Invalid yield|different environments")


def famille(code, cat, msg):
    if (cat == "SyntaxError" or "def " not in code or "name 'python'" in msg
            or "name 'simpy'" in msg or not re.search(r"^\s*(import simpy|from simpy)", code, re.M)):
        return "reponse_incomplete"
    if cat in ("AssertionError", "Timeout"):
        return "logique"
    if cat in ("ImportError", "AttributeError", "Invalid") or "name 'env'" in msg or SIMPY.search(msg):
        return "api_simpy"
    return "python_general"


def main():
    taches = {t["id"]: t for t in map(json.loads, (ROOT / "data/taches.jsonl").read_text("utf-8").splitlines())}
    lignes = []
    for l in (ROOT / "resultats/taches.jsonl").read_text("utf-8").splitlines():
        r = json.loads(l)
        if r["reussi"]:
            continue
        t = taches[r["tid"]]
        cat, msg = erreur(r["code"], t["tests"])
        lignes.append({"config": r["config"], "tid": r["tid"], "essai": r["essai"],
                       "difficulte": t["difficulte"], "categorie": cat,
                       "famille": famille(r["code"], cat, msg), "message": msg})
    (ROOT / "resultats/taches_erreurs.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lignes), "utf-8")

    n = Counter((x["config"], x["famille"]) for x in lignes)
    tot = Counter(x["config"] for x in lignes)
    print(tableau(["config", "échecs"] + FAMILLES,
                  [[c, tot[c]] + [f"{n[c, f]} ({100 * n[c, f] / tot[c]:.0f} %)" for f in FAMILLES]
                   for c in ORDRE if tot[c]]))
    print()
    d = Counter((x["config"], x["difficulte"], x["famille"]) for x in lignes)
    print(tableau(["config", "difficulté"] + FAMILLES,
                  [[c, niv] + [d[c, niv, f] for f in FAMILLES]
                   for c in ORDRE for niv in ("facile", "moyenne", "difficile") if tot[c]]))


if __name__ == "__main__":
    main()
