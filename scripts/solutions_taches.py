SOLUTIONS = {
"T01": '''
import simpy
def simuler_attente(delai):
    env = simpy.Environment()
    def p(env):
        yield env.timeout(delai)
    env.process(p(env))
    env.run()
    return env.now
''',
"T02": '''
import simpy

def servir_deux_clients(duree):
    env = simpy.Environment()
    res = simpy.Resource(env, capacity=1)

    def client():
        with res.request() as req:
            yield req
            yield env.timeout(duree)

    env.process(client())
    env.process(client())
    env.run()
    return env.now
''',
"T03": '''
import simpy

def chaine(delais):
    env = simpy.Environment()
    def suite():
        for d in delais:
            yield env.timeout(d)

    env.process(suite())
    env.run()
    return env.now
''',
"T04": '''
import simpy

def prochaine_date(delais):
    env = simpy.Environment()
    for d in delais:
        env.timeout(d)
    return env.peek()
''',
"T05": '''
import simpy

def livrer(objet, delai):
    env = simpy.Environment()
    return env.run(until=env.timeout(delai, value=objet))
''',
"T06": '''
import simpy

def stock_restant(stock, retrait):
    env = simpy.Environment()
    bac = simpy.Container(env, init=stock)
    env.run(until=bac.get(retrait))
    return bac.level
''',
"T07": '''
import simpy

def premier_objet(objets):
    env = simpy.Environment()
    file = simpy.Store(env)
    for objet in objets:
        file.put(objet)
    if objets:
        return env.run(until=file.get())
''',
"T08": '''
import simpy

def fin_groupe(delais):
    env = simpy.Environment()
    attentes = [env.timeout(d) for d in delais]
    env.run(until=env.all_of(attentes))
    return env.now
''',
"T09": '''
import simpy

def premiers(delais):
    env = simpy.Environment()
    events = [env.timeout(d) for d in delais]
    resultat = env.run(until=env.any_of(events))
    return [i for i, evt in enumerate(events) if evt in resultat]
''',
"T10": '''
import simpy

def ordre_prioritaire(valeurs):
    env = simpy.Environment()
    file = simpy.PriorityStore(env)
    for v in valeurs:
        file.put(v)
    return [env.run(until=file.get()) for _ in valeurs]
''',
"T11": '''
import simpy

def choisir(seuils, depots):
    env = simpy.Environment()
    file = simpy.FilterStore(env)
    resultats = [None] * len(seuils)

    def attendre(i, seuil):
        valeur = yield file.get(lambda v: v >= seuil)
        resultats[i] = (env.now, valeur)

    def deposer(date, valeur):
        yield env.timeout(date)
        yield file.put(valeur)

    for i, seuil in enumerate(seuils):
        env.process(attendre(i, seuil))
    for date, valeur in depots:
        env.process(deposer(date, valeur))
    env.run()
    return resultats
''',
"T12": '''
import simpy

def dates_retraits(capacite, stock, retraits, livraisons):
    env = simpy.Environment()
    bac = simpy.Container(env, capacity=capacite, init=stock)
    dates = [None] * len(retraits)

    def retirer(i, quantite):
        yield bac.get(quantite)
        dates[i] = env.now

    def livrer(date, quantite):
        yield env.timeout(date)
        yield bac.put(quantite)

    for i, quantite in enumerate(retraits):
        env.process(retirer(i, quantite))
    for date, quantite in livraisons:
        env.process(livrer(date, quantite))
    env.run()
    return dates
''',
"T13": '''
import simpy

def fins_clients(durees, capacite):
    env = simpy.Environment()
    res = simpy.Resource(env, capacity=capacite)
    fins = [None] * len(durees)
    def client(i, duree):
        with res.request() as req:
            yield req
            yield env.timeout(duree)
            fins[i] = env.now

    for i, duree in enumerate(durees):
        env.process(client(i, duree))
    env.run()
    return fins
''',
"T14": '''
import simpy

def ordre_guichet(priorites):
    env = simpy.Environment()
    res = simpy.PriorityResource(env)
    ordre = []
    def client(i, priorite):
        with res.request(priority=priorite) as req:
            yield req
            if i is not None:
                ordre.append(i)
            yield env.timeout(1)

    env.process(client(None, 0))
    for i, p in enumerate(priorites):
        env.process(client(i, p))
    env.run()
    return ordre
''',
"T15": '''
import simpy

def fin_reparation(duree, panne, pause):
    env = simpy.Environment()
    def travail():
        try:
            yield env.timeout(duree)
        except simpy.Interrupt:
            reste = duree - env.now
            yield env.timeout(pause)
            yield env.timeout(reste)
        return env.now

    def incident():
        yield env.timeout(panne)
        if env.now < duree:
            tache.interrupt()

    tache = env.process(travail())
    env.process(incident())
    return env.run(until=tache)
''',
}
