#!/usr/bin/env python3
"""The AACR-Bench measurements of the final report, repeated on the ContextCRBench pilot with the same code, read only:

- AACR: data/aacr_hunk_selector_files/hunk_outcomes.json (185 PRs, 1,811 hunks, 1,419 references, four levels);
- ContextCRBench pilot: data/ccrb_hunk/outcomes/hunk_outcomes_pilot.json (30 PRs, 108 hunks in a file with a
  reference, 54 references, four levels), labels from data/ccrb_hunk/labels/reference_labels_qwen3.8-27b_think.jsonl.

For each dataset: recall per level, findings per hunk per level, references covered at all / some / no levels,
per-hunk gains and losses of each wider level against no context, positive hunks per PR, and recall by the
reference's context label. Intervals: 2,000 bootstrap resamples of PRs.

    .venv/bin/python extension/contextcrbench/scripts/per_hunk_compare.py
Writes extension/contextcrbench/results/per_hunk_compare.json.
"""
from __future__ import annotations

import collections
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import AACR_OUTCOMES, PILOT, RESULTS  # noqa: E402

LEVELS = ["H01_min", "H02_function", "H03_file", "H04_callees1"]


def load(path, labels=None):
    d = json.load(open(path, encoding="utf-8"))
    refs = {pr: {int(i): dict(v) for i, v in rs.items()} for pr, rs in d["refs"].items()}
    if labels:
        for line in open(labels, encoding="utf-8"):
            x = json.loads(line)
            r = refs.get(x["pr"], {}).get(int(x["reference"]))
            if r is not None:
                r.update({"context": x.get("context"), "valid": x.get("valid"), "tier": x.get("tier"), "category": x.get("category")})
    return d["rows"], refs


def stats(rows, refs, prs=None):
    rows = [r for r in rows if prs is None or r["pr"] in prs]
    prs = sorted({r["pr"] for r in rows})
    covered = {lv: set() for lv in LEVELS}
    for r in rows:
        for lv in LEVELS:
            covered[lv].update((r["pr"], i) for i in r["levels"][lv]["covered"])
    allrefs = [(pr, i) for pr in prs for i in refs.get(pr, {})]
    keep = set(allrefs)
    covered = {lv: covered[lv] & keep for lv in LEVELS}      # only the references being counted
    n = len(allrefs)
    out = {"prs": len(prs), "hunks": len(rows), "references": n}
    out["recall"] = {lv: round(100 * len(covered[lv]) / n, 1) for lv in LEVELS}
    out["findings_per_hunk"] = {lv: round(sum(r["levels"][lv]["findings"] for r in rows) / len(rows), 2) for lv in LEVELS}
    out["tokens_per_hunk"] = {lv: round(sum(r["levels"][lv]["tokens"] for r in rows) / len(rows)) for lv in LEVELS}
    k = collections.Counter(sum(ref in covered[lv] for lv in LEVELS) for ref in allrefs)
    out["covered_at"] = {"all_four": k[4], "none": k[0], "some_not_all": n - k[4] - k[0]}
    gl = {}
    def c(r, lv):
        return sum(1 for i in r["levels"][lv]["covered"] if (r["pr"], i) in keep)
    for lv in LEVELS[1:]:
        g = sum(c(r, lv) > c(r, "H01_min") for r in rows)
        l = sum(c(r, lv) < c(r, "H01_min") for r in rows)
        gl[lv] = {"gains": g, "losses": l}
    out["gains_losses_vs_none"] = gl
    pos = sum(max(c(r, lv) for lv in LEVELS[1:]) > c(r, "H01_min") for r in rows)
    out["positive_hunks"] = {"n": pos, "per_pr": round(pos / len(prs), 2), "per_hunk_pct": round(100 * pos / len(rows), 1)}
    by = collections.defaultdict(lambda: {"n": 0, **{lv: 0 for lv in LEVELS}})
    for ref in allrefs:
        r = refs[ref[0]][ref[1]]
        for key in (f"context={r.get('context') or '?'}", f"human={r.get('human')}", f"valid={r.get('valid', 'n/a')}"):
            by[key]["n"] += 1
            for lv in LEVELS:
                by[key][lv] += ref in covered[lv]
    out["recall_by_group"] = {g: {"n": v["n"], **{lv: round(100 * v[lv] / v["n"], 1) for lv in LEVELS}} for g, v in sorted(by.items())}
    return out, covered, allrefs


def bootstrap_gain(rows, refs, seed=536, reps=2000):
    """Mean recall of the three wider levels minus recall with no context, in points, resampling PRs."""
    by_pr = collections.defaultdict(list)
    for r in rows:
        by_pr[r["pr"]].append(r)
    prs = sorted(by_pr)
    def gain(sample):
        cov = {lv: 0 for lv in LEVELS}; n = 0
        for pr in sample:
            n += len(refs.get(pr, {}))
            for lv in LEVELS:
                cov[lv] += len({i for r in by_pr[pr] for i in r["levels"][lv]["covered"] if i in refs.get(pr, {})})
        return 100 * (sum(cov[lv] for lv in LEVELS[1:]) / 3 - cov["H01_min"]) / n if n else 0.0
    rng = random.Random(seed)
    draws = sorted(gain([rng.choice(prs) for _ in prs]) for _ in range(reps))
    return {"gain_points": round(gain(prs), 1), "ci95": [round(draws[int(0.025 * reps)], 1), round(draws[int(0.975 * reps)], 1)]}


def main() -> int:
    a_rows, a_refs = load(AACR_OUTCOMES)
    p_rows, p_refs = load(PILOT / "outcomes" / "hunk_outcomes_pilot.json", PILOT / "labels" / "reference_labels_qwen3.8-27b_think.jsonl")
    result = {}
    for name, rows, refs in (("aacr", a_rows, a_refs), ("ccrb_pilot", p_rows, p_refs)):
        s, _, _ = stats(rows, refs)
        s["wider_minus_none"] = bootstrap_gain(rows, refs)
        result[name] = s
    # the pilot's 39 references the labeller calls findings
    valid = {pr: {i: r for i, r in rs.items() if r.get("valid")} for pr, rs in p_refs.items()}
    s, _, _ = stats(p_rows, valid)
    s["wider_minus_none"] = bootstrap_gain(p_rows, valid)
    result["ccrb_pilot_findings_only"] = s
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "per_hunk_compare.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    for name, s in result.items():
        print(f"\n== {name}: {s['prs']} PRs, {s['hunks']} hunks, {s['references']} references")
        print("  recall      ", s["recall"]); print("  findings/hunk", s["findings_per_hunk"]); print("  tokens/hunk ", s["tokens_per_hunk"])
        print("  covered at  ", s["covered_at"]); print("  gains/losses", s["gains_losses_vs_none"])
        print("  positives   ", s["positive_hunks"], " wider-minus-none", s["wider_minus_none"])
        for g, v in s["recall_by_group"].items():
            print(f"    {g:<16} n={v['n']:<5}", " ".join(f"{v[lv]:>5}" for lv in LEVELS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
