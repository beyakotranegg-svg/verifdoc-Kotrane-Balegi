"""Corrige les entrées du corpus dont la doc est celle de BoundClass.

Pour chaque méthode fabriquée par BoundClass (env.timeout, resource.request...),
on reprend la doc de la vraie classe et sa signature sans le premier paramètre
(env, resource... : déjà lié par BoundClass).
"""
import json

CORPUS = "data/corpus/simpy.jsonl"

CIBLES = {
    "simpy.Environment.process": "simpy.Process",
    "simpy.Environment.timeout": "simpy.Timeout",
    "simpy.Environment.event": "simpy.Event",
    "simpy.Environment.all_of": "simpy.AllOf",
    "simpy.Environment.any_of": "simpy.AnyOf",
    "simpy.Resource.request": "simpy.resources.resource.Request",
    "simpy.Resource.release": "simpy.resources.resource.Release",
    "simpy.PriorityResource.request": "simpy.resources.resource.PriorityRequest",
    "simpy.PriorityResource.release": "simpy.resources.resource.Release",
    "simpy.Container.put": "simpy.resources.container.ContainerPut",
    "simpy.Container.get": "simpy.resources.container.ContainerGet",
    "simpy.Store.put": "simpy.resources.store.StorePut",
    "simpy.Store.get": "simpy.resources.store.StoreGet",
    "simpy.FilterStore.get": "simpy.resources.store.FilterStoreGet",
    "simpy.resources.base.BaseResource.put": "simpy.resources.base.Put",
    "simpy.resources.base.BaseResource.get": "simpy.resources.base.Get",
}


def sans_premier_parametre(sig):
    """'(env: 'Environment', delay: 'SimTime')' -> '(delay: 'SimTime')'."""
    interieur = sig.strip()[1:-1]
    if ", " in interieur:
        return "(" + interieur.split(", ", 1)[1] + ")"
    return "()"


def main():
    with open(CORPUS, encoding="utf-8") as f:
        entrees = [json.loads(x) for x in f if x.strip()]
    par_id = {e["id"]: e for e in entrees}
    corrigees = 0
    for e in entrees:
        cible = CIBLES.get(e["id"])
        if cible and "behave like methods" in e["doc"]:
            src = par_id[cible]
            e["doc"] = src["doc"]
            e["signature"] = sans_premier_parametre(src["signature"])
            e["doc_origine"] = cible
            corrigees += 1
    with open(CORPUS, "w", encoding="utf-8", newline="\n") as f:
        for e in entrees:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    reste = [e["id"] for e in entrees
             if "behave like methods" in e["doc"] and e["id"] != "simpy.core.BoundClass"]
    print(f"{corrigees} entrées corrigées ; entrées encore touchées : {reste}")


if __name__ == "__main__":
    main()