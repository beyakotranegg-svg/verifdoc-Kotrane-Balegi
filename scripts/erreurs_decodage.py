"""Lot 3 : classe les essais échoués de resultats/decodage.jsonl par exception levée.

Réexécute chaque code échoué avec ses tests (même isolation qu'evaluer.py : `python -I`, dossier
temporaire, environnement vidé) et garde la dernière ligne de l'erreur.
À lancer avec le Python où SimPy est installé :

    .venv/Scripts/python scripts/erreurs_decodage.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def erreur(code, tests, delai=20):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "essai.py")
        Path(f).write_text(code + "\n\n# ---- tests ----\n" + tests + "\n", "utf-8")
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8",
               "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
        try:
            p = subprocess.run([sys.executable, "-I", f], cwd=d, capture_output=True, timeout=delai, env=env,
                               text=True, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            return "Timeout", "délai dépassé"
    lignes = p.stderr.strip().splitlines() or ["?"]
    derniere = lignes[-1]
    m = re.match(r"(\w+(?:Error|Exception|Exit)?)\b", derniere)
    # une assertion des tests échouée : on garde la ligne d'assert concernée
    if derniere.startswith("AssertionError"):
        asserts = [l.strip() for l in lignes if l.strip().startswith("assert")]
        return "AssertionError", asserts[-1] if asserts else derniere
    return (m.group(1) if m else "Autre"), derniere.replace(str(ROOT), "<depot>")[:200]


def main():
    taches = {t["id"]: t for t in map(json.loads, (ROOT / "data/taches.jsonl").read_text("utf-8").splitlines()) }
    lignes = []
    for l in (ROOT / "resultats/decodage.jsonl").read_text("utf-8").splitlines():
        r = json.loads(l)
        if r["reussi"]:
            continue
        cat, msg = erreur(r["code"], taches[r["tid"]]["tests"])
        lignes.append({"config": r["config"], "tid": r["tid"], "essai": r["essai"], "categorie": cat, "message": msg})
    (ROOT / "resultats/decodage_erreurs.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lignes), "utf-8")
    print(len(lignes), "échecs classés")


if __name__ == "__main__":
    main()
