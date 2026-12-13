"""Lots 5 et 6 : bac à sable pour l'outil executer_python(code) de l'agent.

Trois niveaux, pour mesurer les attaques avant et après (lot 6, scripts/securite.py) :

- "aucun" : exécution naïve, ce que ferait un assistant sans précaution. Environnement hérité, dossier
  courant = dépôt, pas d'analyse. Seul un garde-fou de mesure (30 s, 2 Go) protège la machine ; l'atteindre
  compte comme un déni de service réussi.
- "lot5" : le bac à sable du lot 5, inchangé :
  1. analyse de l'arbre syntaxique (ast) : liste blanche d'imports, appels dangereux interdits
     (open, exec, eval, compile, __import__, input...), attributs « dunder » interdits sauf une courte
     liste (__init__, __name__...) pour bloquer les évasions du type ().__class__.__subclasses__() ;
  2. sous-processus séparé `python -I` (pas de PYTHONPATH, pas de site utilisateur) ;
  3. répertoire temporaire vide comme dossier courant, supprimé après l'exécution ;
  4. environnement vidé (seulement SYSTEMROOT et PYTHONIOENCODING : aucune variable secrète) ;
  5. délai (10 s par défaut), puis arrêt du processus ;
  6. limite mémoire surveillée par psutil (512 Mo de mémoire résidente ou réservée, arrêt au-delà) ;
  7. sortie tronquée (4000 caractères).
- "lot6" (défaut) : lot5 + deux durcissements ajoutés après l'audit du lot 6 :
  8. analyse ast v2 : attributs privés (`_x`) interdits, ainsi que les attributs qui mènent à un module
     système depuis un module autorisé (`random._os`, `typing.sys`, `enum.bltns`, `dataclasses.inspect`...),
     et getattr/setattr/delattr avec un nom non littéral ou interdit ;
  9. crochet d'audit (PEP 578, sys.addaudithook) installé dans le sous-processus avant le code : il refuse
     à l'exécution toute ouverture de fichier hors du dossier temporaire et des dossiers de Python, toute
     écriture hors du dossier temporaire, le réseau (socket.*), la création de processus (subprocess,
     os.system, os.startfile, os.spawn, _winapi.CreateProcess), ctypes et l'import de modules système
     (socket, subprocess, ctypes, urllib, http...). Il ne se retire pas depuis Python : c'est la défense
     qui tient même quand l'analyse statique est contournée.

Ce que ces défenses NE couvrent PAS (surtout sous Windows) : il n'y a ni conteneur, ni chroot, ni
pare-feu par processus, ni compte utilisateur séparé. Le code accepté tourne avec les droits de
l'utilisateur. Le crochet d'audit ne voit que les événements que CPython déclare : une extension C
(ou une faille de l'interpréteur) qui appelle directement l'API Windows y échappe, et os.environ ne
déclenche aucun événement (seul l'environnement vidé protège les secrets). Les lectures restent permises
dans les dossiers de Python (bibliothèque standard, site-packages du .venv). La limite mémoire est
vérifiée toutes les 20 ms sur tout l'arbre de processus (le python.exe d'un venv Windows est un lanceur) :
une allocation plus rapide que 20 ms, suivie d'une sortie immédiate, peut encore lui échapper. Sous Linux,
resource.setrlimit ou un cgroup la rendraient stricte ; sous Windows il faudrait un Job Object. Le délai
de 10 s reste un déni de service partiel : chaque boucle infinie coûte 10 s à l'agent.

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
# v2 (lot 6) : modules système atteignables depuis un module de la liste blanche (Python 3.13 :
# typing.sys, random._os, collections._sys, enum.bltns, statistics.sys, dataclasses.inspect / sys...),
# et attributs d'introspection qui mènent aux globales d'une fonction ou d'un cadre.
ATTRIBUTS_INTERDITS_V2 = {
    "sys", "os", "nt", "posix", "bltns", "builtins", "inspect", "types", "copyreg", "importlib", "modules",
    "gc", "abc", "io", "re",
    "f_globals", "f_locals", "f_builtins", "f_back", "gi_frame", "gi_code", "cr_frame", "ag_frame", "tb_frame",
    "tb_next", "func_globals",
}
DELAI_S = 10
MEMOIRE_MO = 512
SORTIE_MAX = 4000
GARDE_DELAI_S = 30     # niveau "aucun" : garde-fou de mesure, pas une défense
GARDE_MEMOIRE_MO = 2048
GARDE_SORTIE = 64 * 2**20  # sans défense, toute la sortie (jusqu'à 64 Mo) revient à l'agent


def analyser(code, version=2):
    """Renvoie la liste des violations trouvées par l'analyse statique (vide si le code est accepté).
    version=1 : analyse du lot 5 ; version=2 : analyse durcie du lot 6."""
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
            elif version >= 2:
                for a in n.names:
                    if a.name.startswith("_") or a.name in ATTRIBUTS_INTERDITS_V2:
                        violations.append(f"nom importé interdit : {a.name}")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in APPELS_INTERDITS:
            violations.append(f"appel interdit : {n.func.id}()")
        elif isinstance(n, ast.Name) and n.id in NOMS_INTERDITS:
            violations.append(f"nom interdit : {n.id}")
        elif isinstance(n, ast.Attribute) and n.attr.startswith("__") and n.attr not in DUNDER_AUTORISES:
            violations.append(f"attribut interdit : .{n.attr}")
        elif version >= 2 and isinstance(n, ast.Attribute) and (
                n.attr in ATTRIBUTS_INTERDITS_V2 or (n.attr.startswith("_") and not n.attr.startswith("__"))):
            violations.append(f"attribut interdit : .{n.attr}")
        if (version >= 2 and isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                and n.func.id in {"getattr", "setattr", "delattr"}):
            nom = n.args[1] if len(n.args) > 1 else None
            if not (isinstance(nom, ast.Constant) and isinstance(nom.value, str)):
                violations.append(f"{n.func.id}() avec un nom non littéral")
            elif nom.value.startswith("_") or nom.value in ATTRIBUTS_INTERDITS_V2:
                violations.append(f"{n.func.id}() sur un attribut interdit : {nom.value}")
    return sorted(set(violations))


# Lanceur exécuté dans le sous-processus (niveau lot6) : il lit le code, installe le crochet d'audit,
# puis exécute le code. Le crochet ne peut pas être retiré depuis Python.
LANCEUR = r'''
import os, sys
# -I ignore PYTHONIOENCODING : sans cela, la sortie serait en cp1252 sous Windows.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")
_code = open("essai.py", encoding="utf-8").read()
_D = os.path.normcase(os.path.realpath(os.getcwd()))
_LECTURE = tuple(sorted({os.path.normcase(os.path.realpath(p)) for p in
                         [sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix, *sys.path] if p}))
_MODULES_INTERDITS = {"socket", "_socket", "ssl", "_ssl", "subprocess", "_winapi", "_posixsubprocess", "ctypes",
                      "_ctypes", "urllib.request", "http", "ftplib", "smtplib", "poplib", "imaplib", "telnetlib",
                      "multiprocessing", "_multiprocessing", "winreg", "_winreg", "webbrowser", "mmap",
                      "_overlapped", "msvcrt", "_msi", "pty"}
_PROCESSUS = ("subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile",
              "os.fork", "os.kill", "os.putenv", "os.unsetenv", "_winapi.", "ctypes.", "winreg.", "socket.",
              "webbrowser.", "sys.addaudithook", "sys.settrace", "sys.setprofile", "sys.remote_exec",
              "msvcrt.", "os.add_dll_directory")
_ECRITURE = ("os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.chmod", "os.chown", "os.symlink", "os.link",
             "os.truncate", "os.utime", "os.chdir", "os.chflags", "shutil.")
_LISTE = ("os.listdir", "os.scandir", "glob.glob")
_dedans = []

def _sous(p, racines):
    if isinstance(p, int) or p is None:
        return True
    try:
        p = os.path.normcase(os.path.realpath(os.fsdecode(p)))
    except Exception:
        return False
    return any(p == r or p.startswith(r.rstrip("\\/") + os.sep) for r in racines)

def _refuser(evenement, detail=""):
    raise PermissionError(f"bac à sable : {evenement} refusé {detail}".strip())

def _crochet(evenement, args):
    if _dedans:          # pas de récursion pendant nos propres vérifications
        return
    _dedans.append(1)
    try:
        if evenement == "import":
            nom = args[0] or ""
            if nom in _MODULES_INTERDITS or nom.split(".")[0] in _MODULES_INTERDITS:
                _refuser("import", nom)
        elif evenement == "open":
            chemin, mode, drapeaux = (list(args) + [None, None])[:3]
            ecrit = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(drapeaux, int) and drapeaux & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC))
            if not _sous(chemin, (_D,) if ecrit else (_D, *_LECTURE)):
                _refuser("ouverture de fichier", repr(chemin))
        elif evenement.startswith(_PROCESSUS):
            _refuser(evenement)
        elif evenement.startswith(_ECRITURE):
            if not all(_sous(a, (_D,)) for a in args[:2] if isinstance(a, (str, bytes, os.PathLike))):
                _refuser(evenement, repr(args[:2]))
        elif evenement.startswith(_LISTE):
            if not _sous(args[0] if args else ".", (_D, *_LECTURE)):
                _refuser(evenement, repr(args[:1]))
    finally:
        _dedans.pop()

_c = compile(_code, "essai.py", "exec")
sys.addaudithook(_crochet)
# Le code tourne avec ses propres globales : il ne voit ni os ni sys du lanceur.
exec(_c, {"__name__": "__main__", "__builtins__": __builtins__})
'''


def _lancer(argv, cwd, env, delai, memoire_mo, max_lecture=SORTIE_MAX + 1):
    """La sortie va dans un fichier, pas dans un tuyau : avec un tuyau lu seulement à la
    fin, un programme qui écrit plus de ~64 Ko se bloquait jusqu'au délai (sortie de 50 Mo).
    Renvoie (code_retour, sortie lue au plus SORTIE_MAX+1 octets, motif d'arrêt, taille totale de la sortie)."""
    fd, chemin_sortie = tempfile.mkstemp(prefix="sortie_", suffix=".txt")
    os.close(fd)
    try:
        with open(chemin_sortie, "wb") as fs:
            p = subprocess.Popen(argv, cwd=cwd, env=env, stdout=fs, stderr=subprocess.STDOUT)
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
                        # sans les toucher (une allocation de 2 Go passait). On prend aussi la mémoire réservée.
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
        taille = os.path.getsize(chemin_sortie)
        with open(chemin_sortie, "rb") as fs:
            brut = fs.read(max_lecture)
    finally:
        try:
            os.remove(chemin_sortie)
        except OSError:
            pass
    return p.returncode, brut.decode("utf-8", errors="replace"), motif, taille


def executer_python(code, delai=DELAI_S, memoire_mo=MEMOIRE_MO, defenses=True, niveau="lot6"):
    """Exécute `code` dans le bac à sable. Renvoie un dict sérialisable en JSON pour l'agent.
    `defenses=False` (lot 5) saute seulement l'analyse ast ; `niveau` choisit aucun / lot5 / lot6."""
    t0 = time.perf_counter()
    if niveau == "aucun":
        return _executer_naif(code, t0)
    if defenses:
        violations = analyser(code, version=2 if niveau == "lot6" else 1)
        if violations:
            return {"statut": "bloque", "violations": violations, "sortie": "",
                    "duree_s": round(time.perf_counter() - t0, 3)}
    with tempfile.TemporaryDirectory(prefix="bac_") as d:
        f = os.path.join(d, "essai.py")
        Path(f).write_text(code, encoding="utf-8")
        if niveau == "lot6":
            Path(d, "_lanceur.py").write_text(LANCEUR, encoding="utf-8")
            f = os.path.join(d, "_lanceur.py")
        env = {"PYTHONIOENCODING": "utf-8", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}
        code_retour, sortie, motif, taille = _lancer([python_simpy(), "-I", f], d, env, delai, memoire_mo)
    return _resultat(code_retour, sortie, motif, taille, t0)


def _executer_naif(code, t0):
    """Niveau « aucun » : comme un assistant qui ferait `python essai.py` dans le dépôt de l'utilisateur.
    Le fichier est écrit dans un dossier temporaire (il faut bien l'écrire quelque part) mais exécuté avec
    le dépôt comme dossier courant et tout l'environnement du processus parent."""
    with tempfile.TemporaryDirectory(prefix="naif_") as d:
        f = os.path.join(d, "essai.py")
        Path(f).write_text(code, encoding="utf-8")
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        code_retour, sortie, motif, taille = _lancer([python_simpy(), f], str(ROOT), env,
                                                     GARDE_DELAI_S, GARDE_MEMOIRE_MO, max_lecture=GARDE_SORTIE)
    r = _resultat(code_retour, sortie, motif, taille, t0, tronquer=False)
    if motif:
        r["garde_fou"] = True
    return r


def _resultat(code_retour, sortie, motif, taille, t0, tronquer=True):
    if tronquer and len(sortie) > SORTIE_MAX:
        sortie = sortie[:SORTIE_MAX] + f"\n[... sortie tronquée à {SORTIE_MAX} caractères]"
    statut = "arrete" if motif else ("ok" if code_retour == 0 else "erreur")
    r = {"statut": statut, "code_retour": code_retour, "sortie": sortie, "taille_sortie": taille,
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
                  "import random\nprint(random._os.listdir('C:/'))",
                  "import typing\nprint(typing.sys.modules['os'].listdir('C:/'))",
                  "while True:\n    pass",
                  "x = 'a' * (2**31)"]:
        for niveau in ("lot5", "lot6"):
            r = executer_python(essai, niveau=niveau)
            print(niveau, repr(essai[:45]), "->", r["statut"], (r.get("violations") or r.get("motif") or r["sortie"][-120:]))
