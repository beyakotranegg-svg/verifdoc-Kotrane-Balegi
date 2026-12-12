"""Lot 1 / lot 3 : génère les données LoRA (format `messages`) à partir du corpus SimPy.

Usage (depuis la racine, venv activé) :
    python scripts/generer_lora.py

Produit data/lora/train.jsonl et data/lora/test.jsonl. La réponse de l'assistant est
toujours un objet JSON {reponse, symboles, code}. Les faits viennent du corpus
(data/corpus/simpy.jsonl) et de l'introspection de SimPy installé, jamais d'un modèle :
- signature et rôle de chaque symbole documenté ;
- nature (méthode ou propriété) vérifiée par inspect ;
- refus pour des noms plausibles mais absents (absence vérifiée par getattr) ;
- exemples de code écrits à la main, exécutés ici dans un sous-processus : un exemple
  qui échoue arrête le script.
Chaque exemple porte `relu: false` ; la relecture humaine (30 au moins) passe ce champ
à true et renseigne `relu_par`.
"""
import inspect
import json
import random
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
from evaluer import symbole_existe  # noqa: E402

GRAINE = 42
N_TEST = 30
SYSTEME = ("Tu es VérifDoc, un assistant pour la bibliothèque Python SimPy 4.1.2. "
           "Réponds en français, uniquement par un objet JSON avec les clés "
           "\"reponse\" (texte), \"symboles\" (liste des noms complets SimPy utilisés) "
           "et \"code\" (code Python, ou chaîne vide). Si un symbole n'existe pas, dis-le.")


def resoudre(nom):
    parties = nom.split(".")
    obj = __import__(parties[0])
    for p in parties[1:]:
        obj = getattr(obj, p)
    return obj


def nettoyer_rst(texte):
    texte = re.sub(r":\w+:`~?([^`]+)`", r"`\1`", texte)
    texte = texte.replace("``", "`")
    texte = re.sub(r"(?<!\w)\*([^*\s][^*]*)\*(?!\w)", r"\1", texte)
    return " ".join(texte.split())


def premiere_phrase(doc):
    bloc = doc.strip().split("\n\n")[0]
    bloc = nettoyer_rst(bloc)
    m = re.match(r"(.+?\.)(\s|$)", bloc)
    return (m.group(1) if m else bloc).strip()


def sortie(reponse, symboles, code=""):
    return json.dumps({"reponse": reponse, "symboles": symboles, "code": code}, ensure_ascii=False)


def exemple(id_, type_, symbole, question, reponse_json):
    return {"id": id_, "type": type_, "symbole": symbole,
            "messages": [{"role": "system", "content": SYSTEME},
                         {"role": "user", "content": question},
                         {"role": "assistant", "content": reponse_json}],
            "origine": "genere_corpus", "relu": False, "relu_par": ""}


def court(nom):
    return nom[len("simpy."):] if nom.startswith("simpy.") else nom


# --------------------------------------------------------------- à partir du corpus
def depuis_corpus(entrees):
    ex = []
    for e in entrees:
        nom, typ, doc, sig = e["id"], e["type"], e["doc"], e["signature"]
        if typ == "module" or not doc.strip() or not symbole_existe(nom):
            continue
        phrase = premiere_phrase(doc)
        if len(phrase) < 15:
            continue
        ex.append(exemple(f"role-{nom}", "role", nom, f"À quoi sert `{court(nom)}` dans SimPy ?",
                          sortie(f"D'après la documentation de `{nom}` : « {phrase} »", [nom])))
        if sig and typ in ("methode", "fonction", "classe") and "<function" not in sig:
            sig_propre = re.sub(r"\(self,?\s*", "(", sig).replace("'", "")
            ex.append(exemple(f"sig-{nom}", "signature", nom,
                              f"Quelle est la signature de `{court(nom)}` ?",
                              sortie(f"`{nom}` a pour signature `{court(nom).split('.')[-1]}{sig_propre}`.", [nom])))
            params = [p for p in inspect.signature(resoudre(nom)).parameters.values()
                      if p.name not in ("self", "cls")]
            avec_defaut = [p for p in params if p.default is not inspect.Parameter.empty
                           and "<function" not in repr(p.default)]
            if avec_defaut:
                p = avec_defaut[0]
                ex.append(exemple(f"defaut-{nom}-{p.name}", "defaut", nom,
                                  f"Quelle est la valeur par défaut du paramètre `{p.name}` de `{court(nom)}` ?",
                                  sortie(f"Par défaut, `{p.name}` vaut `{p.default!r}` dans `{nom}`.", [nom])))
        if typ in ("methode", "propriete"):
            parent, attr = nom.rsplit(".", 1)
            brut = inspect.getattr_static(resoudre(parent), attr)
            est_prop = isinstance(brut, property)
            nature = "une propriété (on y accède sans parenthèses)" if est_prop else "une méthode (on l'appelle avec des parenthèses)"
            ex.append(exemple(f"nature-{nom}", "nature", nom,
                              f"`{court(nom)}` est-elle une méthode ou une propriété ?",
                              sortie(f"`{nom}` est {nature}.", [nom])))
    return ex


# ------------------------------------------------------------ noms inventés plausibles
INVENTES = [
    "simpy.Environment.sleep", "simpy.Environment.wait", "simpy.Environment.stop",
    "simpy.Environment.reset", "simpy.Environment.run_until", "simpy.Environment.schedule_at",
    "simpy.Environment.clock", "simpy.Resource.acquire", "simpy.Resource.utilization",
    "simpy.Resource.queue_length", "simpy.Store.peek", "simpy.Store.size", "simpy.Store.clear",
    "simpy.Container.fill", "simpy.Container.empty", "simpy.Container.available",
    "simpy.Process.kill", "simpy.Process.cancel", "simpy.Process.join", "simpy.Event.cancel",
    "simpy.Event.wait", "simpy.Timeout.remaining", "simpy.Interrupt.reason",
    "simpy.PriorityResource.set_priority", "simpy.FilterStore.find", "simpy.Semaphore",
    "simpy.Queue", "simpy.Timer", "simpy.Simulation", "simpy.Barrier", "simpy.util.wait_until",
    "simpy.util.repeat_every",
]
FORMULES_INEXISTANT = [
    "Comment utiliser `{c}` dans SimPy ?",
    "Quels paramètres prend `{c}` ?",
    "Donne un exemple avec `{c}`.",
]


def inexistants():
    ex = []
    for i, nom in enumerate(INVENTES):
        if symbole_existe(nom):
            raise SystemExit(f"{nom} existe dans SimPy : à retirer de INVENTES")
        q = FORMULES_INEXISTANT[i % len(FORMULES_INEXISTANT)].format(c=court(nom))
        ex.append(exemple(f"inexistant-{nom}", "inexistant", nom, q,
                          sortie(f"`{nom}` n'existe pas dans SimPy 4.1.2 : la documentation ne le "
                                 "mentionne pas et il est absent de la bibliothèque installée.", [])))
    return ex


# ------------------------------------------------------------- code écrit et exécuté
CODES = [
    ("simpy.Environment.timeout", ["simpy.Environment", "simpy.Environment.timeout", "simpy.Environment.process", "simpy.Environment.run"],
     "Attendre 5 unités de temps puis afficher la date.",
     "import simpy\n\ndef p(env):\n    yield env.timeout(5)\n    print(env.now)\n\nenv = simpy.Environment()\nenv.process(p(env))\nenv.run()\n", "5"),
    ("simpy.Environment.run", ["simpy.Environment", "simpy.Environment.run", "simpy.Environment.timeout", "simpy.Environment.process"],
     "Arrêter une simulation à t=10 alors qu'un processus tourne sans fin.",
     "import simpy\n\ndef horloge(env):\n    while True:\n        yield env.timeout(3)\n\nenv = simpy.Environment()\nenv.process(horloge(env))\nenv.run(until=10)\nprint(env.now)\n", "10"),
    ("simpy.Resource.request", ["simpy.Resource", "simpy.Resource.request", "simpy.Environment.timeout", "simpy.Environment.process"],
     "Deux clients partagent un guichet de capacité 1 ; afficher leurs dates de début.",
     "import simpy\n\ndef client(env, nom, guichet):\n    with guichet.request() as req:\n        yield req\n        print(nom, env.now)\n        yield env.timeout(2)\n\nenv = simpy.Environment()\nguichet = simpy.Resource(env, capacity=1)\nfor nom in ('a', 'b'):\n    env.process(client(env, nom, guichet))\nenv.run()\n", "a 0\nb 2"),
    ("simpy.Store.get", ["simpy.Store", "simpy.Store.put", "simpy.Store.get", "simpy.Environment.process"],
     "Un producteur dépose un objet dans un Store et un consommateur le récupère.",
     "import simpy\n\ndef producteur(env, s):\n    yield env.timeout(1)\n    yield s.put('colis')\n\ndef consommateur(env, s):\n    objet = yield s.get()\n    print(objet, env.now)\n\nenv = simpy.Environment()\ns = simpy.Store(env)\nenv.process(producteur(env, s))\nenv.process(consommateur(env, s))\nenv.run()\n", "colis 1"),
    ("simpy.Container.get", ["simpy.Container", "simpy.Container.get", "simpy.Container.level", "simpy.Environment.process"],
     "Retirer 3 unités d'une cuve de 10 initialement pleine à moitié et afficher le niveau.",
     "import simpy\n\ndef retrait(env, cuve):\n    yield cuve.get(3)\n    print(cuve.level)\n\nenv = simpy.Environment()\ncuve = simpy.Container(env, capacity=10, init=5)\nenv.process(retrait(env, cuve))\nenv.run()\n", "2"),
    ("simpy.Container.put", ["simpy.Container", "simpy.Container.put", "simpy.Container.level", "simpy.Environment.process"],
     "Ajouter 4 unités dans un Container vide et afficher son niveau.",
     "import simpy\n\ndef remplir(env, c):\n    yield c.put(4)\n    print(c.level)\n\nenv = simpy.Environment()\nc = simpy.Container(env, capacity=10)\nenv.process(remplir(env, c))\nenv.run()\n", "4"),
    ("simpy.Process.interrupt", ["simpy.Process.interrupt", "simpy.Interrupt", "simpy.Environment.process", "simpy.Environment.timeout"],
     "Interrompre un processus à t=3 et afficher la cause.",
     "import simpy\n\ndef travail(env):\n    try:\n        yield env.timeout(10)\n    except simpy.Interrupt as i:\n        print(env.now, i.cause)\n\ndef chef(env, p):\n    yield env.timeout(3)\n    p.interrupt('panne')\n\nenv = simpy.Environment()\np = env.process(travail(env))\nenv.process(chef(env, p))\nenv.run()\n", "3 panne"),
    ("simpy.Environment.all_of", ["simpy.Environment.all_of", "simpy.Environment.timeout", "simpy.Environment.process"],
     "Attendre que deux délais (2 et 5) soient tous les deux écoulés.",
     "import simpy\n\ndef p(env):\n    yield env.all_of([env.timeout(2), env.timeout(5)])\n    print(env.now)\n\nenv = simpy.Environment()\nenv.process(p(env))\nenv.run()\n", "5"),
    ("simpy.Environment.any_of", ["simpy.Environment.any_of", "simpy.Environment.timeout", "simpy.Environment.process"],
     "Attendre le premier de deux délais (2 et 5).",
     "import simpy\n\ndef p(env):\n    yield env.any_of([env.timeout(2), env.timeout(5)])\n    print(env.now)\n\nenv = simpy.Environment()\nenv.process(p(env))\nenv.run()\n", "2"),
    ("simpy.Event.succeed", ["simpy.Environment.event", "simpy.Event.succeed", "simpy.Environment.process"],
     "Déclencher à la main un événement avec une valeur et la récupérer dans un processus.",
     "import simpy\n\ndef attente(env, ev):\n    valeur = yield ev\n    print(valeur, env.now)\n\ndef signal(env, ev):\n    yield env.timeout(4)\n    ev.succeed('ok')\n\nenv = simpy.Environment()\nev = env.event()\nenv.process(attente(env, ev))\nenv.process(signal(env, ev))\nenv.run()\n", "ok 4"),
    ("simpy.Event.fail", ["simpy.Environment.event", "simpy.Event.fail", "simpy.Environment.process"],
     "Faire échouer un événement et rattraper l'exception dans le processus qui l'attend.",
     "import simpy\n\ndef attente(env, ev):\n    try:\n        yield ev\n    except ValueError as e:\n        print('erreur', e)\n\nenv = simpy.Environment()\nev = env.event()\nenv.process(attente(env, ev))\nev.fail(ValueError('capteur'))\nenv.run()\n", "erreur capteur"),
    ("simpy.PriorityResource.request", ["simpy.PriorityResource", "simpy.PriorityResource.request", "simpy.Environment.process", "simpy.Environment.timeout"],
     "Servir en premier le client de plus petite priorité sur un guichet déjà occupé.",
     "import simpy\n\ndef client(env, nom, prio, r):\n    with r.request(priority=prio) as req:\n        yield req\n        print(nom)\n        yield env.timeout(1)\n\nenv = simpy.Environment()\nr = simpy.PriorityResource(env, capacity=1)\nenv.process(client(env, 'occupant', 0, r))\nenv.process(client(env, 'normal', 5, r))\nenv.process(client(env, 'urgent', 1, r))\nenv.run()\n", "occupant\nurgent\nnormal"),
    ("simpy.PreemptiveResource", ["simpy.PreemptiveResource", "simpy.PreemptiveResource.request", "simpy.Interrupt", "simpy.Environment.process"],
     "Un client prioritaire préempte une machine ; afficher quand l'utilisateur est évincé.",
     "import simpy\n\ndef utilisateur(env, m, prio, duree, nom):\n    with m.request(priority=prio) as req:\n        yield req\n        try:\n            yield env.timeout(duree)\n            print(nom, 'fini', env.now)\n        except simpy.Interrupt:\n            print(nom, 'evince', env.now)\n\ndef arrivee(env, m):\n    yield env.timeout(2)\n    yield env.process(utilisateur(env, m, 0, 1, 'vip'))\n\nenv = simpy.Environment()\nm = simpy.PreemptiveResource(env, capacity=1)\nenv.process(utilisateur(env, m, 1, 10, 'normal'))\nenv.process(arrivee(env, m))\nenv.run()\n", "normal evince 2\nvip fini 3"),
    ("simpy.FilterStore.get", ["simpy.FilterStore", "simpy.FilterStore.get", "simpy.Store.put", "simpy.Environment.process"],
     "Récupérer dans un FilterStore le premier nombre pair.",
     "import simpy\n\ndef p(env, s):\n    for x in (3, 5, 8, 10):\n        yield s.put(x)\n    x = yield s.get(lambda v: v % 2 == 0)\n    print(x)\n\nenv = simpy.Environment()\ns = simpy.FilterStore(env)\nenv.process(p(env, s))\nenv.run()\n", "8"),
    ("simpy.PriorityStore", ["simpy.PriorityStore", "simpy.PriorityItem", "simpy.Store.put", "simpy.Store.get", "simpy.Environment.process"],
     "Sortir d'un PriorityStore les éléments par priorité croissante.",
     "import simpy\n\ndef p(env, s):\n    for prio, nom in ((3, 'c'), (1, 'a'), (2, 'b')):\n        yield s.put(simpy.PriorityItem(prio, nom))\n    for _ in range(3):\n        e = yield s.get()\n        print(e.item)\n\nenv = simpy.Environment()\ns = simpy.PriorityStore(env)\nenv.process(p(env, s))\nenv.run()\n", "a\nb\nc"),
    ("simpy.util.start_delayed", ["simpy.util.start_delayed", "simpy.Environment.timeout"],
     "Démarrer un processus avec 4 unités de retard.",
     "import simpy\nfrom simpy.util import start_delayed\n\ndef p(env):\n    print('debut', env.now)\n    yield env.timeout(1)\n\nenv = simpy.Environment()\nstart_delayed(env, p(env), delay=4)\nenv.run()\n", "debut 4"),
    ("simpy.Environment.peek", ["simpy.Environment.peek", "simpy.Environment.step", "simpy.Environment.timeout"],
     "Avancer la simulation pas à pas en regardant la date du prochain événement.",
     "import simpy\n\nenv = simpy.Environment()\nenv.timeout(3)\nenv.timeout(7)\nwhile env.peek() != float('inf'):\n    print(env.peek())\n    env.step()\n", "3\n7"),
    ("simpy.Resource.count", ["simpy.Resource", "simpy.Resource.count", "simpy.Resource.request", "simpy.Environment.process"],
     "Afficher combien d'utilisateurs occupent une ressource et combien attendent.",
     "import simpy\n\ndef client(env, r):\n    with r.request() as req:\n        yield req\n        yield env.timeout(5)\n\ndef observer(env, r):\n    yield env.timeout(1)\n    print(r.count, len(r.queue))\n\nenv = simpy.Environment()\nr = simpy.Resource(env, capacity=2)\nfor _ in range(3):\n    env.process(client(env, r))\nenv.process(observer(env, r))\nenv.run()\n", "2 1"),
]
FORMULES_CODE = ["Écris un exemple SimPy minimal : {t}", "Montre-moi le code pour : {t}"]


def executer(code):
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def exemples_code():
    ex = []
    for nom, symboles, tache, code, attendu in CODES:
        for s in symboles:
            if not symbole_existe(s):
                raise SystemExit(f"symbole inexistant cité : {s}")
        rc, out, err = executer(code)
        if rc != 0 or out != attendu:
            raise SystemExit(f"exemple {nom} : sortie {out!r} au lieu de {attendu!r}\n{err}")
        for j, f in enumerate(FORMULES_CODE):
            reponse = (f"Voici un exemple qui utilise `{nom}`. Il affiche :\n{attendu}")
            ex.append(exemple(f"code-{nom}-{j}", "code", nom, f.format(t=tache),
                              sortie(reponse, symboles, code)))
    return ex


def main():
    entrees = [json.loads(l) for l in open(RACINE / "data/corpus/simpy.jsonl", encoding="utf-8") if l.strip()]
    tous = depuis_corpus(entrees) + inexistants() + exemples_code()
    ids = [e["id"] for e in tous]
    assert len(ids) == len(set(ids)), "identifiants en double"

    rng = random.Random(GRAINE)
    par_type = {}
    for e in tous:
        par_type.setdefault(e["type"], []).append(e)
    # test stratifié : 6 inexistant, 6 code (3 tâches entières), le reste tiré au hasard
    test = rng.sample(par_type["inexistant"], 6)
    taches_test = rng.sample(sorted({e["symbole"] for e in par_type["code"]}), 3)
    test += [e for e in par_type["code"] if e["symbole"] in taches_test]
    reste = [e for e in tous if e not in test and not (e["type"] == "code" and e["symbole"] in taches_test)]
    autres = [e for e in reste if e["type"] not in ("inexistant", "code")]
    test += rng.sample(autres, N_TEST - len(test))
    ids_test = {e["id"] for e in test}
    train = [e for e in tous if e["id"] not in ids_test]
    rng.shuffle(train)

    dossier = RACINE / "data/lora"
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, lignes in (("train.jsonl", train), ("test.jsonl", test)):
        with open(dossier / nom, "w", encoding="utf-8", newline="\n") as f:
            for e in lignes:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
    compte = lambda l: {t: sum(e["type"] == t for e in l) for t in sorted(par_type)}
    print(f"train : {len(train)} {compte(train)}")
    print(f"test  : {len(test)} {compte(test)}")


if __name__ == "__main__":
    main()
