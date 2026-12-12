"""Lot 2.2 : perplexité causale sur CPU, sans entraînement."""
import hashlib
import json
import math
import tarfile
import urllib.request
from pathlib import Path

import torch
from huggingface_hub import snapshot_download
from tokenizers import Tokenizer
from transformers import AutoModelForCausalLM

ROOT = Path(__file__).resolve().parents[1]
MODEL = "HuggingFaceTB/SmolLM2-135M"
REV = "93efa2f097d58c2a74874c7e644dbc9b0cee75a2"
URL = "https://files.pythonhosted.org/packages/4a/38/fb393d1a5c2f35b65609e8d3c39d1508ada6a767c7e624ffa16ed3e84ffd/simpy-4.1.2.tar.gz"
SHA = "76ef36b71e0436ba94e55febc001c78879e493a323f045bbcfbb0b216e9b1fbc"
WINDOW, STEP = 512, 256


def exemples():
    cache = ROOT / "cache" / "simpy-4.1.2.tar.gz"
    if not cache.exists():
        cache.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(URL, timeout=90) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != SHA:
            raise ValueError("Archive SimPy corrompue")
        cache.write_bytes(data)
    if hashlib.sha256(cache.read_bytes()).hexdigest() != SHA:
        raise ValueError("Empreinte du cache SimPy incorrecte")
    with tarfile.open(cache) as archive:
        for name in sorted(archive.getnames()):
            if name.startswith("simpy-4.1.2/docs/examples/code/") and name.endswith(".py"):
                yield archive.extractfile(name).read().decode("utf-8").replace("\r\n", "\n")


def corpus():
    def lignes(nom):
        with (ROOT / "data" / nom).open(encoding="utf-8-sig") as f:
            return [json.loads(l) for l in f if l.strip()]

    docs = [r["doc"] for r in lignes("corpus/simpy.jsonl") if r["doc"].strip()]
    fr = [r["question"] + " " + r["reponse_attendue"] for r in lignes("questions.jsonl")]
    fr.extend(r["enonce"] for r in lignes("taches.jsonl"))
    fr.append((ROOT / "data/ppl/simulation_fr.txt").read_text(encoding="utf-8").strip())
    return {"docstrings": "\n\n".join(dict.fromkeys(docs)),
            "code": "\n\n".join(exemples()), "francais": "\n\n".join(fr)}


@torch.inference_mode()
def mesurer(model, ids):
    # Le premier token sert de contexte. Chaque cible de 1 à N-1 est prédite une fois.
    x = torch.tensor(ids, dtype=torch.long)
    scores = []
    debut_cibles = 1
    while debut_cibles < len(ids):
        fin = min(len(ids), WINDOW if debut_cibles == 1 else debut_cibles + STEP)
        debut = max(0, fin - WINDOW)
        logits = model(x[None, debut:fin-1], use_cache=False).logits[0]
        # Le logit à l'indice i prédit le token i+1.
        predictions = logits[debut_cibles - debut - 1:]
        nll = torch.nn.functional.cross_entropy(
            predictions, x[debut_cibles:fin], reduction="none")
        scores.extend((-nll).tolist())
        debut_cibles = fin
    if len(scores) != len(ids) - 1 or not all(math.isfinite(v) and v <= 0 for v in scores):
        raise ValueError("Scores invalides")
    return scores


def main():
    torch.set_num_threads(min(4, torch.get_num_threads()))
    dossier = Path(snapshot_download(MODEL, revision=REV,
                                    allow_patterns=["*.json", "model.safetensors"]))
    tokenizer = Tokenizer.from_file(str(dossier / "tokenizer.json"))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    textes = corpus()
    sequences = {k: tokenizer.encode(v, add_special_tokens=False).ids for k, v in textes.items()}
    for nom, ids in sequences.items():
        print(nom, len(ids)-1, "tokens à prédire", flush=True)
        if len(ids)-1 < 5000:
            raise ValueError(f"{nom} trop court")
    model = AutoModelForCausalLM.from_pretrained(
        dossier, local_files_only=True, use_safetensors=True, dtype=torch.float32).eval()
    rows = []
    for nom, ids in sequences.items():
        scores = mesurer(model, ids)
        total = math.fsum(scores)
        ppl = math.exp(-total / len(scores))
        exemple = [{"id": idx, "texte": tokenizer.decode([idx]), "logprob": lp,
                    "probabilite": math.exp(lp)} for idx, lp in zip(ids[1:4], scores[:3])]
        rows.append(dict(modele=MODEL, revision=REV, categorie=nom, nb_tokens=len(scores),
                         somme_logprob=total, perplexite=ppl, fenetre=WINDOW, pas=STEP,
                         sha256=hashlib.sha256(textes[nom].encode()).hexdigest(),
                         premier_token=tokenizer.decode(ids[:1]), exemple=exemple))
        print(nom, ppl, flush=True)
    out = ROOT / "resultats/ppl.jsonl"
    out.parent.mkdir(exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n"
                           for r in rows), encoding="utf-8")


if __name__ == "__main__":
    main()
