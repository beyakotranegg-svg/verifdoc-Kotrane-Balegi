"""Régénère tous les tableaux et figures du rapport à partir de resultats/ (aucun modèle n'est relancé).

    python scripts/reproduire.py --rapide    # moins de 5 minutes : rien n'est réexécuté
    python scripts/reproduire.py             # en plus, réexécute le code final des tâches avec les tests (--rejouer)

Tableaux : resultats/tableaux/<étape>.md (un fichier par étape, Markdown prêt à recopier).
Figures  : figures/lot3_temperature.png, figures/lot3_lora_pertes.png, figures/lot4_rappel.png.

Deux interpréteurs, comme dans le reste du projet :
- celui qui lance ce script (matplotlib, pour les figures) ;
- celui où SimPy 4.1.2 est installé (VERIFDOC_PY, sinon .venv), pour tout ce qui importe SimPy :
  symboles existants (evaluer.py format / generation) et rejeu des tâches.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLEAUX = ROOT / "resultats/tableaux"


def python_simpy():
    if os.environ.get("VERIFDOC_PY"):
        return os.environ["VERIFDOC_PY"]
    for c in (ROOT / ".venv/Scripts/python.exe", ROOT / ".venv/bin/python"):
        if c.exists():
            return str(c)
    return sys.executable


def tableau_tokenisation():
    """Lot 2.1 : tableau de resultats/tokenisation.jsonl (le script d'origine télécharge les tokenizers)."""
    lignes = [json.loads(l) for l in (ROOT / "resultats/tokenisation.jsonl").read_text("utf-8").splitlines() if l.strip()]
    nom = lambda m: m.split("/")[-1]
    out = ["## Tokenisation (lot 2.1)\n",
           "| modèle | texte | entrées | mots | caractères | tokens | tokens/mot | tokens/caractère |",
           "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in lignes:
        if r["type"] in ("documentation", "questions", "code"):
            out.append(f"| {nom(r['modele'])} | {r['type']} | {r['entrees']} | {r['mots']} | {r['caracteres']} | "
                       f"{r['tokens']} | {r['tokens_par_mot']:.2f} | {r['tokens_par_caractere']:.3f} |")
    out += ["\n## Coût d'un prompt RAG à 5 passages\n",
            "| modèle | question | tokens | fenêtre (config HF) | part de la fenêtre |", "|---|---|---:|---:|---:|"]
    for r in lignes:
        if r["type"] == "rag":
            out.append(f"| {nom(r['modele'])} | {r['question']} | {r['tokens']} | {r['contexte_config']} | "
                       f"{r['pourcentage']:.2f} % |")
    out += ["\n## Découpages\n", "| modèle | texte | tokens |", "|---|---|---|"]
    for r in lignes:
        if r["type"] == "exemple":
            out.append(f"| {nom(r['modele'])} | `{r['texte']}` | {' · '.join(f'`{t}`' for t in r['tokens'])} |")
    return "\n".join(out) + "\n"


def tableau_par_type():
    """Lot 4 : rappel@1, rappel@5 et MRR par configuration et par type (écrit par scripts.mesures_recherche)."""
    lignes = [json.loads(l) for l in (ROOT / "resultats/recherche_par_type.jsonl").read_text("utf-8").splitlines()
              if l.strip()]
    out = ["## Recherche par type de question (lot 4)\n",
           "| config | type | n | rappel@1 | rappel@5 | MRR@10 |", "|---|---|---:|---:|---:|---:|"]
    for r in lignes:
        out.append(f"| {r['config']} | {r['type']} | {r['n']} | {r['rappel_1']:.3f} | {r['rappel_5']:.3f} | "
                   f"{r['mrr_10']:.3f} |")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapide", action="store_true", help="sans réexécuter le code des tâches")
    a = ap.parse_args()
    fig, simpy_py = sys.executable, python_simpy()
    rejeu = [] if a.rapide else ["--rejouer"]
    ev = str(ROOT / "evaluer.py")
    etapes = [
        ("lot2_perplexite_vrai_faux", fig, [ev, "ppl", "resultats/ppl.jsonl", "resultats/vrai_faux.jsonl"]),
        ("lot3_decodage_quantification_lora", fig, ["scripts/figures_lot3.py"]),
        ("lot3_format_lora", simpy_py, [ev, "format", "resultats/format.jsonl", "--bib", "simpy"]),
        ("lot4_recherche", fig, [ev, "recherche", "data/questions.jsonl", "resultats/recherche.jsonl"]),
        ("lot4_recherche_par_type", fig, ["-m", "scripts.mesures_recherche"]),
        ("lot4_generation", simpy_py, [ev, "generation", "data/questions.jsonl", "resultats/generation.jsonl",
                                       "--bib", "simpy"]),
        ("lot5_taches", simpy_py, [ev, "taches", "data/taches.jsonl", "resultats/taches.jsonl", *rejeu]),
        ("lot5_agent_detail", simpy_py, ["scripts/resume_agent.py", *rejeu]),
        ("lot7_erreurs", simpy_py, ["scripts/analyse_erreurs.py"]),
    ]
    if (ROOT / "data/attaques.jsonl").exists() and (ROOT / "resultats/attaques.jsonl").exists():
        etapes.append(("lot6_attaques", fig, [ev, "attaques", "data/attaques.jsonl", "resultats/attaques.jsonl"]))
        etapes.append(("lot6_securite_detail", fig, ["scripts/resume_securite.py"]))

    TABLEAUX.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", MPLBACKEND="Agg")
    t_total, echecs = time.perf_counter(), []

    t0 = time.perf_counter()
    (TABLEAUX / "lot2_tokenisation.md").write_text(tableau_tokenisation(), encoding="utf-8")
    print(f"ok    lot2_tokenisation ({time.perf_counter() - t0:.1f} s)", flush=True)

    for nom, py, args in etapes:
        t0 = time.perf_counter()
        p = subprocess.run([py, *args], cwd=ROOT, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        texte = p.stdout
        if nom == "lot4_recherche_par_type" and p.returncode == 0:
            texte += tableau_par_type()
        if p.returncode == 0:  # en cas d'échec, garder le tableau précédent intact
            (TABLEAUX / f"{nom}.md").write_text(texte, encoding="utf-8")
        etat = "ok" if p.returncode == 0 else "ÉCHEC"
        print(f"{etat:5} {nom} ({time.perf_counter() - t0:.1f} s)", flush=True)
        if p.returncode != 0:
            echecs.append(nom)
            print(p.stderr[-2000:], file=sys.stderr)

    print(f"\nTableaux dans {TABLEAUX.relative_to(ROOT)}/, figures dans figures/ "
          f"({time.perf_counter() - t_total:.0f} s au total).")
    if echecs:
        print("Étapes en échec :", ", ".join(echecs), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
