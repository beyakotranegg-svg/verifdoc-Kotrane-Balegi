"""Lot 4.1. Depuis la racine : python -m scripts.decoupage"""
import json
from pathlib import Path

from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

from evaluer import est_pertinent

ROOT = Path(__file__).resolve().parents[1]
MODELE = "Qwen/Qwen3-1.7B"
REVISION = "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"
# Taille et chevauchement du corps du passage, hors en-tête commun.
CONFIGS = {"symbole": (256, 0), "fenetre": (64, 16)}


def lire(nom):
    with (ROOT / "data" / nom).open(encoding="utf-8-sig") as f:
        return [json.loads(ligne) for ligne in f if ligne.strip()]


def decouper(source, tokenizer, mode, taille, chevauchement):
    if not 0 <= chevauchement < taille:
        raise ValueError("Le chevauchement doit être compris entre 0 et taille - 1")
    symbole, doc = source["id"], source["doc"]
    titre = symbole + source["signature"]
    offsets = tokenizer.encode(doc, add_special_tokens=False).offsets
    debut = 0
    while True:
        fin = min(debut + taille, len(offsets))
        # Découper le texte original pour conserver les caractères Unicode.
        a = offsets[debut][0] if debut else 0
        b = offsets[fin-1][1] if fin < len(offsets) else len(doc)
        texte = titre + "\n" + doc[a:b]
        yield dict(id=f"{mode}:{symbole}:{debut}", symbole=symbole,
                   version=source["version"], texte=texte, debut_token=debut,
                   fin_token=fin, debut_car=a, fin_car=b,
                   tokens_total=len(tokenizer.encode(texte, add_special_tokens=False).ids))
        if fin == len(offsets):
            break
        debut = fin - chevauchement


def verifier(passages, questions):
    preuves = [(q["id"], p) for q in questions for p in q["preuves"]]
    manquantes = [(qid, p) for qid, p in preuves
                  if not any(est_pertinent(r, p) for r in passages)]
    if manquantes:
        raise ValueError(f"Preuves absentes : {manquantes}")
    return len(preuves)


def main():
    tokenizer = Tokenizer.from_file(hf_hub_download(MODELE, "tokenizer.json", revision=REVISION))
    corpus = lire("corpus/simpy.jsonl")
    if len({s["id"] for s in corpus}) != len(corpus):
        raise ValueError("Symbole dupliqué")
    jeux = {}
    for mode, (taille, chevauchement) in CONFIGS.items():
        jeux[mode] = [p for s in corpus for p in decouper(s, tokenizer, mode, taille, chevauchement)]
    # Les questions ne servent qu'au contrôle après la construction des deux jeux.
    questions = lire("questions.jsonl")
    for mode, passages in jeux.items():
        n = verifier(passages, questions)
        print(mode, len(passages), "passages,", len({p["symbole"] for p in passages}),
              "symboles,", n, "preuves présentes, max avec titre :",
              max(p["tokens_total"] for p in passages))
    dossier = ROOT / "data/passages"
    dossier.mkdir(exist_ok=True)
    for mode, passages in jeux.items():
        (dossier / f"{mode}.jsonl").write_text(
            "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in passages),
            encoding="utf-8")


if __name__ == "__main__":
    main()
