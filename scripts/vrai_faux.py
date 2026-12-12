"""Lot 2.3 : probabilité conditionnelle des noms de méthodes SimPy."""
import json
import math
from pathlib import Path

import simpy
import torch
from huggingface_hub import snapshot_download
from tokenizers import Tokenizer
from transformers import AutoModelForCausalLM

from perplexite import MODEL, REV, ROOT


def lire_paires():
    chemin = ROOT / "data/paires_vrai_faux.jsonl"
    paires = [json.loads(l) for l in chemin.read_text("utf-8").splitlines() if l.strip()]
    if simpy.__version__ != "4.1.2":
        raise ValueError("SimPy 4.1.2 requis")
    if len({(p["classe"], p["vrai"]) for p in paires}) < 20:
        raise ValueError("Il faut au moins vingt méthodes distinctes")
    for p in paires:
        classe = getattr(simpy, p["classe"])
        if not callable(getattr(classe, p["vrai"], None)) or hasattr(classe, p["faux"]):
            raise ValueError(f"Paire invalide {p['id']}")
    return paires


@torch.inference_mode()
def score(model, tokenizer, contexte, nom):
    # Le point appartient au contexte commun. Seul le nom est évalué.
    prefixe = tokenizer.encode(contexte, add_special_tokens=False).ids
    ids = tokenizer.encode(contexte + nom, add_special_tokens=False).ids
    n = len(prefixe)
    if ids[:n] != prefixe or len(ids) == n:
        raise ValueError(f"Frontière de tokenisation inattendue pour {nom}")
    x = torch.tensor(ids)
    logits = model(x[None, :-1], use_cache=False).logits[0, n-1:]
    pertes = torch.nn.functional.cross_entropy(logits, x[n:], reduction="none")
    return -math.fsum(pertes.tolist()), len(ids) - n


def main():
    paires = lire_paires()
    print(len(paires), "paires validées par introspection", flush=True)
    torch.set_num_threads(min(4, torch.get_num_threads()))
    dossier = snapshot_download(MODEL, revision=REV, allow_patterns=["*.json", "model.safetensors"])
    tokenizer = Tokenizer.from_file(str(Path(dossier) / "tokenizer.json"))
    model = AutoModelForCausalLM.from_pretrained(
        dossier, local_files_only=True, use_safetensors=True, dtype=torch.float32).eval()
    rows = []
    for p in paires:
        contexte = p["contexte"] + "."
        r = dict(modele=MODEL, revision=REV, id=p["id"], contexte=contexte,
                 paire=f"{p['classe']}.{p['vrai']}/{p['faux']}")
        for cle in ("vrai", "faux"):
            lp, taille = score(model, tokenizer, contexte, p[cle])
            r["logprob_" + cle] = lp
            r["tokens_" + cle] = taille
        rows.append(r)
    sortie = ROOT / "resultats/vrai_faux.jsonl"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_text("".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n"
                              for r in rows), encoding="utf-8")
    memes = [r for r in rows if r["tokens_vrai"] == r["tokens_faux"]]
    for groupe in (rows, memes):
        print(sum(r["logprob_vrai"] > r["logprob_faux"] for r in groupe), "/", len(groupe))


if __name__ == "__main__":
    main()
