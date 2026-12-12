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
}