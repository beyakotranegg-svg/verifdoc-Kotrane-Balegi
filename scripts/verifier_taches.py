import json, sys
sys.path.insert(0, "scripts")
from solutions_taches import SOLUTIONS

for ligne in open("data/taches.jsonl", encoding="utf-8"):
    if not ligne.strip():
        continue
    t = json.loads(ligne)
    code = SOLUTIONS.get(t["id"])
    if code is None:
        print(t["id"], "PAS DE SOLUTION")
        continue
    try:
        ns = {}
        exec(code, ns)
        exec(t["tests"], ns)
        print(t["id"], "ok")
    except Exception as e:
        print(t["id"], "ÉCHEC :", repr(e))