#!/usr/bin/env python3
"""Tables from extension/data/contextcrbench/records.jsonl (made by profile_records.py), set against AACR-Bench where
the same measure exists. Counts are per distinct comment thread unless a table says records.

    .venv/bin/python extension/contextcrbench/scripts/summarize_records.py
Writes extension/contextcrbench/results/records_summary.json and prints the tables.
"""
from __future__ import annotations

import collections
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import AACR_SAMPLES, DATA, RESULTS  # noqa: E402

COLLAPSE = {"line": "hunk", "hunk": "hunk", "scope": "function", "file": "file", "beyond": "beyond", "no code": "no code"}
ORDER = ["no code", "hunk", "function", "file", "beyond"]
KINDS = ["praise", "pointer", "short", "question", "question_start", "nit", "suggestion", "acted", "pushback"]


def pct(a, b):
    return round(100 * a / b, 1) if b else None


def dist(counter, total=None):
    total = total or sum(counter.values())
    return {k: {"n": counter.get(k, 0), "pct": pct(counter.get(k, 0), total)} for k in ORDER}


def main() -> int:
    records = [json.loads(line) for line in open(DATA / "records.jsonl", encoding="utf-8")]
    threads = {}
    for r in records:
        threads.setdefault(r["thread"], r)          # first record of each distinct thread
    T = list(threads.values())
    out = {"records": len(records), "threads": len(T), "prs": len({(r["repo"], r["pr"]) for r in T}),
           "repositories": len({r["repo"] for r in T})}

    # --- density: threads, hunks and files per PR --------------------------------------------------------------
    per_pr = collections.defaultdict(lambda: {"threads": 0, "hunks": set(), "files": set(), "lang": None, "repo": None,
                                              "merged": None, "year": None})
    for r in T:
        p = per_pr[(r["repo"], r["pr"])]
        p["threads"] += 1; p["hunks"].add(r["hunk"]); p["files"].add(r["path"])
        p["lang"], p["repo"], p["merged"] = r["lang"], r["repo"], r["merged"]
        p["year"] = min(p["year"] or "9999", (r["created_at"] or "9999")[:4])
    tpp = [p["threads"] for p in per_pr.values()]
    out["threads_per_pr"] = {"mean": round(statistics.mean(tpp), 2), "median": statistics.median(tpp),
                             "p90": sorted(tpp)[int(0.9 * len(tpp))], "max": max(tpp)}
    cut = {}
    for k in (1, 2, 3, 4, 5, 6, 8, 10, 15):
        sel = [p for p in per_pr.values() if p["threads"] >= k]
        cut[f">={k}"] = {"prs": len(sel), "threads": sum(p["threads"] for p in sel),
                         "mean_threads": round(statistics.mean([p["threads"] for p in sel]), 2) if sel else None,
                         "repos": len({p["repo"] for p in sel}),
                         "langs": dict(collections.Counter(p["lang"] for p in sel).most_common())}
    out["prs_by_min_threads"] = cut
    hpp = [len(p["hunks"]) for p in per_pr.values()]
    fpp = [len(p["files"]) for p in per_pr.values()]
    out["commented_hunks_per_pr"] = {"mean": round(statistics.mean(hpp), 2), "median": statistics.median(hpp)}
    out["commented_files_per_pr"] = {"mean": round(statistics.mean(fpp), 2), "median": statistics.median(fpp)}

    # AACR, same counts from its records (all 196; 185 buildable)
    aacr = json.load(open(AACR_SAMPLES, encoding="utf-8"))
    def note_list(e):
        c = e["comments"]
        if isinstance(c, str):
            import ast
            c = ast.literal_eval(c)
        return c
    a_cpp = [len(note_list(e)) for e in aacr]
    a_fpp = [len({c.get("path") for c in note_list(e)}) for e in aacr]
    out["aacr"] = {"prs": len(aacr), "comments": sum(a_cpp), "comments_per_pr": {"mean": round(statistics.mean(a_cpp), 2),
                   "median": statistics.median(a_cpp)}, "commented_files_per_pr": {"mean": round(statistics.mean(a_fpp), 2),
                   "median": statistics.median(a_fpp)}}

    # --- what kind of comment ------------------------------------------------------------------------------------
    out["kinds"] = {k: {"n": sum(bool(r[k]) for r in T), "pct": pct(sum(bool(r[k]) for r in T), len(T))} for k in KINDS}
    out["replies"] = {"with_reply": pct(sum(r["replies"] > 0 for r in T), len(T))}
    out["first_comment_chars"] = {"median": statistics.median(r["chars"] for r in T)}
    noise = [r for r in T if r["praise"] or r["pointer"] or r["short"]]
    out["praise_pointer_or_short"] = {"n": len(noise), "pct": pct(len(noise), len(T))}

    # --- where the named code lives ------------------------------------------------------------------------------
    def where_dist(rows):
        return dist(collections.Counter(COLLAPSE[r["where"]] for r in rows), len(rows))
    out["named_code"] = {"all": where_dist(T)}
    substantive = [r for r in T if not (r["praise"] or r["pointer"] or r["short"])]
    out["named_code"]["substantive"] = where_dist(substantive)
    out["named_code"]["line_only"] = {"n": sum(r["where"] == "line" for r in T), "pct": pct(sum(r["where"] == "line" for r in T), len(T))}
    out["named_code"]["by_lang"] = {lang: where_dist([r for r in T if r["lang"] == lang]) for lang in sorted({r["lang"] for r in T})}
    out["named_code"]["by_year"] = {y: where_dist([r for r in T if (r["created_at"] or "")[:4] == y])
                                   for y in sorted({(r["created_at"] or "")[:4] for r in T})}
    heavy = {k for k, p in per_pr.items() if p["threads"] >= 4}
    out["named_code"]["prs_with_4plus_threads"] = where_dist([r for r in T if (r["repo"], r["pr"]) in heavy])
    out["named_code"]["acted_on"] = where_dist([r for r in T if r["acted"]])

    # --- time and merge status ---------------------------------------------------------------------------------
    out["threads_by_year"] = dict(sorted(collections.Counter((r["created_at"] or "")[:4] for r in T).items()))
    out["threads_merged"] = {"merged": sum(bool(r["merged"]) for r in T), "not_merged": sum(not r["merged"] for r in T)}
    out["languages"] = dict(collections.Counter(r["lang"] for r in T).most_common())
    out["hunk_lines"] = {"median": statistics.median(r["hunk_lines"] for r in T)}
    out["side_left_pct"] = pct(sum((r["side"] or "").upper() == "LEFT" for r in T), len(T))
    out["file_level_comments"] = sum(r["subject_type"] == "file" for r in T)

    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "records_summary.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    show = {k: out[k] for k in ("records", "threads", "prs", "repositories", "threads_per_pr", "commented_hunks_per_pr",
                                 "commented_files_per_pr", "aacr", "kinds", "replies", "first_comment_chars",
                                 "praise_pointer_or_short", "threads_by_year", "threads_merged", "hunk_lines", "side_left_pct",
                                 "file_level_comments")}
    print(json.dumps(show, indent=1, ensure_ascii=False))
    print("PRs by minimum threads:")
    for k, v in cut.items():
        print(f"  {k:>5}: {v['prs']:>6} PRs, {v['threads']:>6} threads, mean {v['mean_threads']}, {v['repos']} repos")
    print("named code (all / substantive / 4+ thread PRs / acted on):")
    for k in ORDER:
        print(f"  {k:>9}: " + " | ".join(f"{out['named_code'][g][k]['pct']}%" for g in ("all", "substantive", "prs_with_4plus_threads", "acted_on")))
    print("named code by year (hunk / function / file / beyond / no code):")
    for y, d in out["named_code"]["by_year"].items():
        print(f"  {y}: " + " ".join(f"{d[k]['pct']}" for k in ("hunk", "function", "file", "beyond", "no code")) + f"  n={sum(v['n'] for v in d.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
