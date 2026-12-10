#!/usr/bin/env python3
"""The (reference, finding) decisions to read for the judge audit, from judge_audit_sample.jsonl.

- Every finding the judge matched to a reference ("matched" atoms): read all of them.
- For each unit the judge left uncovered: its findings ranked by closeness to the reference (shared words and code
  names, and lines within 3 of the reference's), and the top `--top` distinct findings of each unit are read.
  A miss whose closest findings are not among them can escape the audit, so the miss rate is a lower bound.

    .venv/bin/python extension/contextcrbench/scripts/judge_audit_atoms.py [--top 2]
Writes extension/data/contextcrbench/judge_atoms.jsonl and prints them in a compact form for reading
(`--print DATASET KIND START COUNT`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import DATA, identifiers  # noqa: E402

WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
STOP = set("the and for that this with are not was but from have has can will should would could its into when than then "
           "also use used using here there what which where why how all any you your they them their our out may might "
           "been being does did only just more most some such very".split())


def words(text: str) -> set[str]:
    return {w.lower() for w in WORD.findall(text or "")} - STOP


def lines(spec: str) -> tuple[int, int] | None:
    try:
        a, b = spec.split("-")
        return int(a), int(b)
    except Exception:  # noqa: BLE001
        return None


def closeness(ref: dict, f: dict) -> float:
    rw, fw = words(ref["ref_note"]), words(f["note"])
    jac = len(rw & fw) / max(1, len(rw | fw))
    ids = len(identifiers(ref["ref_note"]) & identifiers(f["note"]))
    rl, fl = lines(ref["ref_lines"]), lines(f["lines"])
    near = 1.0 if rl and fl and fl[0] <= rl[1] + 3 and rl[0] <= fl[1] + 3 else 0.0
    return round(jac + 0.15 * ids + 0.3 * near, 3)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=2)
    parser.add_argument("--print", nargs=4, metavar=("DATASET", "KIND", "START", "COUNT"))
    args = parser.parse_args()
    path = DATA / "judge_atoms.jsonl"
    if args.print:
        ds, kind, start, count = args.print[0], args.print[1], int(args.print[2]), int(args.print[3])
        atoms = [a for a in map(json.loads, open(path, encoding="utf-8")) if a["dataset"] == ds and a["kind"] == kind]
        for a in atoms[start:start + count]:
            ref = " ".join(a["ref_note"].split())[:300]
            f = " ".join(a["finding"].split())[:300]
            print(f"#{a['atom']} [{'H' if a['human'] else 'AI'}] REF(L{a['ref_lines']}): {ref}\n   FIND(L{a['lines']}): {f}")
        print(f"-- {len(atoms)} {ds} {kind} atoms in all")
        return 0
    units = [json.loads(line) for line in open(DATA / "judge_audit_sample.jsonl", encoding="utf-8")]
    atoms = {}
    for u in units:
        fs = u["findings"]
        if u["judge_covered"]:
            chosen, kind = [f for f in fs if f["matched"]], "matched"
        else:
            distinct = {}
            for f in sorted(fs, key=lambda f: -closeness(u, f)):
                distinct.setdefault(f["note"], f)
            chosen, kind = list(distinct.values())[: args.top], "unmatched"
        for f in chosen:
            key = hashlib.sha1(json.dumps([u["dataset"], u["pr"], u["ref"], f["note"]]).encode()).hexdigest()[:10]
            a = atoms.setdefault(key, {"atom": key, "dataset": u["dataset"], "kind": kind, "pr": u["pr"], "ref": u["ref"],
                                       "human": u["human"], "ref_note": u["ref_note"], "ref_lines": u["ref_lines"],
                                       "finding": f["note"], "lines": f["lines"], "closeness": closeness(u, f), "units": []})
            a["units"].append(u["unit"])
    with open(path, "w", encoding="utf-8") as handle:
        for a in sorted(atoms.values(), key=lambda a: (a["dataset"], a["kind"], a["pr"], a["ref"], -a["closeness"])):
            handle.write(json.dumps(a, ensure_ascii=False) + "\n")
    import collections
    print(collections.Counter((a["dataset"], a["kind"]) for a in atoms.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
