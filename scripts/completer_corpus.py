"""Lot 1 : compléter le corpus avec le guide utilisateur et les exemples de SimPy 4.1.2.

Source : l'archive source officielle de SimPy 4.1.2 (licence MIT), vérifiée par SHA-256.
On garde `docs/simpy_intro/`, `docs/topical_guides/` et `docs/examples/` ; on écarte
`docs/about/` (historique, remerciements), `docs/api_reference/` (déjà couvert par les
docstrings de data/corpus/simpy.jsonl) et le guide de portage depuis SimPy 2 (il décrit
une API qui n'existe plus et pousserait le modèle vers des noms obsolètes).

Nettoyage du reStructuredText :
- les rôles Sphinx (:class:`~simpy.events.Timeout`) deviennent le nom affiché (Timeout) ;
- les liens `texte <url>`_ deviennent leur texte ;
- les directives de mise en page (labels, currentmodule, toctree) disparaissent ;
- `.. code-block::` disparaît, le code indenté reste ;
- `.. literalinclude:: code/x.py` est remplacé par le contenu du fichier (code et sortie).

Chaque guide est découpé à ses titres de premier niveau (soulignés par « = ») pour que
chaque entrée traite d'un seul sujet. Sortie : data/corpus/simpy_guide.jsonl, au même
format que data/corpus/simpy.jsonl (id, type, module, signature, doc) plus source et licence.

    python scripts/completer_corpus.py            # écrit le fichier
    python scripts/completer_corpus.py --taille   # affiche aussi la taille (mots, tokens)
"""
import argparse
import hashlib
import json
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = ("https://files.pythonhosted.org/packages/4a/38/fb393d1a5c2f35b65609e8d3c39d1508ada6a767c7e624ffa16ed3e84ffd/"
       "simpy-4.1.2.tar.gz")
SHA = "76ef36b71e0436ba94e55febc001c78879e493a323f045bbcfbb0b216e9b1fbc"
PREFIXE = "simpy-4.1.2/docs/"
GARDES = ("simpy_intro/", "topical_guides/", "examples/")
ECARTES = {"simpy_intro/index.rst", "topical_guides/index.rst", "examples/index.rst",
           "topical_guides/porting_from_simpy2.rst"}
SORTIE = ROOT / "data" / "corpus" / "simpy_guide.jsonl"


def archive():
    cache = ROOT / "cache" / "simpy-4.1.2.tar.gz"
    if not cache.exists():
        cache.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(URL, timeout=90) as reponse:
            cache.write_bytes(reponse.read())
    if hashlib.sha256(cache.read_bytes()).hexdigest() != SHA:
        raise ValueError("Empreinte de l'archive SimPy incorrecte")
    return tarfile.open(cache)


def lire(tar, chemin):
    return tar.extractfile(PREFIXE + chemin).read().decode("utf-8").replace("\r\n", "\n")


def role(m):
    texte = m.group(1)
    lien = re.fullmatch(r"(.*?)\s*<[^>]+>", texte, re.S)
    if lien:
        return lien.group(1)
    if texte.startswith("~"):
        return texte[1:].split(".")[-1]
    return texte


def nettoyer(texte, tar, dossier):
    def inclure(m):
        nom = m.group(2).strip()
        try:
            contenu = lire(tar, dossier + nom).rstrip("\n")
        except KeyError:
            return ""
        return m.group(1) + "\n".join("    " + l if l else "" for l in contenu.split("\n"))

    texte = re.sub(r"^(\s*)\.\. literalinclude::\s*(\S+)[^\n]*(?:\n\1   +:[^\n]*)*", inclure, texte, flags=re.M)
    texte = re.sub(r"^\.\. _[^:]+:\s*$\n?", "", texte, flags=re.M)
    texte = re.sub(r"^\.\. (currentmodule|module)::[^\n]*\n?", "", texte, flags=re.M)
    texte = re.sub(r"^\.\. toctree::[^\n]*\n(?:[ \t]+[^\n]*\n|\n)*", "", texte, flags=re.M)
    texte = re.sub(r"^(\s*)\.\. code-block::[^\n]*\n", r"\1\n", texte, flags=re.M)
    texte = re.sub(r"^(\s*)\.\. (note|warning|seealso)::\s*", lambda m: m.group(1) + m.group(2).capitalize() + " : ",
                   texte, flags=re.M)
    texte = re.sub(r":[a-z]+:`([^`]+)`", role, texte)
    texte = re.sub(r"`([^`<]+?)\s*<[^>]+>`__?", r"\1", texte)
    texte = re.sub(r"\n{3,}", "\n\n", texte)
    return texte.strip("\n")


def sections(texte):
    """Découpe aux titres de premier niveau (ligne soulignée de « = », surlignée ou non)."""
    lignes = texte.split("\n")
    debuts = []
    for i in range(1, len(lignes)):
        if re.fullmatch(r"=+", lignes[i]) and lignes[i - 1].strip() and not re.fullmatch(r"=+", lignes[i - 1]):
            debut = i - 2 if i >= 2 and re.fullmatch(r"=+", lignes[i - 2]) else i - 1
            debuts.append((debut, lignes[i - 1].strip()))
    if not debuts:
        return [("", texte)]
    morceaux = []
    if "\n".join(lignes[:debuts[0][0]]).strip():
        morceaux.append(("", "\n".join(lignes[:debuts[0][0]])))
    for k, (debut, titre) in enumerate(debuts):
        fin = debuts[k + 1][0] if k + 1 < len(debuts) else len(lignes)
        morceaux.append((titre, "\n".join(lignes[debut:fin])))
    # un titre de document suivi d'une introduction seule est fusionné avec la section suivante
    fusion = []
    for titre, corps in morceaux:
        if fusion and len(fusion[-1][1].split()) < 40:
            fusion[-1] = (fusion[-1][0] or titre, fusion[-1][1] + "\n\n" + corps)
        else:
            fusion.append((titre, corps))
    return [(t, c.strip("\n")) for t, c in fusion]


def entrees():
    tar = archive()
    noms = sorted(n[len(PREFIXE):] for n in tar.getnames()
                  if n.startswith(PREFIXE) and n.endswith(".rst"))
    for nom in noms:
        if not nom.startswith(GARDES) or nom in ECARTES:
            continue
        dossier = nom.rsplit("/", 1)[0] + "/"
        texte = nettoyer(lire(tar, nom), tar, dossier)
        base = nom[:-4]
        exemple = nom.startswith("examples/")
        morceaux = [("", texte)] if exemple else sections(texte)
        for titre, corps in morceaux:
            if len(corps.split()) < 15 or titre.startswith("What's Next"):
                continue
            ident = "guide/" + base + (f"#{titre}" if titre and len(morceaux) > 1 else "")
            yield {"id": ident, "type": "exemple" if exemple else "guide", "module": "docs/" + nom,
                   "signature": "", "doc": corps, "source": URL, "licence": "MIT"}


def taille(lignes):
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer
    sys.path.insert(0, str(Path(__file__).parent))
    from tokenisation import MODELES

    corpus = [json.loads(l) for l in (ROOT / "data/corpus/simpy.jsonl").read_text("utf-8-sig").splitlines() if l.strip()]
    jeux = {"docstrings (simpy.jsonl)": [r["doc"] for r in corpus if r["doc"].strip()],
            "guide et exemples (simpy_guide.jsonl)": [r["doc"] for r in lignes]}
    jeux["total"] = jeux["docstrings (simpy.jsonl)"] + jeux["guide et exemples (simpy_guide.jsonl)"]
    toks = {m: Tokenizer.from_file(hf_hub_download(m, "tokenizer.json", revision=r)) for m, r in MODELES.items()}
    resultat = []
    for nom, textes in jeux.items():
        ligne = {"jeu": nom, "entrees": len(textes), "caracteres": sum(map(len, textes)),
                 "mots": sum(len(t.split()) for t in textes)}
        for m, tok in toks.items():
            ligne["tokens " + m.split("/")[1]] = sum(len(tok.encode(t, add_special_tokens=False).ids) for t in textes)
        resultat.append(ligne)
        print(json.dumps(ligne, ensure_ascii=False))
    (ROOT / "resultats" / "taille_corpus.json").write_text(
        json.dumps(resultat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--taille", action="store_true")
    args = parser.parse_args()
    lignes = list(entrees())
    ids = [l["id"] for l in lignes]
    assert len(ids) == len(set(ids)), "identifiants en double"
    SORTIE.write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in lignes), encoding="utf-8")
    print(f"{len(lignes)} entrées écrites dans {SORTIE.relative_to(ROOT)}")
    if args.taille:
        taille(lignes)


if __name__ == "__main__":
    main()
