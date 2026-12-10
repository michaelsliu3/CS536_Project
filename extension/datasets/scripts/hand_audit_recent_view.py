#!/usr/bin/env python3
"""Print threads of the recent-thread sample for reading: `view.py human 0 15` or `view.py tool 0 30`."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
s = json.load(open(ROOT / "extension/data/datasets/hand_audit_recent/sample.json"))
group, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
for i, t in enumerate(s[group][a:b], a):
    hunk = (t["diff_hunk"] or "").split("\n")
    print(f"===== {group}[{i}] {t['repo']}#{t['pr']} ({t['lang']}) {t['role']} {t['path']}:{t['line']}  pr_has_ai={t['pr_has_ai_tool']}")
    print("PR:", (t["pr_title"] or "")[:120])
    print("HUNK (last 12 of", len(hunk), "lines):"); print("\n".join("  " + x[:150] for x in hunk[-12:]))
    print("COMMENT:", t["body"][:900])
    for r in t["replies"][:4]:
        print(f"  REPLY [{r['role']}]:", r["body"][:260].replace("\n", " "))
    for x in t["ai_comments_same_file"][:3]:
        print(f"  AI on same file [{x['role']} line {x['line']}]:", x["body"][:180].replace("\n", " "))
    print()
