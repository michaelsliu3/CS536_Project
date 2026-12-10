#!/usr/bin/env python3
"""Test build, step 1: choose about 10 of the 37 qualifying PRs of the first round (4+ human review threads on one
reviewed commit that still exists; extension/data/datasets/github_sample/activity_threads.json), read their size,
and write the AACR-shaped dataset file for the builder. Read-only REST calls (cached by gh.py).

    .venv/bin/python extension/datasets/scripts/test_build_select.py

Rules: at most 1 PR per repository and 2 per language; repository at most 2 GB on GitHub; PR at most 30 files and
2,000 changed lines; seeded order (536). Comments: the human top-level threads on the reviewed commit with the most
of them (writer() of activity.py: not the PR's author, not a bot, not an AI review tool), lines computed from the
comment's own diff hunk as the ContextCRBench pilot does (src/tracer_context/ccrb.py, unchanged).

Writes extension/data/datasets/own_pilot/positive_samples.json and work/selection.json.
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gh import ROOT, api, remaining  # noqa: E402
from activity import writer  # noqa: E402

sys.path.insert(0, str(ROOT))
from src.tracer_context import ccrb  # noqa: E402

OUT = ROOT / "extension" / "data" / "datasets" / "own_pilot"
MAX_REPO_KB, MAX_FILES, MAX_LINES = 2_000_000, 30, 2000
NOT_SOFTWARE = {"thoughtbot/guides"}   # a style guide in Markdown: no code for the builder


def reference(c: dict, replies: list[dict]) -> dict | None:
    side = (c.get("side") or "RIGHT").lower()
    last = ccrb.commented_line(c.get("diff_hunk") or "", side)
    if last is None:
        return None
    first, start, end = last, c.get("original_start_line"), c.get("original_line")
    if start is not None and end is not None and (c.get("start_side") or c.get("side")) == c.get("side"):
        first = max(1, last - max(0, end - start))
    return {"is_ai_comment": False, "note": c.get("body") or "", "path": c["path"], "side": side, "source_model": "",
            "from_line": first, "to_line": last, "category": None, "context": None,
            "thread": f"comment-{c['id']}", "replies": [r.get("body") or "" for r in replies],
            "github_comment_id": c["id"], "commented_at": c.get("created_at"),
            "commenter_association": c.get("author_association")}


def main() -> int:
    if remaining() < 1500:
        raise SystemExit("fewer than 1,500 core calls left")
    act = json.loads((ROOT / "extension/data/datasets/github_sample/activity_threads.json").read_text())
    cands = [(r["repo"], r["lang"], x["number"]) for r in act["repos"] for x in r["detail"]
             if x["best_commit_threads"] >= 4 and x["best_commit_exists"] and r["repo"] not in NOT_SOFTWARE]
    rng = random.Random(536)
    rng.shuffle(cands)
    repo_kb, chosen, rejected = {}, [], []
    per_lang, per_repo = Counter(), Counter()
    for repo, lang, number in cands:
        if per_repo[repo] or per_lang[lang] >= 2:
            continue
        if repo not in repo_kb:
            _, info = api(f"repos/{repo}")
            repo_kb[repo] = (info or {}).get("size", 10**9)
        if repo_kb[repo] > MAX_REPO_KB:
            rejected.append({"repo": repo, "number": number, "why": f"repository {repo_kb[repo] / 1e6:.1f} GB"}); continue
        _, pull = api(f"repos/{repo}/pulls/{number}")
        files, lines = pull["changed_files"], pull["additions"] + pull["deletions"]
        if files > MAX_FILES or lines > MAX_LINES:
            rejected.append({"repo": repo, "number": number, "why": f"{files} files, {lines} lines"}); continue
        chosen.append((repo, lang, number, pull))
        per_lang[lang] += 1; per_repo[repo] += 1
    entries, selection = [], []
    for repo, lang, number, pull in chosen:
        comments, page = [], 1
        while True:
            s, got = api(f"repos/{repo}/pulls/{number}/comments?per_page=100&page={page}")
            if s != 200 or not got:
                break
            comments += got
            if len(got) < 100:
                break
            page += 1
        author = (pull.get("user") or {}).get("login")
        replies = defaultdict(list)
        for c in comments:
            if c.get("in_reply_to_id"):
                replies[c["in_reply_to_id"]].append(c)
        top = [c for c in comments if c.get("in_reply_to_id") is None]
        human = [c for c in top if writer(c, author) == "human"]
        by_commit = Counter(c["original_commit_id"] for c in human)
        earliest = {sha: min(x["created_at"] for x in human if x["original_commit_id"] == sha) for sha in by_commit}
        target = min(by_commit, key=lambda sha: (-by_commit[sha], earliest[sha], sha)) if by_commit else None  # most threads, earliest on a tie
        refs = [x for c in human if c["original_commit_id"] == target for x in [reference(c, replies[c["id"]])] if x]
        writers = Counter(writer(c, author) for c in top)
        entries.append({"change_line_count": pull["additions"] + pull["deletions"], "project_main_language": lang,
                        "source_commit": pull["base"]["sha"], "target_commit": target,
                        "githubPrUrl": f"https://github.com/{repo}/pull/{number}", "created_at": pull.get("created_at"),
                        "merged_at": pull.get("merged_at"), "category": None, "comments": refs,
                        "head_commit": pull["head"]["sha"], "pr_author": author})
        selection.append({"repo": repo, "lang": lang, "number": number, "repo_mb": round(repo_kb[repo] / 1000),
                          "files": pull["changed_files"], "lines": pull["additions"] + pull["deletions"],
                          "top_threads": len(top), "writers": dict(writers), "human_on_target": len(refs),
                          "reviewed_commits": len(by_commit), "target_is_head": target == pull["head"]["sha"]})
        print(f"{repo}#{number} ({lang}): {repo_kb[repo] / 1000:.0f} MB, {pull['changed_files']} files, "
              f"{pull['additions'] + pull['deletions']} lines; {len(refs)} human threads on the reviewed commit; writers {dict(writers)}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "work").mkdir(exist_ok=True)
    (OUT / "positive_samples.json").write_text(json.dumps(entries, indent=1, ensure_ascii=False) + "\n")
    (OUT / "work" / "selection.json").write_text(json.dumps({"seed": 536, "chosen": selection, "rejected": rejected,
                                                             "candidates": len(cands)}, indent=1) + "\n")
    print(f"{len(chosen)} PRs chosen, {len(rejected)} rejected: {rejected}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
