"""Exporter ou importer les jugements humains du lot 4."""
import argparse
import csv
import hashlib
import json
import random
from collections import defaultdict

from scripts.decoupage import ROOT, lire

FICHIER = ROOT / "resultats/generation.jsonl"
GRILLE = ROOT / "resultats/relecture.csv"


def selection(questions):
    rng = random.Random(42)
    groupes = defaultdict(list)
    for q in questions.values():
        groupes[q["type"]].append(q["id"])
    retenus = set()
    for cat, ids in sorted(groupes.items()):
        retenus.update(rng.sample(sorted(ids), 4 if cat in ("reformulation", "exception") else 3))
    return retenus


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--importer", action="store_true")
    args = parser.parse_args()
    questions = {q["id"]: q for q in lire("questions.jsonl")}
    retenus = selection(questions)
    lignes = list(map(json.loads, FICHIER.read_text("utf8").splitlines()))
    if len(lignes) != 80 or len({(r["qid"], r["config"]) for r in lignes}) != 80:
        raise ValueError("Il faut 80 générations distinctes")
    grille, index = [], {}
    for r in lignes:
        if r["qid"] not in retenus:
            continue
        q = questions[r["qid"]]
        cle = hashlib.sha256((r["empreinte"] + r["reponse"] + q["reponse_attendue"]).encode()).hexdigest()[:16]
        index[cle] = r
        grille.append(dict(reference="R" + cle, qid=q["id"], type=q["type"],
                           question=q["question"], reponse=r["reponse"],
                           refus=int(r["refus"]), attendu=q["reponse_attendue"],
                           exacte="" if r["exacte"] is None else int(r["exacte"]), commentaire=""))
    if len(index) != 40:
        raise ValueError("La sélection doit contenir 40 réponses distinctes")
    if not args.importer:
        random.Random(42).shuffle(grille)
        with GRILLE.open("x", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=grille[0].keys(), delimiter=";")
            writer.writeheader()
            writer.writerows(grille)
        return
    with GRILLE.open(encoding="utf-8-sig", newline="") as f:
        for avis in csv.DictReader(f, delimiter=";"):
            note = avis["exacte"].strip()
            if note not in ("0", "1"):
                raise ValueError(f"Indiquer 0 ou 1 pour {avis['reference']}")
            r = index.pop(avis["reference"].removeprefix("R"))
            if avis["qid"] != r["qid"] or avis["reponse"] != r["reponse"]:
                raise ValueError("La réponse a changé")
            r["exacte"] = note == "1"
    if index:
        raise ValueError("Grille incomplète")
    tmp = FICHIER.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in lignes), encoding="utf8")
    tmp.replace(FICHIER)


if __name__ == "__main__":
    main()
