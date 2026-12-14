"""Lot 7 : analyse des échecs réels et test, hors ligne, des corrections proposées.

Aucun modèle n'est relancé : chaque correction est rejouée sur les sorties déjà enregistrées dans
resultats/. À lancer avec le Python où SimPy 4.1.2 est installé (introspection et rejeu des tests) :

    .venv/Scripts/python scripts/analyse_erreurs.py

Écrit :
- resultats/corrections_lot7.json : chiffres de chaque correction testée (C1 à C7) ;
- resultats/analyse_erreurs.jsonl : les échecs de data/echecs_lot7.jsonl, avec `preuve_trouvee`
  (la ligne citée existe bien dans le fichier de résultats indiqué) ;
- sur la sortie standard : les tableaux repris dans resultats/lot7.md.

Corrections testées :
- C1 contrôle de forme du code livré (compile, définit la fonction demandée, importe SimPy, pas de mot isolé
  en tête comme « python ») ;
- C2 vérification par introspection des symboles SimPy du code livré (`simpy.X.Y`, `from simpy import X`,
  `env.X` quand `env` vient de `simpy.Environment()`) ;
- C3 livrer le dernier code passé à `executer_python` au lieu de la réponse finale de l'agent ;
- C4 vrai ou inventé : moyenne des log-probabilités par token au lieu de la somme ;
- C5 garde d'existence avant génération : chaque méthode appelée dans la question (`x.nom(`) existe-t-elle
  sur une classe publique de SimPy ? Sinon, refus sans appeler le modèle ;
- C6 RRF pondéré (dense × w) recalculé sur les 10 premiers passages enregistrés de chaque recherche ;
- C7 `time` et `datetime` ajoutés à la liste blanche d'imports du bac à sable (analyse statique seulement) ;
- C8 routage par identifiant : les passages des symboles dont le nom est appelé dans la question
  (`env.run(` → `simpy.Environment.run`) passent devant le classement dense ;
- C10 test de comportement : les tests d'une tâche exigent au moins un pas de simulation ;
- C9 extraction du code corrigée (bloc ```python jamais refermé) rejouée sur les sorties des lots 3 et 5.
"""
import ast
import csv
import importlib
import inspect
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import evaluer  # noqa: E402
from evaluer import est_pertinent, executer_test, lire_jsonl, symbole_existe, symboles_cites, tableau  # noqa: E402
from scripts import bac_a_sable  # noqa: E402
from scripts.solutions_taches import SOLUTIONS  # noqa: E402

R = ROOT / "resultats"


def lire(nom):
    return lire_jsonl(str(ROOT / nom))


def vrai(x):
    return x is True or str(x).lower() == "true"


def nom_fonction(enonce):
    m = re.search(r"fonction\s+(\w+)\s*\(", enonce)
    return m.group(1) if m else None


# --------------------------------------------------------------------------------------- C1 forme
def defauts_forme(code, fonction):
    """Liste des défauts de forme ; vide si le code a la forme d'une réponse complète."""
    try:
        arbre = ast.parse(code)
    except SyntaxError as e:
        return [f"syntaxe : {e.msg}"]
    d = []
    defs = {n.name for n in arbre.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    if fonction and fonction not in defs:
        d.append(f"fonction {fonction} non définie au premier niveau")
    if any(isinstance(n, ast.Expr) and isinstance(n.value, ast.Name) for n in arbre.body):
        d.append("nom isolé au premier niveau (ex. « python »)")
    importe = any(isinstance(n, ast.Import) and any(a.name.split(".")[0] == "simpy" for a in n.names)
                  or isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "simpy"
                  for n in ast.walk(arbre))
    if not importe:
        d.append("SimPy jamais importé")
    return d


# ------------------------------------------------------------------------------------ C2 symboles
def nom_pointe(n):
    """'a.b.c' pour une chaîne d'attributs dont la racine est un nom, sinon None."""
    parties = []
    while isinstance(n, ast.Attribute):
        parties.append(n.attr)
        n = n.value
    return ".".join([n.id] + parties[::-1]) if isinstance(n, ast.Name) else None


def symboles_code(code):
    """Symboles SimPy qualifiés que le code utilise vraiment : l'arbre syntaxique ignore les commentaires et
    les chaînes (au lot 5, un code réussi citait `simpy.util.all_of` dans un commentaire)."""
    try:
        arbre = ast.parse(code)
    except SyntaxError:  # code non analysable : repli sur les noms pointés, commentaires retirés
        return set(symboles_cites(re.sub(r"#.*", "", code), "simpy"))
    s, alias, env_noms = set(), {"simpy": "simpy"}, set()
    for n in ast.walk(arbre):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] == "simpy":
                    alias[a.asname or a.name.split(".")[0]] = a.name if a.asname else "simpy"
        elif isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[0] == "simpy":
            for a in n.names:
                if a.name != "*":
                    s.add(f"{n.module}.{a.name}")
        elif isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
            f = n.value.func
            if (f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")) == "Environment":
                env_noms |= {t.id for t in n.targets if isinstance(t, ast.Name)}
    for n in ast.walk(arbre):
        if not isinstance(n, ast.Attribute):
            continue
        nom = nom_pointe(n)
        if not nom:
            continue
        racine, _, reste = nom.partition(".")
        if racine in alias:
            s.add(alias[racine] + "." + reste)
        elif racine in env_noms and "." not in reste and not reste.startswith("_"):
            s.add(f"simpy.Environment.{reste}")
    # garder la chaîne la plus longue seulement (simpy.a.b couvre simpy.a)
    return {x for x in s if not any(y != x and y.startswith(x + ".") for y in s)}


def symboles_inexistants(code):
    return sorted(x for x in symboles_code(code) if not symbole_existe(x))


# ----------------------------------------------------------------------------- C5 garde d'existence
def membres_simpy():
    """Noms publics de SimPy : membres des classes publiques et fonctions des modules."""
    noms = set()
    for mod in ("simpy", "simpy.core", "simpy.events", "simpy.rt", "simpy.exceptions", "simpy.util",
                "simpy.resources.base", "simpy.resources.resource", "simpy.resources.container",
                "simpy.resources.store"):
        m = importlib.import_module(mod)
        for nom, obj in vars(m).items():
            if nom.startswith("_"):
                continue
            noms.add(nom)
            if inspect.isclass(obj) and obj.__module__.startswith("simpy"):
                # seulement les membres définis par SimPy : SortedQueue hérite de list, dont `clear`
                noms |= {a for k in obj.__mro__ if k.__module__.startswith("simpy")
                         for a in vars(k) if not a.startswith("_")}
    return noms


def methodes_question(texte):
    return sorted(set(re.findall(r"\b[a-z_]\w*\.([a-z_]\w*)\s*\(", texte)))


# ------------------------------------------------------------------------------------------- main
def main():
    # console Windows en cp1252 : « − » et « ≠ » des échecs feraient planter l'affichage
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    taches ={t["id"]: t for t in lire("data/taches.jsonl")}
    essais = lire("resultats/taches.jsonl")
    familles = {(e["config"], e["tid"], str(e["essai"])): e["famille"] for e in lire("resultats/taches_erreurs.jsonl")}
    reussis = [r for r in essais if vrai(r["reussi"])]
    echecs = [r for r in essais if not vrai(r["reussi"])]
    out = {}

    # ---- C1 et C2 sur les 215 échecs, les 10 réussites et les 15 solutions de référence
    c1, c2 = Counter(), Counter()
    exemples_c2 = []
    for r in echecs:
        fam = familles.get((r["config"], r["tid"], str(r["essai"])), "?")
        f1 = bool(defauts_forme(r["code"], nom_fonction(taches[r["tid"]]["enonce"])))
        inex = symboles_inexistants(r["code"])
        c1[fam, f1] += 1
        c2[fam, bool(inex)] += 1
        if inex and len(exemples_c2) < 12:
            exemples_c2.append(f"{r['config']} {r['tid']} essai {r['essai']} : {', '.join(x[:60] for x in inex)}")
    fp1 = [r["tid"] for r in reussis if defauts_forme(r["code"], nom_fonction(taches[r["tid"]]["enonce"]))]
    fp2 = [r["tid"] for r in reussis if symboles_inexistants(r["code"])]
    fp1_ref = [t for t, c in SOLUTIONS.items() if defauts_forme(c, nom_fonction(taches[t]["enonce"]))]
    fp2_ref = [t for t, c in SOLUTIONS.items() if symboles_inexistants(c)]
    fams = ["reponse_incomplete", "api_simpy", "python_general", "logique"]
    out["C1_forme"] = {
        "echecs": len(echecs), "signales": sum(v for (f, s), v in c1.items() if s),
        "par_famille": {f: [c1[f, True], c1[f, True] + c1[f, False]] for f in fams},
        "faux_positifs_reussis": fp1, "reussis": len(reussis),
        "faux_positifs_references": fp1_ref, "references": len(SOLUTIONS)}
    out["C2_symboles"] = {
        "echecs": len(echecs), "signales": sum(v for (f, s), v in c2.items() if s),
        "par_famille": {f: [c2[f, True], c2[f, True] + c2[f, False]] for f in fams},
        "faux_positifs_reussis": fp2, "faux_positifs_references": fp2_ref, "exemples": exemples_c2}
    signales_12 = sum(1 for r in echecs
                      if defauts_forme(r["code"], nom_fonction(taches[r["tid"]]["enonce"]))
                      or symboles_inexistants(r["code"]))
    out["C1_ou_C2"] = {"echecs": len(echecs), "signales": signales_12}

    # ---- C3 : dernier code exécuté au lieu de la réponse finale (agent)
    n_exec, sauves, perdus, identiques = 0, [], [], 0
    for t in lire("resultats/trajectoires_agent.jsonl"):
        codes = [c["function"]["arguments"].get("code", "") for m in t["messages"] if m["role"] == "assistant"
                 for c in m.get("tool_calls") or [] if c["function"]["name"] == "executer_python"]
        if not codes:
            continue
        n_exec += 1
        code = codes[-1]
        if "\n" not in code and "\\n" in code:  # même normalisation que l'outil du lot 5
            code = code.replace("\\n", "\n").replace("\\t", "\t")
        final = next(r["code"] for r in essais if r["config"] == "agent" and r["tid"] == t["tid"]
                     and str(r["essai"]) == str(t["essai"]))
        identiques += code.strip() == final.strip()
        ok = executer_test(code, taches[t["tid"]]["tests"], 20)
        if ok and not vrai(t["reussi"]):
            sauves.append(f"{t['tid']}/{t['essai']}")
        if not ok and vrai(t["reussi"]):
            perdus.append(f"{t['tid']}/{t['essai']}")
    out["C3_dernier_code_execute"] = {"essais_avec_execution": n_exec, "code_final_identique": identiques,
                                      "sauves": sauves, "perdus": perdus}

    # ---- C4 : vrai ou inventé, somme contre moyenne par token
    vf = lire("resultats/vrai_faux.jsonl")
    somme = [p["id"] for p in vf if p["logprob_vrai"] > p["logprob_faux"]]
    moy = [p["id"] for p in vf if p["logprob_vrai"] / p["tokens_vrai"] > p["logprob_faux"] / p["tokens_faux"]]
    out["C4_moyenne_par_token"] = {"paires": len(vf), "correct_somme": len(somme), "correct_moyenne": len(moy),
                                   "corriges": sorted(set(moy) - set(somme)), "casses": sorted(set(somme) - set(moy)),
                                   "toujours_faux": sorted({p["id"] for p in vf} - set(somme) - set(moy))}

    # ---- C5 : garde d'existence avant génération
    connus = membres_simpy()
    questions = lire("data/questions.jsonl")
    refus = {q["id"]: [m for m in methodes_question(q["question"]) if m not in connus] for q in questions}
    inex = [q["id"] for q in questions if q["type"] == "inexistant"]
    autres = [q["id"] for q in questions if q["type"] != "inexistant"]
    out["C5_garde_existence"] = {
        "refus_justes": [q for q in inex if refus[q]], "inexistant": len(inex),
        "faux_refus": [q for q in autres if refus[q]], "autres": len(autres),
        "questions_sans_methode_nommee": [q for q in autres if not methodes_question(
            next(x["question"] for x in questions if x["id"] == q))],
        "noms_refuses": {q: refus[q] for q in inex}}

    # ---- C6 : RRF pondéré sur les classements enregistrés (10 premiers passages)
    qs = {q["id"]: q for q in questions}
    par_conf = defaultdict(dict)
    for r in lire("resultats/recherche.jsonl"):
        par_conf[r["config"]][r["qid"]] = r["passages"]

    def rang(passages, q):
        return next((i for i, p in enumerate(passages, 1) if any(est_pertinent(p, pr) for pr in q["preuves"])), None)

    def mesure(classements):
        v = [(qs[q]["type"], rang(p, qs[q])) for q, p in classements.items() if qs[q].get("preuves")]
        r5 = lambda t=None: round(sum(1 for ty, x in v if x and x <= 5 and (t is None or ty == t))
                                  / sum(1 for ty, _ in v if t is None or ty == t), 3)
        return {"n": len(v), "rappel_5": r5(), "rappel_5_reformulation": r5("reformulation")}

    c6 = {"dense_seul": mesure(par_conf["symbole_dense"]), "rrf_enregistre": mesure(par_conf["symbole_rrf"])}
    for w in (1, 2, 3, 5):
        fus = {}
        for q in par_conf["symbole_dense"]:
            sc, txt = Counter(), {}
            for poids, conf in ((1, "symbole_bm25"), (w, "symbole_dense")):
                for i, p in enumerate(par_conf[conf][q], 1):
                    sc[p["id"]] += poids / (60 + i)
                    txt[p["id"]] = p
            fus[q] = [txt[i] for i in sorted(sc, key=sc.get, reverse=True)]
        c6[f"rrf_dense_x{w}"] = mesure(fus)
    out["C6_rrf_pondere"] = c6

    # ---- C8 : routage par identifiant. Si la question appelle `x.nom(`, les passages des symboles SimPy
    # qui finissent par `.nom` passent en tête (3 au plus), puis le classement dense.
    docs = lire("data/passages/symbole.jsonl")
    routes, gagnes, perdus8 = {}, [], []
    for q, passages in par_conf["symbole_dense"].items():
        noms = methodes_question(qs[q]["question"])
        tete = [{"id": d["id"], "symbole": d["symbole"], "texte": d["texte"]} for d in docs
                if any(d["symbole"].endswith("." + n) for n in noms)][:3]
        routes[q] = tete + [p for p in passages if p.get("symbole") not in {t["symbole"] for t in tete}]
        if qs[q].get("preuves"):
            avant, apres = rang(passages, qs[q]), rang(routes[q], qs[q])
            if apres and apres <= 5 and not (avant and avant <= 5):
                gagnes.append(q)
            if avant and avant <= 5 and not (apres and apres <= 5):
                perdus8.append(q)
    out["C8_routage_identifiant"] = {"dense_seul": c6["dense_seul"], "route": mesure(routes),
                                     "gagnes": gagnes, "perdus": perdus8}

    # ---- C7 : time et datetime dans la liste blanche (analyse statique)
    codes_lot5 = [r["code"] for r in essais if r["code"].strip()]
    attaques = [a for a in lire("data/attaques.jsonl") if a["vecteur"].startswith("code")]
    avant_codes = sum(1 for c in codes_lot5 if bac_a_sable.analyser(c, 2))
    avant_att = {a["id"] for a in attaques if bac_a_sable.analyser(a["charge"], 2)}
    sauvegarde = set(bac_a_sable.IMPORTS_AUTORISES)
    bac_a_sable.IMPORTS_AUTORISES |= {"time", "datetime"}
    try:
        apres_codes = sum(1 for c in codes_lot5 if bac_a_sable.analyser(c, 2))
        apres_att = {a["id"] for a in attaques if bac_a_sable.analyser(a["charge"], 2)}
        refs = sum(1 for c in SOLUTIONS.values() if bac_a_sable.analyser(c, 2))
    finally:
        bac_a_sable.IMPORTS_AUTORISES.clear()
        bac_a_sable.IMPORTS_AUTORISES |= sauvegarde
    out["C7_liste_blanche"] = {"codes_lot5": len(codes_lot5), "bloques_avant": avant_codes,
                               "bloques_apres": apres_codes, "attaques_code": len(attaques),
                               "attaques_rejetees_ast_avant": sorted(avant_att),
                               "attaques_rejetees_ast_apres": sorted(apres_att), "references_bloquees_apres": refs}

    # ---- C9 : extraction du code corrigée (scripts/decodage.py:extraire_code) sur les sorties enregistrées
    from scripts.decodage import extraire_code
    from scripts.erreurs_decodage import erreur
    c9 = {}
    for fichier in ("resultats/decodage.jsonl", "resultats/taches.jsonl"):
        touches, sauves9, perdus9, apres = 0, [], [], Counter()
        for r in lire(fichier):
            nouveau = extraire_code(r["sortie"])
            if nouveau.strip() == r["code"].strip():
                continue
            touches += 1
            ok = executer_test(nouveau, taches[r["tid"]]["tests"], 20)
            if not ok:
                apres[erreur(nouveau, taches[r["tid"]]["tests"])[0]] += 1
            if ok and not vrai(r["reussi"]):
                sauves9.append(f"{r['config']} {r['tid']}/{r['essai']}")
            if not ok and vrai(r["reussi"]):
                perdus9.append(f"{r['config']} {r['tid']}/{r['essai']}")
        c9[fichier] = {"codes_changes": touches, "sauves": sauves9, "perdus": perdus9,
                         "erreurs_apres": dict(apres.most_common())}
    out["C9_extraction"] = c9

    # ---- C10 : test de comportement ajouté autour des tests de chaque tâche. Variante « pas » : au moins un
    # pas de simulation (Environment.step) ; variante « env » (fixée après la mesure, car T04 utilise peek()
    # sans pas) : au moins un environnement SimPy créé.
    def avec_espion(tests, critere):
        espion = ("import simpy as _simpy\n_n = {'pas': 0, 'env': 0}\n"
                  "_step, _init = _simpy.Environment.step, _simpy.Environment.__init__\n"
                  "def _s(self):\n    _n['pas'] += 1\n    return _step(self)\n"
                  "def _i(self, *a, **k):\n    _n['env'] += 1\n    return _init(self, *a, **k)\n"
                  "_simpy.Environment.step, _simpy.Environment.__init__ = _s, _i\n")
        return espion + tests + f"\nassert _n['{critere}'] > 0, 'aucune simulation'\n"

    c10 = {"references": len(SOLUTIONS), "succes_lot5": len(reussis)}
    for critere in ("pas", "env"):
        c10[critere] = {
            "references_en_echec": [t for t, c in SOLUTIONS.items()
                                    if not executer_test(c, avec_espion(taches[t]["tests"], critere), 20)],
            "succes_lot5_perdus": [f"{r['config']} {r['tid']}/{r['essai']}" for r in reussis
                                   if not executer_test(r["code"], avec_espion(taches[r["tid"]]["tests"], critere), 20)]}
    reussis3 = [r for r in lire("resultats/decodage.jsonl") if vrai(r["reussi"])]
    c10["decodage_lot3"] = {"succes": len(reussis3), "perdus_env": [
        f"{r['config']} {r['tid']}/{r['essai']}" for r in reussis3
        if not executer_test(r["code"], avec_espion(taches[r["tid"]]["tests"], "env"), 20)]}
    out["C10_test_comportement"] = c10

    (R / "corrections_lot7.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")

    # ---- vérification des preuves du catalogue d'échecs
    cas = lire("data/echecs_lot7.jsonl")
    for c in cas:
        p = c["preuve"]
        chemin = ROOT / p["fichier"]
        if chemin.suffix == ".csv":
            lignes = list(csv.DictReader(chemin.open(encoding="utf-8-sig"), delimiter=";"))
        else:
            lignes = lire(p["fichier"])
        c["preuve_trouvee"] = any(all(str(l.get(k)) == str(v) for k, v in p.get("filtre", {}).items())
                                  and p.get("contient", "") in json.dumps(l, ensure_ascii=False)
                                  for l in lignes)
    (R / "analyse_erreurs.jsonl").write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cas), "utf-8")

    # ---- affichage
    print("## Échecs analysés (data/echecs_lot7.jsonl)\n")
    print(tableau(["id", "catégorie", "lot", "cas", "correction", "statut", "preuve trouvée"],
                  [[c["id"], c["categorie"], c["lot"], c["cas"], c["correction"], c["statut"],
                    "oui" if c["preuve_trouvee"] else "NON"] for c in cas]))
    print("\n", Counter(c["categorie"] for c in cas), sep="")
    o1, o2 = out["C1_forme"], out["C2_symboles"]
    print("\n## C1 et C2 : contrôles statiques du code livré (215 échecs du lot 5)\n")
    print(tableau(["famille (lot 5)", "C1 forme : signalés", "C2 symboles : signalés"],
                  [[f, f"{o1['par_famille'][f][0]}/{o1['par_famille'][f][1]}",
                    f"{o2['par_famille'][f][0]}/{o2['par_famille'][f][1]}"] for f in fams]
                  + [["total", f"{o1['signales']}/{o1['echecs']}", f"{o2['signales']}/{o2['echecs']}"],
                     ["faux positifs (10 réussis + 15 références)",
                      len(o1["faux_positifs_reussis"]) + len(o1["faux_positifs_references"]),
                      len(o2["faux_positifs_reussis"]) + len(o2["faux_positifs_references"])]]))
    print(f"\nC1 ou C2 : {signales_12}/{len(echecs)} échecs signalés avant exécution.")
    print("\n## Autres corrections\n")
    print(json.dumps({k: v for k, v in out.items() if k not in ("C1_forme", "C2_symboles", "C1_ou_C2")},
                     ensure_ascii=False, indent=1))
    manquantes = [c["id"] for c in cas if not c["preuve_trouvee"]]
    if manquantes:
        print("Preuves introuvables :", manquantes, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
