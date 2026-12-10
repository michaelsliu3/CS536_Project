import json, sys
atoms = [json.loads(l) for l in open("extension/data/contextcrbench/judge_atoms.jsonl")]
ds, start, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
best = {}
for a in atoms:
    if a["dataset"] != ds or a["kind"] != "unmatched": continue
    for u in a["units"]:
        if u not in best or a["closeness"] > best[u]["closeness"]: best[u] = a
top = sorted({a["atom"]: a for a in best.values()}.values(), key=lambda a: (a["pr"], a["ref"], -a["closeness"]))
for a in top[start:start + count]:
    print(f"#{a['atom']} [{'H' if a['human'] else 'AI'}] R: {' '.join(a['ref_note'].split())[:260]}\n   F: {' '.join(a['finding'].split())[:260]}")
print(f"-- {len(top)} top-1 {ds} atoms")
if len(sys.argv) > 4:   # write verdicts: all "c" except the ones named as id=v:reason;...
    special = dict(x.split("=", 1) for x in sys.argv[4].split(";") if x)
    with open(sys.argv[5], "w") as f:
        for a in top[start:start + count]:
            v, r = special.get(a["atom"], "c:different concern").split(":", 1)
            f.write(f"{a['atom']}|{v}|{r}\n")
