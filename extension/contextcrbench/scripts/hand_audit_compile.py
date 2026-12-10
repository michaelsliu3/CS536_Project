#!/usr/bin/env python3
"""Join the hand labels (extension/data/contextcrbench/hand_labels_part*.py, written while reading the items of
hand_audit_sample.py) with the sampled items, and count them. Writes extension/contextcrbench/results/hand_audit.jsonl
and hand_audit_counts.json, and prints the tables that hand_audit.md reports.

    .venv/bin/python extension/contextcrbench/scripts/hand_audit_compile.py
"""
from __future__ import annotations

import collections
import json
import math
import os
import runpy
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import DATA, RESULTS  # noqa: E402

CLASSES = ["diff_line", "hunk", "function", "file", "repo", "outside", "history"]


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [max(0.0, round(100 * (c - h) / d, 1)), min(100.0, round(100 * (c + h) / d, 1))]


def need_class(s: str | None) -> str | None:
    if s is None:
        return None
    if s.startswith("repo:"):
        return "repo"
    if s.startswith("outside"):
        return "outside"
    return s


def main() -> int:
    labels = {}
    for part in sorted(DATA.glob("hand_labels_part*.py")):
        labels.update(runpy.run_path(str(part))["L"])
    items = [json.loads(line) for line in open(DATA / "hand_audit_items.jsonl", encoding="utf-8")]
    missing = [x["item"] for x in items if x["item"] not in labels]
    assert not missing, f"unlabelled: {missing}"
    where = {}
    for line in open(DATA / "records.jsonl", encoding="utf-8"):
        r = json.loads(line)
        where[r["id"]] = (r["where"], r["praise"] or r["pointer"] or r["short"], r["question"])
    rows = []
    for x in items:
        finding, kind, needs, helps, reason = labels[x["item"]]
        row = {"item": x["item"], "dataset": x["dataset"], "id": x["id"], "repo": x["repo"],
               "author": x.get("author", "human"), "lang": x.get("lang"), "finding": finding, "kind": kind,
               "needs_to_see": needs, "needs_class": need_class(needs), "would_our_levels_help": helps, "reason": reason,
               "comment_first300": x["first300"]}
        if x["dataset"] == "ccrb":
            w = where.get(x["id"])
            row.update({"named_code": w[0], "heuristic_noise": w[1], "has_question_mark": w[2]})
        rows.append(row)
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / "hand_audit.jsonl", "w", encoding="utf-8") as handle:
        for r in rows:
            handle.write(json.dumps(r, ensure_ascii=False) + "\n")

    groups = {"ContextCRBench": [r for r in rows if r["dataset"] == "ccrb"],
              "AACR all": [r for r in rows if r["dataset"] == "aacr"],
              "AACR human": [r for r in rows if r["dataset"] == "aacr" and r["author"] == "human"],
              "AACR AI": [r for r in rows if r["dataset"] == "aacr" and r["author"] == "ai"]}
    out = {}
    for g, rs in groups.items():
        n = len(rs)
        c = collections.Counter(r["finding"] for r in rs)
        fs = [r for r in rs if r["finding"] == "yes"]
        nc = collections.Counter(r["needs_class"] for r in fs)
        hp = collections.Counter(r["would_our_levels_help"] for r in fs)
        beyond_hunk = sum(nc[k] for k in ("function", "file", "repo", "outside", "history"))
        out[g] = {
            "n": n, "finding": {k: {"n": c[k], "pct": round(100 * c[k] / n, 1), "ci95": wilson(c[k], n)} for k in ("yes", "no", "unclear")},
            "findings": len(fs),
            "needs": {k: {"n": nc[k], "pct": round(100 * nc[k] / len(fs), 1) if fs else None, "ci95": wilson(nc[k], len(fs))} for k in CLASSES},
            "needs_beyond_hunk": {"n": beyond_hunk, "pct": round(100 * beyond_hunk / len(fs), 1), "ci95": wilson(beyond_hunk, len(fs))},
            "levels_help": {k: {"n": hp[k], "pct": round(100 * hp[k] / len(fs), 1), "ci95": wilson(hp[k], len(fs))} for k in ("yes", "partly", "no")},
            "kinds_of_findings": dict(collections.Counter(r["kind"] for r in fs).most_common()),
            "kinds_of_non_findings": dict(collections.Counter(r["kind"] for r in rs if r["finding"] == "no").most_common()),
        }
    cc = groups["ContextCRBench"]
    # heuristics against the reading
    out["checks"] = {
        "heuristic_noise_flagged": sum(r["heuristic_noise"] for r in cc),
        "of_which_not_findings": sum(r["heuristic_noise"] and r["finding"] != "yes" for r in cc),
        "non_findings_caught_by_heuristic": f"{sum(r['heuristic_noise'] and r['finding'] == 'no' for r in cc)} of {sum(r['finding'] == 'no' for r in cc)}",
        "question_mark": {"with": dict(collections.Counter(r["finding"] for r in cc if r["has_question_mark"])),
                          "without": dict(collections.Counter(r["finding"] for r in cc if not r["has_question_mark"]))},
        "named_code_vs_needs (findings)": {f"{a} -> {b}": v for (a, b), v in sorted(collections.Counter(
            (r["named_code"], r["needs_class"]) for r in cc if r["finding"] == "yes").items(), key=lambda kv: -kv[1])},
        "by_language_findings": {lang: f"{sum(r['finding'] == 'yes' for r in cc if r['lang'] == lang)}/{sum(1 for r in cc if r['lang'] == lang)}"
                                 for lang in sorted({r['lang'] for r in cc})},
    }
    (RESULTS / "hand_audit_counts.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
