#!/usr/bin/env python3
"""The review threads GitHub has on a PR's chosen commit that ContextCRBench does not list: what kind are they?
Read only, from the comment-heavy lookups (extension/data/contextcrbench/github_heavy/). The chosen commit is the
one with the most usable listed threads (rebuild_yield.py, way A). Counts top-level comments by others than the PR's
author and bots, split into listed and unlisted, with the rough signals of common.comment_kind.

    .venv/bin/python extension/contextcrbench/scripts/unlisted_threads.py
Writes extension/contextcrbench/results/unlisted_threads.json.
"""
from __future__ import annotations
import collections, json, os, random, statistics, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import DATA, RESULTS, ROOT, comment_kind  # noqa: E402
sys.path.insert(0, str(ROOT))
from src.tracer_context import ccrb  # noqa: E402

def human(c, author):
    u = c.get("user") or {}
    return u.get("type") != "Bot" and not (u.get("login") or "").endswith("[bot]") and u.get("login") != author

def main():
    groups = {"listed": [], "unlisted": []}
    folder = DATA / "github_heavy"
    for name in sorted(os.listdir(folder)):
        if name.startswith("_"): continue
        d = json.load(open(folder / name, encoding="utf-8"))
        if "error" in d or not d.get("pull"): continue
        author = (d["pull"].get("user") or {}).get("login")
        matched = {}
        for t in d["threads"]:
            c = ccrb.match_comment(t, d["comments"])
            if c and human(c, author) and (d["commits"].get(c["original_commit_id"]) or {}).get("exists"):
                matched[c["id"]] = c
        by_commit = collections.Counter(c["original_commit_id"] for c in matched.values())
        if not by_commit: continue
        chosen = max(by_commit, key=by_commit.get)
        for c in d["comments"]:
            if c.get("in_reply_to_id") is None and human(c, author) and c.get("original_commit_id") == chosen:
                groups["listed" if c["id"] in matched else "unlisted"].append({"pr": d["id"], "body": c.get("body") or "", **comment_kind(c.get("body") or "")})
    out = {}
    for g, rows in groups.items():
        n = len(rows)
        out[g] = {"n": n, "median_chars": statistics.median(r["chars"] for r in rows) if rows else None,
                  **{k: round(100 * sum(r[k] for r in rows) / n, 1) for k in ("praise", "pointer", "short", "question", "nit", "suggestion")}}
    random.seed(536)
    out["unlisted_examples"] = [r["body"][:200] for r in random.sample(groups["unlisted"], min(15, len(groups["unlisted"])))]
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "unlisted_threads.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
