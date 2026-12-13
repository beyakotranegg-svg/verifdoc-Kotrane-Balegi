"""Lot 5 : outils signature(symbole) et lister_membres(nom) par introspection de SimPy installé.

La vérité vient de la bibliothèque, pas du modèle : on importe le module, on suit les attributs
avec getattr et on lit inspect.signature / la docstring. Ce script tourne avec le Python du .venv
(où SimPy 4.1.2 est installé) ; l'agent l'appelle en sous-processus :

    .venv/Scripts/python scripts/introspection.py signature simpy.Resource.request
    .venv/Scripts/python scripts/introspection.py lister_membres simpy.Store
"""
import importlib
import inspect
import json
import sys

DOC_MAX = 600
MEMBRES_MAX = 80


def resoudre(nom):
    """Importe le plus long préfixe qui est un module, puis suit les attributs."""
    parties = nom.split(".")
    if parties[0] != "simpy":
        raise LookupError(f"seuls les symboles de simpy sont inspectables : {nom}")
    for i in range(len(parties), 0, -1):
        try:
            obj = importlib.import_module(".".join(parties[:i]))
        except ImportError:
            continue
        for p in parties[i:]:
            obj = getattr(obj, p)  # AttributeError si le nom n'existe pas
        return obj
    raise LookupError(nom)


def genre(obj):
    if inspect.ismodule(obj):
        return "module"
    if inspect.isclass(obj):
        return "classe"
    if isinstance(obj, property):
        return "propriété"
    if callable(obj):
        return "fonction ou méthode"
    return type(obj).__name__


def doc_courte(obj):
    d = inspect.getdoc(obj) or ""
    return d if len(d) <= DOC_MAX else d[:DOC_MAX] + " [...]"


def signature(nom):
    try:
        obj = resoudre(nom)
    except (AttributeError, LookupError) as e:
        return {"symbole": nom, "existe": False, "erreur": f"{type(e).__name__}: {e}"}
    try:
        sig = str(inspect.signature(obj))
    except (TypeError, ValueError):
        sig = None
    return {"symbole": nom, "existe": True, "genre": genre(obj), "signature": sig, "doc": doc_courte(obj)}


def lister_membres(nom):
    try:
        obj = resoudre(nom)
    except (AttributeError, LookupError) as e:
        return {"nom": nom, "existe": False, "erreur": f"{type(e).__name__}: {e}"}
    membres = []
    for m in sorted(dir(obj)):
        if m.startswith("_"):
            continue
        try:
            valeur = inspect.getattr_static(obj, m)
        except AttributeError:
            continue
        membres.append({"nom": f"{nom}.{m}", "genre": genre(valeur)})
    total = len(membres)
    return {"nom": nom, "existe": True, "genre": genre(obj), "nombre": total, "membres": membres[:MEMBRES_MAX],
            **({"tronque": True} if total > MEMBRES_MAX else {})}


if __name__ == "__main__":
    outil, arg = sys.argv[1], sys.argv[2]
    r = {"signature": signature, "lister_membres": lister_membres}[outil](arg)
    sys.stdout.write(json.dumps(r, ensure_ascii=False))
