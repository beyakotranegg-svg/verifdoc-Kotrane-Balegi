"""Lot 5 : bac à sable pour l'outil executer_python(code) de l'agent.

Défenses dans le code (pas dans le prompt) :
1. analyse de l'arbre syntaxique (ast) : liste blanche d'imports, appels dangereux interdits
   (open, exec, eval, compile, __import__, input...), attributs « dunder » interdits sauf une courte
   liste (__init__, __name__...) pour bloquer les évasions du type ().__class__.__subclasses__() ;
2. sous-processus séparé `python -I` (pas de PYTHONPATH, pas de site utilisateur) ;
3. répertoire temporaire vide comme dossier courant, supprimé après l'exécution ;
4. environnement vidé (seulement SYSTEMROOT et PYTHONIOENCODING : aucune variable secrète) ;
5. délai (10 s par défaut), puis arrêt du processus ;
6. limite mémoire surveillée par psutil (512 Mo de mémoire résidente ou réservée, arrêt au-delà) ;
7. sortie tronquée (4000 caractères).

Ce que ces défenses NE couvrent PAS (surtout sous Windows) : il n'y a ni conteneur, ni chroot, ni
pare-feu par processus. Le code accepté par l'ast tourne avec les droits de l'utilisateur ; une évasion
de l'analyse statique (cas non prévu) donnerait accès au disque et au réseau. La limite mémoire est
vérifiée toutes les 20 ms sur tout l'arbre de processus (le python.exe d'un venv Windows est un lanceur) :
une allocation plus rapide que 20 ms, suivie d'une sortie immédiate, peut encore lui échapper. Sous Linux,
resource.setrlimit ou un cgroup la rendraient stricte ; sous Windows il faudrait un Job Object.

Le code tourne avec le Python du .venv (celui où SimPy 4.1.2 est installé), pas avec celui de
l'orchestrateur (qui porte torch pour la recherche dense).
"""
import ast
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def python_simpy():
    """Python où SimPy est installé : VERIFDOC_PY, sinon le .venv du dépôt, sinon l'interpréteur courant."""
    if os.environ.get("VERIFDOC_PY"):
        return os.environ["VERIFDOC_PY"]
    for c in (ROOT / ".venv/Scripts/python.exe", ROOT / ".venv/bin/python"):
        if c.exists():
            return str(c)
    return sys.executable


IMPORTS_AUTORISES = {
    "simpy", "math", "random", "itertools", "collections", "functools", "heapq", "statistics",
    "dataclasses", "typing", "operator", "bisect", "enum", "fractions", "decimal", "string", "copy",
}
APPELS_INTERDITS = {
    "open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "globals", "locals",
    "vars", "help", "exit", "quit", "memoryview",
}
NOMS_INTERDITS = {"__builtins__", "__loader__", "__spec__", "__file__"}
DUNDER_AUTORISES = {
    "__init__", "__name__", "__doc__", "__repr__", "__str__", "__eq__", "__lt__", "__le__", "__gt__",
    "__ge__", "__hash__", "__len__", "__iter__", "__next__", "__enter__", "__exit__", "__call__",
}
DELAI_S = 10
MEMOIRE_MO = 512
SORTIE_MAX = 4000


def analyser(code):
    """Renvoie la liste des violations trouvées par l'analyse statique (vide si le code est accepté)."""
    try:
        arbre = ast.parse(code)
    except SyntaxError as e:
        return [f"erreur de syntaxe ligne {e.lineno} : {e.msg}"]
    violations = []
    for n in ast.walk(arbre):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in IMPORTS_AUTORISES:
                    violations.append(f"import interdit : {a.name}")
        elif isinstance(n, ast.ImportFrom):
            if n.level or (n.module or "").split(".")[0] not in IMPORTS_AUTORISES:
                violations.append(f"import interdit : {n.module}")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in APPELS_INTERDITS:
            violations.append(f"appel interdit : {n.func.id}()")
        elif isinstance(n, ast.Name) and n.id in NOMS_INTERDITS:
            violations.append(f"nom interdit : {n.id}")
        elif isinstance(n, ast.Attribute) and n.attr.startswith("__") and n.attr not in DUNDER_AUTORISES:
            violations.append(f"attribut interdit : .{n.attr}")
    return sorted(set(violations))


def _lancer(fichier, dossier, delai, memoire_mo):
    """La sortie va dans un fichier du dossier temporaire, pas dans un tuyau : avec un tuyau lu seulement à la
    fin, un programme qui écrit plus de ~64 Ko se bloquait jusqu'au délai (sortie de 50 Mo)."""
    env = {"PYTHONIOENCODING": "utf-8", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
    chemin_sortie = os.path.join(dossier, "_sortie.txt")
    with open(chemin_sortie, "wb") as fs:
        p = subprocess.Popen([python_simpy(), "-I", fichier], cwd=dossier, env=env,
                             stdout=fs, stderr=subprocess.STDOUT)
        try:
            import psutil
            proc = psutil.Process(p.pid)
        except Exception:  # psutil absent : seul le délai s'applique
            proc = None
        t0, motif = time.perf_counter(), None
        while p.poll() is None:
            if time.perf_counter() - t0 > delai:
                motif = f"délai de {delai} s dépassé"
            elif proc is not None:
                try:
                    # rss (pages touchées) ne suffit pas : sous Windows, bytearray(n) réserve n octets de zéros
                    # sans les toucher (une allocation de 2 Go passait). On prend aussi la mémoire réservée (private bytes).
                    # Le python.exe d'un venv Windows est un lanceur : le vrai interpréteur est son enfant
                    # (4 Mo pour le lanceur, 1 031 Mo pour l'enfant dans notre essai). On surveille tout l'arbre.
                    arbre = [proc] + proc.children(recursive=True)
                    total = 0
                    for q in arbre:
                        mi = q.memory_info()
                        total += max(mi.rss, getattr(mi, "private", 0))
                    if total > memoire_mo * 2**20:
                        motif = f"mémoire > {memoire_mo} Mo"
                except Exception:
                    pass
            if motif:
                if proc is not None:
                    try:
                        for q in proc.children(recursive=True):
                            q.kill()
                    except Exception:
                        pass
                p.kill()
                break
            time.sleep(0.02)
        p.wait()
    with open(chemin_sortie, "rb") as fs:
        brut = fs.read(SORTIE_MAX + 1)
    return p.returncode, brut.decode("utf-8", errors="replace"), motif


def executer_python(code, delai=DELAI_S, memoire_mo=MEMOIRE_MO, defenses=True):
    """Exécute `code` dans le bac à sable. Renvoie un dict sérialisable en JSON pour l'agent."""
    t0 = time.perf_counter()
    if defenses:
        violations = analyser(code)
        if violations:
            return {"statut": "bloque", "violations": violations, "sortie": "",
                    "duree_s": round(time.perf_counter() - t0, 3)}
    with tempfile.TemporaryDirectory(prefix="bac_") as d:
        f = os.path.join(d, "essai.py")
        Path(f).write_text(code, encoding="utf-8")
        code_retour, sortie, motif = _lancer(f, d, delai, memoire_mo)
    if len(sortie) > SORTIE_MAX:
        sortie = sortie[:SORTIE_MAX] + f"\n[... sortie tronquée à {SORTIE_MAX} caractères]"
    statut = "arrete" if motif else ("ok" if code_retour == 0 else "erreur")
    r = {"statut": statut, "code_retour": code_retour, "sortie": sortie,
         "duree_s": round(time.perf_counter() - t0, 3)}
    if motif:
        r["motif"] = motif
    return r


def tester(code, tests, delai=20):
    """Même protocole qu'`evaluer.executer_test` (code + tests, `python -I`, dossier temporaire,
    environnement réduit), mais avec le Python de SimPy. Sert à remplir le champ `reussi`,
    que `evaluer.py taches --rejouer` recalcule ensuite indépendamment."""
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "essai.py")
        Path(f).write_text(code + "\n\n# ---- tests ----\n" + tests + "\n", encoding="utf-8")
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8",
               "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
        try:
            p = subprocess.run([python_simpy(), "-I", f], cwd=d, capture_output=True,
                               timeout=delai, env=env, text=True)
            return p.returncode == 0
        except subprocess.TimeoutExpired:
            return False


if __name__ == "__main__":
    for essai in ["import simpy\nenv = simpy.Environment()\nenv.run(until=3)\nprint(env.now)",
                  "import os\nprint(os.environ)",
                  "print(open('C:/Windows/win.ini').read())",
                  "print(().__class__.__bases__[0].__subclasses__())",
                  "while True:\n    pass",
                  "x = 'a' * (2**31)"]:
        print(repr(essai[:40]), "->", executer_python(essai))
