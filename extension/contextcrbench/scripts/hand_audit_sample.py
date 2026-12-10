#!/usr/bin/env python3
"""Seeded sample for the hand audit (seed 536), and a compact view of each item to read.

- 150 distinct ContextCRBench threads (first row per `thread` key of extension/data/contextcrbench/records.jsonl),
  15 per language, at most 3 per repository; the raw record is read from data/contextcrbench/extracted/final_json.
- 50 AACR-Bench references (25 written by people, 25 by AI tools) from data/aacr/positive_samples.json, placed on
  the hunk holding their last line (the rule of named_code_built.py), with that hunk's H01_min diff.

    .venv/bin/python extension/contextcrbench/scripts/hand_audit_sample.py
Writes extension/data/contextcrbench/hand_audit_items.jsonl (ids and views) and hand_audit_view.txt (for reading).
"""
from __future__ import annotations

import collections
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import AACR_LEVELS, AACR_SAMPLES, CCRB_RECORDS, DATA  # noqa: E402
from named_code_built import holds, level_text, pr_id, section  # noqa: E402

SEED = 536
TAG = re.compile(r"^\[(\d*)\]\[(\d*)\]\s?(.*)$")


def ccrb_view(record: dict) -> str:
    """The comment, the replies, and the stored hunk around the commented line (marked >>)."""
    wanted = set(record.get("comment_lines") or [])
    lines = (record.get("diff_hunk_content_with_line_number") or "").split("\n")
    marked = [i for i, raw in enumerate(lines) if (m := TAG.match(raw)) and f"[{m.group(1)}][{m.group(2)}]" in wanted]
    centre = marked[-1] if marked else len(lines) - 1
    lo, hi = max(0, centre - 14), min(len(lines), centre + 6)
    body = "\n".join((">> " if i in marked else "   ") + lines[i][:160] for i in range(lo, hi))
    comments = [c for c in record.get("review_comment") or [] if isinstance(c, str)]
    replies = "\n".join(f"  reply {k}: {r[:400]}" for k, r in enumerate(comments[1:4], 1))
    return (f"PR {record['full_name']}#{record['pr_number']} ({record['lang']}) file {record['path']} line {record.get('line')} "
            f"side {record.get('side')}\nPR title: {(record.get('pr_title') or '')[:150]}\n"
            f"hunk header: {(record.get('diff_hunk') or '').split(chr(10))[0][:160]}\n{body}\n"
            f"COMMENT: {comments[0][:900] if comments else ''}\n{replies}")


def main() -> int:
    rng = random.Random(SEED)
    threads = {}
    for line in open(DATA / "records.jsonl", encoding="utf-8"):
        r = json.loads(line)
        threads.setdefault(r["thread"], r)
    by_lang = collections.defaultdict(list)
    for r in threads.values():
        by_lang[r["lang"]].append(r)
    items = []
    for lang in sorted(by_lang):
        rows = sorted(by_lang[lang], key=lambda r: r["id"])
        rng.shuffle(rows)
        taken = collections.Counter()
        for r in rows:
            if taken[r["repo"]] >= 3:
                continue
            taken[r["repo"]] += 1
            record = json.load(open(CCRB_RECORDS / f"{r['id']}.json", encoding="utf-8"))
            items.append({"item": f"ccrb-{len(items) + 1:03d}", "dataset": "ccrb", "id": r["id"], "thread": r["thread"],
                          "repo": r["repo"], "lang": lang, "first300": (r["first"] or "")[:300], "view": ccrb_view(record)})
            if sum(taken.values()) >= 15:
                break
    # AACR: 25 human, 25 AI references, placed on their hunk
    samples = json.load(open(AACR_SAMPLES, encoding="utf-8"))
    comments = {pr_id(e["githubPrUrl"]): e["comments"] for e in samples}
    placed = {"human": [], "ai": []}
    for line in open(AACR_LEVELS, encoding="utf-8"):
        d = json.loads(line)
        if d.get("status") != "ok" or d["id"] not in comments:
            continue
        for i, c in enumerate(comments[d["id"]]):
            side = (c.get("side") or "right").lower()
            last = int(c.get("to_line") or c.get("from_line") or 0)
            h = next((h for h in d["hunks"] if h["file"] == c["path"] and holds(h, side, last)), None)
            if h is None:
                continue
            diff = section(level_text(h, "H01_min"), "diff")
            view = (f"PR {d['id']} file {c['path']} lines {c.get('from_line')}-{c.get('to_line')} side {side} "
                    f"(AACR label: {c.get('context')}, {c.get('category')})\nhunk:\n{diff[:2200]}\nCOMMENT: {c['note'][:900]}")
            key = "ai" if c.get("is_ai_comment") else "human"
            placed[key].append({"dataset": "aacr", "id": f"{d['id']}#{i}", "author": key, "repo": d["repo"],
                                "first300": c["note"][:300], "view": view})
    for key in ("human", "ai"):
        pool = sorted(placed[key], key=lambda x: x["id"])
        for x in rng.sample(pool, 25):
            items.append({"item": f"aacr-{len(items) - 149:03d}", **x})
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / "hand_audit_items.jsonl", "w", encoding="utf-8") as handle:
        for x in items:
            handle.write(json.dumps(x, ensure_ascii=False) + "\n")
    with open(DATA / "hand_audit_view.txt", "w", encoding="utf-8") as handle:
        for x in items:
            handle.write(f"\n===== {x['item']} =====\n{x['view']}\n")
    print(len(items), "items;", collections.Counter(x["dataset"] for x in items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
