#!/usr/bin/env python3
"""Units for a hand audit of the judge (read only): for each reference and each level, the findings of that level's
reviews in the reference's file, which the judge compared with it (AACR's file-level judge: a finding is judged only
against references on its own file), and whether the judge matched any of them.

A unit is one reference with one distinct set of judged findings: levels whose reviews were identical (a reused input)
give the same unit, which is audited once and counts for every level it stands for.

    .venv/bin/python extension/contextcrbench/scripts/judge_audit_pairs.py
Writes extension/data/contextcrbench/judge_units_<dataset>.jsonl (all units) and
extension/data/contextcrbench/judge_audit_sample.jsonl (the units to read: every pilot unit judged covered or with at
least one judged finding, and a seeded AACR sample of the same sizes, half human-written and half AI-written).
"""
from __future__ import annotations

import ast
import collections
import csv
import hashlib
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import DATA, ROOT  # noqa: E402

sys.path.insert(0, str(ROOT))
from src.review_outcomes.judge import clean_note, normalize_separators  # noqa: E402

RUNS = {
    "ccrb_pilot": (ROOT / "data/ccrb_hunk/outcomes/qwen3.8-27b_ccrb-hunk_pilot", ROOT / "data/ccrb_hunk/positive_samples.json"),
    "aacr": (ROOT / "data/aacr_hunk/outcomes/qwen3.8-27b_aacr-hunk_kept4", ROOT / "data/aacr/positive_samples.json"),
}
LEVELS = ["H01_min", "H02_function", "H03_file", "H04_callees1"]


def pr_id(url: str) -> str:
    m = re.search(r"github.com/([^/]+)/([^/]+)/pull/(\d+)", url)
    return f"{m.group(1)}__{m.group(2)}__{m.group(3)}"


def comments_of(entry: dict) -> list[dict]:
    c = entry["comments"]
    return ast.literal_eval(c) if isinstance(c, str) else c


def units(name: str) -> list[dict]:
    run, samples = RUNS[name]
    refs = {pr_id(e["githubPrUrl"]): comments_of(e) for e in json.load(open(samples, encoding="utf-8"))}
    rows = list(csv.DictReader(open(run / "hunk_table.csv", encoding="utf-8")))
    pairs = collections.defaultdict(list)   # (pr, ref index, level) -> judged findings
    prs = set()
    for row in rows:
        if row["review_status"] != "ok":
            continue
        pr, hunk, level = row["pr"], row["entry"], row["level"]
        prs.add(pr)
        review = json.load(open(run / "reviews" / hunk / f"{level}.json", encoding="utf-8"))
        judged = json.load(open(run / "judgments" / hunk / f"{level}.json", encoding="utf-8"))
        findings = (review.get("parsed") or {}).get("findings") or []
        by_path = collections.defaultdict(list)
        for i, c in enumerate(refs.get(pr, [])):
            if clean_note(c.get("note")) and c.get("path"):
                by_path[normalize_separators(c["path"])].append(i)
        for record in judged.get("records", []):
            if not record.get("judged"):
                continue
            f = findings[record["order"]]
            for i in by_path.get(record["path"], []):
                pairs[(pr, i, level)].append({"hunk": hunk, "order": record["order"], "note": clean_note(f.get("note")),
                                              "lines": f"{f.get('from_line')}-{f.get('to_line')}",
                                              "matched": i in record["matched_gt_indices"],
                                              "reason": (record.get("judge_reason") or "")[:600]})
    out = {}
    for pr in sorted(prs):
        for i, c in enumerate(refs.get(pr, [])):
            if not clean_note(c.get("note")):
                continue
            for level in LEVELS:
                fs = pairs.get((pr, i, level), [])
                key = hashlib.sha1(json.dumps([pr, i, sorted((f["note"], f["matched"]) for f in fs)]).encode()).hexdigest()[:16]
                u = out.setdefault(key, {"unit": f"{name}:{key}", "dataset": name, "pr": pr, "ref": i,
                                         "ref_note": clean_note(c.get("note")), "ref_path": c.get("path"),
                                         "ref_lines": f"{c.get('from_line')}-{c.get('to_line')}",
                                         "human": str(c.get("is_ai_comment")).lower() in ("false", "0"),
                                         "levels": [], "findings": fs, "judge_covered": any(f["matched"] for f in fs)})
                u["levels"].append(level)
    return list(out.values())


def main() -> int:
    DATA.mkdir(parents=True, exist_ok=True)
    all_units = {}
    for name in RUNS:
        us = units(name)
        all_units[name] = us
        with open(DATA / f"judge_units_{name}.jsonl", "w", encoding="utf-8") as handle:
            for u in us:
                handle.write(json.dumps(u, ensure_ascii=False) + "\n")
        c = collections.Counter((u["judge_covered"], bool(u["findings"])) for u in us)
        print(f"{name}: {len(us)} units; covered {c[(True, True)]}, not covered with judged findings {c[(False, True)]}, "
              f"no judged finding {c[(False, False)]}")
    pilot = [u for u in all_units["ccrb_pilot"] if u["findings"]]
    n_cov = sum(u["judge_covered"] for u in pilot)
    n_not = len(pilot) - n_cov
    rng = random.Random(536)
    sample = []
    for covered, n in ((True, n_cov), (False, n_not)):
        for human in (True, False):
            pool = [u for u in all_units["aacr"] if u["findings"] and u["judge_covered"] == covered and u["human"] == human]
            k = n // 2 + (n % 2 if human else 0)
            sample += rng.sample(sorted(pool, key=lambda u: u["unit"]), min(k, len(pool)))
    with open(DATA / "judge_audit_sample.jsonl", "w", encoding="utf-8") as handle:
        for u in pilot + sample:
            handle.write(json.dumps(u, ensure_ascii=False) + "\n")
    print(f"to read: pilot {len(pilot)} ({n_cov} covered, {n_not} not), AACR {len(sample)} "
          f"({sum(u['judge_covered'] for u in sample)} covered; {sum(u['human'] for u in sample)} human-written)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
