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
}
