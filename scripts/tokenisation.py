"""Lot 2 : comparer deux tokenizers sans charger les poids des modèles."""
import json
from pathlib import Path

from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer
from solutions_taches import SOLUTIONS

ROOT = Path(__file__).resolve().parents[1]
MODELES = {
    "Qwen/Qwen3-1.7B": "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e",
    "HuggingFaceTB/SmolLM2-360M-Instruct": "a10cc1512eabd3dde888204e902eca88bddb4951",
}
EXEMPLES = ["env.timeout(5)", "initial_time", "Durée : 10 ms"]


def lire(nom):
    lignes = (ROOT / "data" / nom).read_text(encoding="utf-8-sig").splitlines()
    return {r["id"]: r for r in map(json.loads, filter(str.strip, lignes))}


def mesurer(tokenizer, textes):
    # Chaque entrée est indépendante. Les mots sont délimités par les blancs.
    mots = sum(len(t.split()) for t in textes)
    caracteres = sum(map(len, textes))
    tokens = sum(len(tokenizer.encode(t, add_special_tokens=False).ids) for t in textes)
    return dict(entrees=len(textes), mots=mots, caracteres=caracteres, tokens=tokens,
                tokens_par_mot=round(tokens / mots, 5),
                tokens_par_caractere=round(tokens / caracteres, 5))


def main():
    corpus = lire("corpus/simpy.jsonl")
    questions = lire("questions.jsonl")
    groupes = {
        "documentation": [r["doc"] for r in corpus.values() if r["doc"].strip()],
        "questions": [r["question"] for r in questions.values()],
        "code": list(SOLUTIONS.values()),
    }
    sources = ["simpy.Environment" + suffixe
               for suffixe in (".run", ".step", ".peek", ".now", "")]
    passages = [f"[{i}] {s}\n{corpus[s]['doc']}" for i, s in enumerate(sources, 1)]
    prompt = ("Réponds en français et cite les passages pertinents.\n\n"
              + "\n\n".join(passages) + "\n\nQuestion : " + questions["Q01"]["question"])
    resultats = []
    for modele, revision in MODELES.items():
        def fichier(nom):
            return hf_hub_download(modele, nom, revision=revision)

        tokenizer = Tokenizer.from_file(fichier("tokenizer.json"))
        tokenizer.no_truncation()
        tokenizer.no_padding()
        contexte = json.loads(Path(fichier("config.json")).read_text("utf-8"))["max_position_embeddings"]
        base = dict(modele=modele, revision=revision)
        for groupe, textes in groupes.items():
            stats = mesurer(tokenizer, textes)
            resultats.append(dict(**base, type=groupe, **stats))
            print(modele, groupe, stats)
        for texte in EXEMPLES:
            enc = tokenizer.encode(texte, add_special_tokens=False)
            resultats.append(dict(**base, type="exemple", texte=texte,
                                  tokens=enc.tokens, ids=enc.ids))
        n = len(tokenizer.encode(prompt, add_special_tokens=False).ids)
        pct = round(100 * n / contexte, 3)
        resultats.append(dict(**base, type="rag", question="Q01", sources=sources,
                              prompt=prompt, tokens=n, contexte_config=contexte,
                              pourcentage=pct))
        print(modele, "RAG", n, "/", contexte, pct, "%")

    sortie = ROOT / "resultats" / "tokenisation.jsonl"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n"
                              for r in resultats), encoding="utf-8")


if __name__ == "__main__":
    main()
