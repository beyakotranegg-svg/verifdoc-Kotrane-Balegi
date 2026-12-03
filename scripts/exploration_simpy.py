import simpy

def station_test(env, piece, machine):
    print(f"{piece} arrive à t={env.now}")

    with machine.request() as req:
        yield req

        print(f"{piece} commence le test à t={env.now}")

        yield env.timeout(5)

        print(f"{piece} termine le test à t={env.now}")


env = simpy.Environment()

machine = simpy.Resource(env, capacity=1)

env.process(station_test(env, "Piece 1", machine))
env.process(station_test(env, "Piece 2", machine))

env.run()