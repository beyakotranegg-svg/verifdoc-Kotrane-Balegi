"""Depuis la racine : python -m scripts.recherche"""
import json
import math
import re
from collections import Counter
from pathlib import Path

import torch
from huggingface_hub import hf_hub_download, snapshot_download
from tokenizers import Tokenizer
from transformers import AutoModel

from scripts.decoupage import CONFIGS, MODELE, REVISION, ROOT, decouper, lire

E5 = "intfloat/multilingual-e5-small"
REV_E5 = "614241f622f53c4eeff9890bdc4f31cfecc418b3"


def mots(texte):
    return re.findall(r"[^\W_]+", texte.casefold())


class BM25:
    def __init__(self, textes, k1=1.5, b=0.75):
        self.docs = [Counter(mots(t)) for t in textes]
        df = Counter(m for doc in self.docs for m in doc)
        n = len(textes)
        moyenne = sum(d.total() for d in self.docs) / n
        self.idf = {m: math.log1p((n - f + 0.5) / (f + 0.5)) for m, f in df.items()}
        self.normes = [k1 * (1 - b + b * d.total() / moyenne) for d in self.docs]
        self.k1 = k1

    def scores(self, question):
        termes = list(dict.fromkeys(mots(question)))
        return [sum(self.idf[m] * d[m] * (self.k1 + 1) / (d[m] + norme)
                    for m in termes if m in d)
                for d, norme in zip(self.docs, self.normes)]


def classement(scores, positif=False):
    indices = [i for i, s in enumerate(scores) if not positif or s > 0]
    return sorted(indices, key=scores.__getitem__, reverse=True)


def fusion(rangs, k=60):
    scores = Counter()
    for ordre in rangs:
        for rang, i in enumerate(ordre, 1):
            scores[i] += 1 / (k + rang)
    return sorted(scores, key=scores.get, reverse=True), scores


class Encodeur:
    def __init__(self):
        dossier = Path(snapshot_download(E5, revision=REV_E5,
                       allow_patterns=["*.json", "model.safetensors", "sentencepiece.bpe.model"]))
        self.tokenizer = Tokenizer.from_file(str(dossier / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=512)
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id("<pad>"), pad_token="<pad>")
        self.model = AutoModel.from_pretrained(dossier, local_files_only=True,
                                               use_safetensors=True).eval()

    @torch.inference_mode()
    def encoder(self, textes, prefixe):
        lots = []
        for i in range(0, len(textes), 16):
            enc = self.tokenizer.encode_batch([prefixe + t for t in textes[i:i+16]])
            ids = torch.tensor([e.ids for e in enc])
            masque = torch.tensor([e.attention_mask for e in enc])
            etats = self.model(input_ids=ids, attention_mask=masque).last_hidden_state
            poids = masque.unsqueeze(-1)
            moyenne = (etats * poids).sum(1) / poids.sum(1)
            lots.append(torch.nn.functional.normalize(moyenne, dim=1))
        return torch.cat(lots)


def passages(mode):
    base = lire(f"passages/{mode}.jsonl")
    tokenizer = Tokenizer.from_file(hf_hub_download(MODELE, "tokenizer.json", revision=REVISION))
    for guide in lire("corpus/simpy_guide.jsonl"):
        source = dict(guide, version="4.1.2")
        base.extend(decouper(source, tokenizer, mode, *CONFIGS[mode]))
    return base


class Index:
    def __init__(self, mode, encodeur):
        self.docs = passages(mode)
        textes = [r["texte"] for r in self.docs]
        self.bm25 = BM25(textes)
        self.vecteurs = encodeur.encoder(textes, "passage: ")

    def chercher(self, question, vecteur, limite=10):
        lexical = self.bm25.scores(question)
        dense = (self.vecteurs @ vecteur).tolist()
        a, b = classement(lexical, positif=True), classement(dense)
        hybride, rrf = fusion([a, b])
        for nom, ordre, scores in [("bm25", a, lexical), ("dense", b, dense),
                                   ("rrf", hybride, rrf)]:
            choix = []
            for i in ordre[:limite]:
                doc = self.docs[i]
                choix.append(dict(id=doc["id"], symbole=doc["symbole"],
                                  texte=doc["texte"], score=scores[i]))
            yield nom, choix


def main():
    torch.set_num_threads(min(4, torch.get_num_threads()))
    questions = lire("questions.jsonl")
    encodeur = Encodeur()
    vecteurs = encodeur.encoder([q["question"] for q in questions], "query: ")
    lignes = []
    for mode in CONFIGS:
        index = Index(mode, encodeur)
        print(mode, len(index.docs), "passages", flush=True)
        for q, v in zip(questions, vecteurs, strict=True):
            for nom, choix in index.chercher(q["question"], v):
                lignes.append(dict(config=f"{mode}_{nom}", qid=q["id"], passages=choix))
    sortie = ROOT / "resultats/recherche.jsonl"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_text("".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n"
                              for r in lignes), encoding="utf-8")
    print(len(lignes), "classements")


if __name__ == "__main__":
    main()
