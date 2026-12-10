#!/usr/bin/env python3
"""Sample for the hand audit of recent human review threads (read-only REST API, seed 537).

Frame: the census files present at the start (extension/data/datasets/census/prs/*.json, a random sample of the top
repositories), PRs merged in the last 12 months with 4+ review threads. PRs are drawn from as many repositories as
possible (one per repository first, a second only if needed, at most 2), their review comments are fetched, and the
top-level threads written by a person (rule `writer` of activity.py: not the PR author, not a bot, not a known AI
tool) are kept, at most 3 per PR and 4 per repository, until 150. A further 30 threads that the rule calls AI tool
or bot are kept to check the rule the other way. No usernames are saved: writers become roles, @mentions are scrubbed.

    .venv/bin/python extension/datasets/scripts/hand_audit_recent_sample.py
Writes extension/data/datasets/hand_audit_recent/sample.json (threads with replies, diff hunks and the PR's AI-tool
comments on the same file) and frame.json.
"""
from __future__ import annotations
import glob, json, random, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from activity import writer, AI_TOOLS  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "extension" / "data" / "datasets" / "hand_audit_recent"
CALLS = [0]
MAX_CALLS = 260


def api(path):
    if CALLS[0] >= MAX_CALLS:
        raise RuntimeError("call budget used")
    for attempt in range(4):
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=120)
        CALLS[0] += 1
        if r.returncode == 0:
            return json.loads(r.stdout) if r.stdout.strip() else None
        if "HTTP 404" in r.stderr or "HTTP 422" in r.stderr:
            return None
        time.sleep(10 * (attempt + 1))
    return None


def scrub(text):
    return re.sub(r"@[A-Za-z0-9][A-Za-z0-9-]{0,38}", "@user", text or "")


def role(c, author):
    w = writer(c, author)
    if w == "ai_tool":
        m = AI_TOOLS.search((c.get("user") or {}).get("login") or "")
        return f"ai_tool:{m.group(0).lower()}" if m else "ai_tool"
    return {"author": "pr_author", "human": "person", "bot": "bot"}[w]


def main():
    rng = random.Random(537)
    files = sorted(glob.glob(str(ROOT / "extension/data/datasets/census/prs/*.json")))
    heavy = {}
    for f in files:
        d = json.load(open(f))
        h = [x for x in d.get("prs", []) if x[7] >= 4]
        if h:
            heavy[d["repo"]] = {"lang": d.get("lang"), "prs": h}
    repos = sorted(heavy)
    rng.shuffle(repos)
    order = []
    for rnd in range(2):                       # one PR per repository first, then a second
        for repo in repos:
            prs = sorted(heavy[repo]["prs"])
            rng2 = random.Random(f"537:{repo}")
            pick = rng2.sample(prs, min(2, len(prs)))
            if rnd < len(pick):
                order.append((repo, pick[rnd]))
    frame = {"census_files": len(files), "repos_with_heavy_prs": len(repos),
             "heavy_prs": sum(len(v["prs"]) for v in heavy.values())}
    human, tool, per_repo, prs_read = [], [], {}, []
    for repo, row in order:
        if len(human) >= 150 and len(tool) >= 30:
            break
        number = row[0]
        try:
            pull = api(f"repos/{repo}/pulls/{number}")
            comments, page = [], 1
            while page <= 3:
                got = api(f"repos/{repo}/pulls/{number}/comments?per_page=100&page={page}")
                if not got:
                    break
                comments += got
                if len(got) < 100:
                    break
                page += 1
        except RuntimeError:
            break
        if not pull:
            continue
        author = (pull.get("user") or {}).get("login")
        tops = [c for c in comments if c.get("in_reply_to_id") is None]
        replies = {}
        for c in comments:
            if c.get("in_reply_to_id"):
                replies.setdefault(c["in_reply_to_id"], []).append(c)
        roles = {c["id"]: role(c, author) for c in comments}
        prs_read.append({"repo": repo, "pr": number, "top_threads": len(tops),
                         "by_role": {r: sum(1 for c in tops if roles[c["id"]].split(":")[0] == r) for r in ("person", "pr_author", "ai_tool", "bot")}})
        def view(c):
            ai_same_file = [{"role": roles[x["id"]], "line": x.get("original_line"), "body": scrub(x.get("body"))[:400]}
                            for x in tops if roles[x["id"]].startswith("ai_tool") and x.get("path") == c.get("path") and x["id"] != c["id"]][:4]
            return {"repo": repo, "lang": heavy[repo]["lang"], "pr": number, "pr_title": scrub(pull.get("title")),
                    "pr_body": scrub(pull.get("body"))[:600], "comment_id": c["id"], "path": c.get("path"),
                    "line": c.get("original_line"), "side": c.get("side"), "original_commit": c.get("original_commit_id"),
                    "created_at": c.get("created_at"), "role": roles[c["id"]], "body": scrub(c.get("body")),
                    "diff_hunk": c.get("diff_hunk"),
                    "replies": [{"role": roles[x["id"]], "body": scrub(x.get("body"))[:600]} for x in replies.get(c["id"], [])][:6],
                    "ai_comments_same_file": ai_same_file,
                    "pr_has_ai_tool": any(v.startswith("ai_tool") for v in roles.values())}
        ppl = [c for c in tops if roles[c["id"]] == "person"]
        rng.shuffle(ppl)
        room = min(3, 4 - per_repo.get(repo, 0), 150 - len(human))
        for c in ppl[:max(0, room)]:
            human.append(view(c)); per_repo[repo] = per_repo.get(repo, 0) + 1
        others = [c for c in tops if roles[c["id"]] in ("bot",) or roles[c["id"]].startswith("ai_tool")]
        rng.shuffle(others)
        if len(tool) < 30 and others:
            tool.append(view(others[0]))
        print(f"{repo}#{number}: {len(tops)} top threads, {len(ppl)} by people; kept {len(human)} human, {len(tool)} tool; calls {CALLS[0]}", flush=True)
    frame.update({"prs_read": len(prs_read), "repos_read": len({p['repo'] for p in prs_read}), "calls": CALLS[0], "prs": prs_read})
    (OUT / "frame.json").write_text(json.dumps(frame, indent=1))
    (OUT / "sample.json").write_text(json.dumps({"human": human, "tool": tool}, indent=1, ensure_ascii=False))
    print(f"{len(human)} human threads, {len(tool)} tool threads from {len(prs_read)} PRs in {frame['repos_read']} repositories; {CALLS[0]} calls")


if __name__ == "__main__":
    main()
