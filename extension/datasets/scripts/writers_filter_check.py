#!/usr/bin/env python3
"""Check the writer rule on the writer sample: which accounts it calls a person but look like tools, and which it
calls an AI tool. Reads only cached API answers (no new calls). Prints logins to the console for reading; saves
counts only (no personal usernames) to extension/datasets/results/writers_filter_check.json.

    .venv/bin/python extension/datasets/scripts/writers_filter_check.py
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import writers_sample as ws  # noqa: E402
from gh import api  # noqa: E402

TOOLISH = re.compile(r"bot|ai\b|-ai|ai-|agent|assistant|review|gpt|llm|auto|robot|ci\b|-ci|lint|check", re.I)


def main() -> int:
    d = json.loads((ws.OUT / "sample.json").read_text())
    human_logins = collections.defaultdict(lambda: {"threads": 0, "repos": set(), "prs": set(), "type": None})
    ai_logins = collections.Counter()
    bot_logins = collections.Counter()
    for s in d["sample"]:
        if "error" in s:
            continue
        repo, number = s["repo"], s["number"]
        st, pull = api(f"repos/{repo}/pulls/{number}")             # cached
        author = (pull.get("user") or {}).get("login")
        comments, page = [], 1
        while True:
            st, got = api(f"repos/{repo}/pulls/{number}/comments?per_page=100&page={page}")
            if st != 200 or not got:
                break
            comments += got
            if len(got) < 100:
                break
            page += 1
        for c in comments:
            if c.get("in_reply_to_id") is not None:
                continue
            u = c.get("user") or {}
            w = ws.writer(c, author)
            if w == "human":
                h = human_logins[u.get("login")]
                h["threads"] += 1; h["repos"].add(repo); h["prs"].add((repo, number)); h["type"] = u.get("type")
            elif w == "ai_tool":
                ai_logins[u.get("login")] += 1
            elif w == "bot":
                bot_logins[u.get("login")] += 1
    suspects = {k: v for k, v in human_logins.items() if TOOLISH.search(k or "") or v["type"] != "User" or len(v["repos"]) >= 3}
    print("AI-tool accounts:", ai_logins.most_common())
    print("other bot accounts:", bot_logins.most_common())
    print("accounts called a person that look like tools, are not type User, or comment in 3+ repositories:")
    for k, v in sorted(suspects.items(), key=lambda x: -x[1]["threads"]):
        print(f"  {k!r:40s} type={v['type']} threads={v['threads']} prs={len(v['prs'])} repos={len(v['repos'])}")
    out = {"human_accounts": len(human_logins), "human_threads": sum(v["threads"] for v in human_logins.values()),
           "ai_tool_accounts": dict(ai_logins.most_common()), "bot_accounts_app": {k: v for k, v in bot_logins.most_common() if (k or "").endswith("[bot]")},
           "bot_threads_other_accounts": sum(v for k, v in bot_logins.items() if not (k or "").endswith("[bot]")),
           "suspect_human_accounts": len(suspects), "suspect_human_threads": sum(v["threads"] for v in suspects.values()),
           "human_accounts_not_type_user": sum(1 for v in human_logins.values() if v["type"] != "User")}
    (ws.RESULTS / "writers_filter_check.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if not k.endswith("_accounts") or isinstance(v, int)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
