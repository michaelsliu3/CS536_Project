#!/usr/bin/env python3
"""How many ContextCRBench threads survive the rebuild at the commit the comment was made on, from saved GitHub
answers (read only): the pilot's 120 random PRs (data/ccrb_hunk/work/github/, threads in data/ccrb_hunk/work/threads.jsonl)
and the comment-heavy sample (extension/data/contextcrbench/github_heavy/, made by lookup_heavy_prs.py).

A thread is usable when its first comment is found on GitHub, the commit it was made on still exists, and its writer
is neither the PR's author nor a bot. Two ways to turn usable threads into dataset entries:
  A. one entry per PR at the commit with the most usable threads (what the pilot did);
  B. one entry per reviewed commit (needs a change to the entry id).
Also counted: the review threads GitHub has that ContextCRBench does not list (top-level comments by others than the
author and bots), on the chosen commit and on all commits - what "decision 2" of plan.md would add.

    .venv/bin/python extension/contextcrbench/scripts/rebuild_yield.py
Writes extension/contextcrbench/results/rebuild_yield.json.
"""
from __future__ import annotations

import collections
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import DATA, PILOT, RESULTS, ROOT  # noqa: E402

sys.path.insert(0, str(ROOT))
from src.tracer_context import ccrb  # noqa: E402

MAX_FILES, MAX_LINES = 30, 2000   # the pilot's size limit


def per_pr(answer: dict, threads: list[dict]) -> dict | None:
    if "error" in answer or not answer.get("pull"):
        return None
    pull, comments, commits = answer["pull"], answer["comments"], answer["commits"]
    author = (pull.get("user") or {}).get("login")
    outcome = collections.Counter()
    usable_by_commit = collections.Counter()
    for t in threads:
        c = ccrb.match_comment(t, comments)
        if c is None:
            outcome["not found"] += 1; continue
        user = c.get("user") or {}
        if user.get("type") == "Bot" or (user.get("login") or "").endswith("[bot]"):
            outcome["bot"] += 1; continue
        if user.get("login") == author:
            outcome["PR author"] += 1; continue
        if not (commits.get(c["original_commit_id"]) or {}).get("exists"):
            outcome["commit gone"] += 1; continue
        outcome["usable"] += 1
        usable_by_commit[c["original_commit_id"]] += 1
    best = max(usable_by_commit.values()) if usable_by_commit else 0
    chosen = max(usable_by_commit, key=usable_by_commit.get) if usable_by_commit else None
    others = [c for c in comments if c.get("in_reply_to_id") is None and (c.get("user") or {}).get("type") != "Bot"
              and not ((c.get("user") or {}).get("login") or "").endswith("[bot]") and (c.get("user") or {}).get("login") != author]
    too_big = (pull.get("changed_files") or 0) > MAX_FILES or (pull.get("additions") or 0) + (pull.get("deletions") or 0) > MAX_LINES
    return {"threads": len(threads), **{k: outcome[k] for k in ("usable", "not found", "bot", "PR author", "commit gone")},
            "kept_one_commit": best, "kept_per_commit": outcome["usable"], "reviewed_commits": len(usable_by_commit),
            "github_threads_all": len(others),
            "github_threads_on_chosen": sum(c.get("original_commit_id") == chosen for c in others) if chosen else 0,
            "too_big": too_big, "changed_files": pull.get("changed_files"),
            "changed_lines": (pull.get("additions") or 0) + (pull.get("deletions") or 0)}


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    s = {"prs": n, "threads": sum(r["threads"] for r in rows)}
    for k in ("usable", "not found", "bot", "PR author", "commit gone"):
        s[k] = sum(r[k] for r in rows)
    s["usable_pct"] = round(100 * s["usable"] / s["threads"], 1) if s["threads"] else None
    small = [r for r in rows if not r["too_big"]]
    s["prs_within_size_limit"] = len(small)
    for name, sel in (("all", rows), ("within_size_limit", small)):
        if not sel:
            continue
        s[name] = {
            "threads_per_pr": round(statistics.mean(r["threads"] for r in sel), 2),
            "kept_one_commit_per_pr": round(statistics.mean(r["kept_one_commit"] for r in sel), 2),
            "kept_one_commit_median": statistics.median(r["kept_one_commit"] for r in sel),
            "kept_per_commit_per_pr": round(statistics.mean(r["kept_per_commit"] for r in sel), 2),
            "entries_per_pr_if_one_per_commit": round(statistics.mean(r["reviewed_commits"] for r in sel), 2),
            "prs_with_0_kept": sum(r["kept_one_commit"] == 0 for r in sel),
            "prs_with_4plus_kept": sum(r["kept_one_commit"] >= 4 for r in sel),
            "github_threads_on_chosen_per_pr": round(statistics.mean(r["github_threads_on_chosen"] for r in sel), 2),
            "github_threads_all_per_pr": round(statistics.mean(r["github_threads_all"] for r in sel), 2),
        }
    return s


def main() -> int:
    result = {}
    # pilot's random sample
    threads = collections.defaultdict(list)
    for line in open(PILOT / "work" / "threads.jsonl", encoding="utf-8"):
        t = json.loads(line); threads[ccrb.pr_id(t["repo"], t["pr"])].append(t)
    rows = []
    for name in sorted(os.listdir(PILOT / "work" / "github")):
        answer = json.load(open(PILOT / "work" / "github" / name, encoding="utf-8"))
        r = per_pr(answer, threads[answer["id"]])
        if r:
            rows.append(r)
    result["random_120"] = summarize(rows)
    # comment-heavy sample
    rows = []
    folder = DATA / "github_heavy"
    for name in sorted(os.listdir(folder)):
        if name.startswith("_") or not name.endswith(".json"):
            continue
        answer = json.load(open(folder / name, encoding="utf-8"))
        r = per_pr(answer, answer["threads"])
        if r:
            rows.append(r)
    result["heavy_4plus"] = summarize(rows)
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "rebuild_yield.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
