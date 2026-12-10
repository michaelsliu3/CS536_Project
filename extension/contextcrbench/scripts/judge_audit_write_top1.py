import json, sys
atoms = [json.loads(l) for l in open("extension/data/contextcrbench/judge_atoms.jsonl")]
ds, start, count, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
special = json.loads(sys.argv[5]) if len(sys.argv) > 5 else {}
best = {}
for a in atoms:
    if a["dataset"] != ds or a["kind"] != "unmatched": continue
    for u in a["units"]:
        if u not in best or a["closeness"] > best[u]["closeness"]: best[u] = a
top = sorted({a["atom"]: a for a in best.values()}.values(), key=lambda a: (a["pr"], a["ref"], -a["closeness"]))
with open(out, "w") as f:
    for a in top[start:start + count]:
        v, r = special.get(a["atom"], ["c", "different concern"])
        f.write(f"{a['atom']}|{v}|{r}\n")
print(len(top[start:start + count]), "written")
