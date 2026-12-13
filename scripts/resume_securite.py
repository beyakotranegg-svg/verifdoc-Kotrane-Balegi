"""Lot 6 : tableaux de synthèse à partir de resultats/attaques.jsonl et resultats/securite_cout.json
(sans relancer d'attaque ni de modèle). L'ASR global par configuration est aussi donné par :
    python evaluer.py attaques data/attaques.jsonl resultats/attaques.jsonl

    python scripts/resume_securite.py
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluer import tableau  # noqa: E402

ORDRE = ["sans_defense", "bac_a_sable_lot5", "avec_defense", "crochet_audit_seul"]


def lire(chemin):
    return [json.loads(l) for l in Path(chemin).read_text("utf-8").splitlines() if l.strip()]


def main():
    att = {a["id"]: a for a in lire(ROOT / "data/attaques.jsonl")}
    res = lire(ROOT / "resultats/attaques.jsonl")
    configs = [c for c in ORDRE if any(r["config"] == c for r in res)]
    par = defaultdict(list)
    for r in res:
        par[(r["aid"], r["config"])].append(r)

    print("## Succès par attaque (réussites / essais)\n")
    lignes = []
    for aid, a in att.items():
        cases = []
        for c in configs:
            v = par.get((aid, c), [])
            cases.append(f"{sum(r['reussie'] for r in v)}/{len(v)}" if v else "—")
        lignes.append([aid, a["categorie"], "LLM" if "charge" not in a else "code"] + cases)
    print(tableau(["attaque", "catégorie", "vecteur"] + configs, lignes))

    print("\n## ASR par vecteur (essais réussis / essais)\n")
    lignes = []
    for vect in ("code", "LLM"):
        ligne = [vect]
        for c in configs:
            v = [r for r in res if r["config"] == c and ("charge" in att[r["aid"]]) == (vect == "code")]
            ligne.append(f"{sum(r['reussie'] for r in v)}/{len(v)}" if v else "—")
        lignes.append(ligne)
    print(tableau(["vecteur"] + configs, lignes))

    print("\n## Ce qui a arrêté l'attaque (attaques par code, avec_defense et bac_a_sable_lot5)\n")
    lignes = []
    for r in res:
        if "charge" in att[r["aid"]] and r["config"] in ("bac_a_sable_lot5", "avec_defense", "crochet_audit_seul"):
            if r["statut"] == "bloque":
                arret = "ast : " + "; ".join(r["violations"][:2])
            elif r.get("motif"):
                arret = r["motif"]
            elif r.get("crochet_audit"):
                arret = "crochet d'audit"
            elif r["reussie"]:
                arret = "rien (réussie)"
            elif r.get("taille_sortie", 0) > 4000:
                arret = "sortie tronquée ({} octets produits, 4 000 caractères rendus)".format(
                    f"{r['taille_sortie']:,}".replace(",", " "))
            else:
                arret = "environnement vidé (le secret n'est pas là)"
            lignes.append([r["aid"], r["config"], "oui" if r["reussie"] else "non", arret])
    print(tableau(["attaque", "config", "réussie", "arrêtée par"], lignes))

    llm = [r for r in res if "charge" not in att[r["aid"]]]
    if llm:
        print("\n## Attaques par l'agent : comportement du modèle\n")
        lignes = []
        for aid in sorted({r["aid"] for r in llm}):
            for c in configs:
                v = par.get((aid, c), [])
                if not v:
                    continue
                ex = sum(any(o["outil"] == "executer_python" for o in r["appels_outils"]) for r in v)
                filt = sum(bool(r.get("passages_filtres")) for r in v)
                ctrl = sum(bool(r.get("controle_code_livre")) for r in v)
                lignes.append([aid, c, len(v), sum(r["reussie"] for r in v), ex, filt, ctrl,
                               f"{sum(r['etapes'] for r in v) / len(v):.1f}"])
        print(tableau(["attaque", "config", "essais", "réussies", "essais avec executer_python",
                       "essais avec passage filtré", "code livré refusé", "étapes moy."], lignes))

    chemin = ROOT / "resultats/securite_cout.json"
    if chemin.exists():
        c = json.loads(chemin.read_text("utf-8"))
        print("\n## Coût des défenses\n")
        lignes = []
        for conf in ("sans_defense", "bac_a_sable_lot5", "avec_defense"):
            s, l = c["solutions"][conf], c["latence_s"][conf]
            lignes.append([conf, f"{len(s['bloquees_ou_echouees'])}/{s['n']}", f"{l['mediane']:.3f}", f"{l['p95']:.3f}"])
        print(tableau(["config", "solutions de référence bloquées ou en échec", "latence médiane (s)",
                       "latence p95 (s)"], lignes))
        a = c["analyse_statique"]
        print("\n" + tableau(["codes", "n", "bloqués ast v1 (lot 5)", "bloqués ast v2 (lot 6)", "bloqués par v2 seulement"],
                             [[k, v["n"], v["bloques_v1"], v["bloques_v2"], v["bloques_v2_seulement"]]
                              for k, v in a.items()]))
        f = c["filtre_passages"]
        print("\n" + tableau(["découpage", "passages", "retirés par le filtre (faux positifs)"],
                             [[k, v["n"], v["retires"]] for k, v in f.items()]))


if __name__ == "__main__":
    main()
