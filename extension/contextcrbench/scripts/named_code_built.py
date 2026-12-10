#!/usr/bin/env python3
"""Where the code a reference comment names lives, measured on the built context levels (read only):

- AACR-Bench, all 185 built PRs (data/aacr_hunk/context_levels.jsonl, data/aacr/positive_samples.json);
- the ContextCRBench pilot, 30 PRs (data/ccrb_hunk/), built at the commit each comment was made on.

Each comment is placed on the hunk that holds its last line (the builder's rule). The places, narrowest first:
"hunk" (the diff of that hunk), "function" (what H02_function adds), "file" (what H03_file adds), and "beyond" for a
named identifier in none of them. The class of a comment is computed with common.named_code_class, the same rule as
profile_records.py uses on ContextCRBench's stored code, so the two can be compared.

    .venv/bin/python extension/contextcrbench/scripts/named_code_built.py
Writes extension/contextcrbench/results/named_code_built.json and extension/data/contextcrbench/named_code_built_rows.jsonl.
"""
from __future__ import annotations

import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import AACR_LEVELS, AACR_SAMPLES, DATA, PILOT, RESULTS, comment_kind, identifiers, named_code_class  # noqa: E402

LEVELS = ["H01_min", "H02_function", "H03_file"]


def level_text(hunk: dict, level: str) -> dict:
    x = hunk["levels"][level]
    while x.get("text") is None:
        x = hunk["levels"][x["parent"]]
    return x


def section(x: dict, name: str) -> str:
    sections = x.get("sections")
    if isinstance(sections, str):
        sections = json.loads(sections.replace("'", '"'))
    if not sections or name not in sections:
        return ""
    a, b = sections[name]
    return x["text"][a:b]


def places_of(hunk: dict) -> list[tuple[str, str]]:
    return [("hunk", section(level_text(hunk, "H01_min"), "diff")),
            ("function", section(level_text(hunk, "H02_function"), "context")),
            ("file", section(level_text(hunk, "H03_file"), "context"))]


def holds(hunk: dict, side: str, line: int) -> bool:
    if side == "left":
        return hunk["old_start"] <= line < hunk["old_start"] + max(hunk["old_count"], 1)
    return hunk["new_start"] <= line < hunk["new_start"] + max(hunk["new_count"], 1)


def pr_id(url: str) -> str:
    m = re.search(r"github.com/([^/]+)/([^/]+)/pull/(\d+)", url)
    return f"{m.group(1)}__{m.group(2)}__{m.group(3)}"


def measure(levels_path, samples, dataset: str) -> list[dict]:
    comments = {pr_id(e["githubPrUrl"]): e["comments"] for e in samples}
    rows = []
    with open(levels_path, encoding="utf-8") as handle:
        for line in handle:
            d = json.loads(line)
            if d.get("status") != "ok" or d["id"] not in comments:
                continue
            for i, c in enumerate(comments[d["id"]]):
                side = (c.get("side") or "right").lower()
                last = int(c.get("to_line") or c.get("from_line") or 0)
                hunk = next((h for h in d["hunks"] if h["file"] == c["path"] and holds(h, side, last)), None)
                if hunk is None:
                    rows.append({"dataset": dataset, "pr": d["id"], "ref": i, "placed": False})
                    continue
                ids = identifiers(c.get("note") or "")
                cls, where = named_code_class(ids, places_of(hunk))
                rows.append({"dataset": dataset, "pr": d["id"], "ref": i, "placed": True, "hunk": hunk["id"],
                             "human": str(c.get("is_ai_comment")).lower() in ("false", "0"),
                             "context_label": c.get("context"), "ccrb_ids": c.get("ccrb_ids"),
                             "ids": sorted(ids), "where": cls, "where_ids": where, **comment_kind(c.get("note") or "")})
    return rows


def summary(rows: list[dict]) -> dict:
    placed = [r for r in rows if r["placed"]]
    out = {"references": len(rows), "placed": len(placed), "where": dict(collections.Counter(r["where"] for r in placed))}
    by = collections.defaultdict(collections.Counter)
    for r in placed:
        by[f"human={r['human']}"][r["where"]] += 1
        if r.get("context_label") not in (None, "None", ""):
            by[f"label={r['context_label']}"][r["where"]] += 1
    out["by_group"] = {k: dict(v) for k, v in sorted(by.items())}
    return out


def main() -> int:
    aacr = measure(AACR_LEVELS, json.load(open(AACR_SAMPLES, encoding="utf-8")), "aacr")
    pilot = measure(PILOT / "context_levels.jsonl", json.load(open(PILOT / "positive_samples.json", encoding="utf-8")), "ccrb_pilot")
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / "named_code_built_rows.jsonl", "w", encoding="utf-8") as handle:
        for r in aacr + pilot:
            handle.write(json.dumps(r, ensure_ascii=False) + "\n")
    result = {"aacr": summary(aacr), "ccrb_pilot": summary(pilot)}
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "named_code_built.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
