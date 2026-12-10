#!/usr/bin/env python3
"""Look up a seeded sample of comment-heavy ContextCRBench PRs on GitHub (read only), to measure what the pilot's
random sample could not: how many of a heavily reviewed PR's threads survive the rebuild.

    .venv/bin/python extension/contextcrbench/scripts/lookup_heavy_prs.py [--min-threads 4] [--per-language 12]

Uses the pilot's own lookup (`scripts/dataset/contextcrbench.py look_up`, unchanged) on PRs with at least
`--min-threads` distinct ContextCRBench threads: per language a seeded shuffle, at most `--per-repo` PRs per
repository, PRs that are also in AACR-Bench left out. Each answer is saved in
extension/data/contextcrbench/github_heavy/<pr>.json and is not asked again. GitHub calls: the PR, its review
comments (100 a page) and one compare per reviewed commit.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from common import AACR_SAMPLES, CCRB_RECORDS, DATA, ROOT  # noqa: E402

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "dataset"))
import contextcrbench as pilot  # noqa: E402  - the pilot's lookup, unchanged
from src.tracer_context import ccrb  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-threads", type=int, default=4)
    parser.add_argument("--per-language", type=int, default=12)
    parser.add_argument("--per-repo", type=int, default=2)
    parser.add_argument("--seed", type=int, default=536)
    args = parser.parse_args()

    rows = [json.loads(line) for line in open(DATA / "records.jsonl", encoding="utf-8")]
    threads_per_pr, ids_per_pr, lang = collections.Counter(), collections.defaultdict(list), {}
    seen = set()
    for r in rows:
        key = (r["repo"], r["pr"])
        ids_per_pr[key].append(r["id"])
        lang[key] = r["lang"]
        if r["thread"] not in seen:
            seen.add(r["thread"]); threads_per_pr[key] += 1
    from src.tracer_context.aacr import entry_id
    aacr = {entry_id(e).lower() for e in json.load(open(AACR_SAMPLES, encoding="utf-8"))}
    by_lang = collections.defaultdict(list)
    for key, n in threads_per_pr.items():
        if n >= args.min_threads and ccrb.pr_id(*key).lower() not in aacr:
            by_lang[lang[key]].append(key)
    chosen = []
    for language in sorted(by_lang):
        keys = sorted(by_lang[language])
        random.Random(f"{args.seed}:{language}").shuffle(keys)
        taken = collections.Counter()
        for key in keys:
            if taken[key[0]] < args.per_repo:
                taken[key[0]] += 1; chosen.append(key)
            if sum(taken.values()) >= args.per_language:
                break
    out = DATA / "github_heavy"
    out.mkdir(parents=True, exist_ok=True)
    (out / "_selection.json").write_text(json.dumps({"min_threads": args.min_threads, "per_language": args.per_language,
                                                       "per_repo": args.per_repo, "seed": args.seed,
                                                       "prs": [ccrb.pr_id(*k) for k in chosen]}, indent=1) + "\n")
    for count, key in enumerate(chosen, 1):
        pr = ccrb.pr_id(*key)
        path = out / f"{pr}.json"
        if path.is_file():
            continue
        records = [json.load(open(CCRB_RECORDS / f"{i}.json", encoding="utf-8")) for i in sorted(ids_per_pr[key])]
        threads = ccrb.collect_threads(records)
        found = pilot.look_up(key[0], key[1], threads)
        path.write_text(json.dumps({"id": pr, "threads": threads, **found}, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"[{count}/{len(chosen)}] {pr}: {len(threads)} threads, {len(found.get('comments', []))} GitHub comments, "
              f"{len(found.get('commits', {}))} reviewed commits", flush=True)
    print(f"{len(chosen)} PRs chosen; answers in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
