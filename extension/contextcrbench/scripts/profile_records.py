#!/usr/bin/env python3
"""One read-only pass over all ContextCRBench records. Writes one compact row per record to
extension/data/contextcrbench/records.jsonl (git-ignored); nothing in data/contextcrbench is changed.

    .venv/bin/python extension/contextcrbench/scripts/profile_records.py [--limit N]

Per record: identity (repository, PR, file, line, side, thread key, dates), what kind of comment it is (rough text
signals, common.comment_kind), what the replies say (common.reply_signals), and where the code the comment names
lives (common.named_code_class) in the stored code: the commented line(s), the diff hunk, the enclosing scope
ContextCRBench stores (`snippet_*`, its "function" context), the whole file, or beyond the file. The stored code is
the PR's final state, not the code at review time (plan.md, Section 3.2), so this is an approximation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))
from common import CCRB_RECORDS, DATA, comment_kind, identifiers, named_code_class, reply_signals  # noqa: E402

TAG = re.compile(r"^\[(\d*)\]\[(\d*)\]\s?(.*)$")


def commented_text(record: dict) -> str:
    """The commented line(s) of the stored hunk, found by their [old][new] tags."""
    wanted = set(record.get("comment_lines") or [])
    lines = []
    for raw in (record.get("diff_hunk_content_with_line_number") or "").split("\n"):
        m = TAG.match(raw)
        if m and f"[{m.group(1)}][{m.group(2)}]" in wanted:
            lines.append(m.group(3))
    return "\n".join(lines)


def row(path: str) -> dict | None:
    try:
        with open(path, encoding="utf-8") as handle:
            d = json.load(handle)
    except Exception as error:  # noqa: BLE001 - counted, not fatal
        return {"error": f"{type(error).__name__}: {error}", "file": os.path.basename(path)}
    comments = [c for c in (d.get("review_comment") or []) if isinstance(c, str)]
    first = comments[0] if comments else ""
    thread_key = hashlib.sha1(json.dumps([d.get("full_name"), d.get("pr_number"), d.get("path"), d.get("line"),
                                          d.get("side"), comments], ensure_ascii=False).encode()).hexdigest()[:16]
    hunk = d.get("diff_hunk") or ""
    hunk_key = hashlib.sha1(json.dumps([d.get("full_name"), d.get("pr_number"), d.get("path"), hunk]).encode()).hexdigest()[:16]
    ids = identifiers(first)
    places = [("line", commented_text(d)), ("hunk", hunk),
              ("scope", "\n".join(filter(None, [d.get("snippet_before"), d.get("snippet_after")]))),
              ("file", "\n".join(filter(None, [d.get("content_before"), d.get("content_after")])))]
    where_class, where = named_code_class(ids, places)
    hunk_lines = sum(1 for x in hunk.split("\n")[1:] if x[:1] in "+- ")
    return {
        "id": d.get("id"), "repo": d.get("full_name"), "lang": d.get("lang"), "pr": d.get("pr_number"),
        "merged": d.get("merged"), "created_at": d.get("created_at"), "path": d.get("path"), "side": d.get("side"),
        "line": d.get("line"), "multi_line": d.get("start_line") is not None, "subject_type": d.get("subject_type"),
        "has_issue": d.get("issue_number") is not None, "thread": thread_key, "hunk": hunk_key,
        "hunk_lines": hunk_lines, "file_chars": len(d.get("content_after") or ""),
        "scope_chars": len(d.get("snippet_after") or ""), "pr_body_chars": len(d.get("pr_body") or ""),
        "first": first[:2000], "n_comments": len(comments), **comment_kind(first), **reply_signals(comments[1:]),
        "ids": sorted(ids), "where": where_class, "where_ids": where,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    files = sorted(os.listdir(CCRB_RECORDS), key=lambda n: int(n.split(".")[0]) if n.split(".")[0].isdigit() else 0)
    files = [str(CCRB_RECORDS / n) for n in files if n.endswith(".json")][: args.limit]
    DATA.mkdir(parents=True, exist_ok=True)
    out = DATA / ("records.jsonl" if not args.limit else f"records_first{args.limit}.jsonl")
    started, errors, n = time.time(), 0, 0
    with ProcessPoolExecutor(args.workers) as pool, open(out, "w", encoding="utf-8") as handle:
        for r in pool.map(row, files, chunksize=64):
            if r is None:
                continue
            errors += "error" in r
            handle.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
            if n % 10000 == 0:
                print(f"{n:,} records, {time.time() - started:.0f} s", flush=True)
    print(f"wrote {n:,} rows ({errors} unreadable) to {out} in {time.time() - started:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
