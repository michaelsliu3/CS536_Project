#!/usr/bin/env python3
"""Step 2b: the random 8 PRs per repository (activity.py) almost never hold 4+ human threads, so the rate needs more
PRs. Per sampled repository, GraphQL search returns every merged PR of the last 12 months (up to GitHub's 1,000
search results, newest first) with its number of review threads (1 point per 100 PRs). Then, for up to 6 PRs per
repository with 4+ review threads (seeded), the REST review comments say who wrote the threads, on which commit, and
whether that commit still exists. Writes extension/data/datasets/github_sample/activity_threads.json."""
import json, random, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gh import api, CALLS, ROOT, CACHE, remaining
from activity import writer, SINCE
import hashlib

QUERY = """query($q: String!, $after: String) { rateLimit { cost remaining }
  search(query: $q, type: ISSUE, first: 100, after: $after) { issueCount pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest { number createdAt author { login } reviewThreads { totalCount } } } } }"""

def graphql(q, after):
    key = hashlib.sha1(f"gql:{q}:{after}".encode()).hexdigest(); f = CACHE / f"{key}.json"
    if f.is_file(): return json.loads(f.read_text())
    args = ["gh", "api", "graphql", "-f", f"query={QUERY}", "-F", f"q={q}"] + (["-F", f"after={after}"] if after else [])
    r = subprocess.run(args, capture_output=True, text=True, timeout=120)
    CALLS["graphql"] = CALLS.get("graphql", 0) + 1
    if r.returncode != 0: raise RuntimeError(r.stderr[:300])
    d = json.loads(r.stdout); f.write_text(json.dumps(d)); return d

def main():
    rng = random.Random(536)
    act = json.loads((ROOT / "extension/data/datasets/github_sample/activity.json").read_text())
    out = []
    for i, r in enumerate(act["repos"], 1):
        q = f"repo:{r['repo']} is:pr is:merged merged:>={SINCE} sort:created-desc"
        nodes, after = [], None
        for _ in range(10):
            d = graphql(q, after)["data"]["search"]
            nodes += [n for n in d["nodes"] if n]
            if not d["pageInfo"]["hasNextPage"]: break
            after = d["pageInfo"]["endCursor"]
        counts = [n["reviewThreads"]["totalCount"] for n in nodes]
        heavy = [n for n in nodes if n["reviewThreads"]["totalCount"] >= 4]
        detail = []
        if remaining() > 1000:
            for n in rng.sample(heavy, min(6, len(heavy))):
                number, author = n["number"], (n.get("author") or {}).get("login")
                comments, page = [], 1
                while True:
                    s, got = api(f"repos/{r['repo']}/pulls/{number}/comments?per_page=100&page={page}")
                    if s != 200 or not got: break
                    comments += got
                    if len(got) < 100: break
                    page += 1
                top = [c for c in comments if c.get("in_reply_to_id") is None]
                kinds = {"human": 0, "author": 0, "ai_tool": 0, "bot": 0}; per_commit = {}; ai = set()
                for c in top:
                    w = writer(c, author); kinds[w] += 1
                    if w == "ai_tool": ai.add((c.get("user") or {}).get("login"))
                    if w == "human": per_commit[c["original_commit_id"]] = per_commit.get(c["original_commit_id"], 0) + 1
                best = max(per_commit, key=per_commit.get) if per_commit else None
                exists = None
                if best:
                    s, _ = api(f"repos/{r['repo']}/commits/{best}"); exists = s == 200
                detail.append({"number": number, "review_threads": n["reviewThreads"]["totalCount"], **kinds,
                               "best_commit_threads": per_commit.get(best, 0), "best_commit_exists": exists,
                               "human_commits": len(per_commit), "ai_logins": sorted(x for x in ai if x)})
        out.append({"repo": r["repo"], "lang": r["lang"], "band": r["band"], "merged_prs_12m": r["merged_prs_12m"],
                    "prs_seen": len(nodes), "threads_hist": {str(k): counts.count(k) for k in sorted(set(counts))},
                    "prs_4plus_threads": len(heavy), "detail": detail})
        ok = sum(1 for x in detail if x["best_commit_threads"] >= 4 and x["best_commit_exists"])
        print(f"[{i}/{len(act['repos'])}] {r['repo']}: {len(nodes)} PRs read, {len(heavy)} with 4+ threads; {len(detail)} detailed, {ok} with 4+ human threads on one existing commit; {CALLS}", flush=True)
    (ROOT / "extension/data/datasets/github_sample/activity_threads.json").write_text(json.dumps({"repos": out, "calls": CALLS}, indent=1))
    print("done", CALLS)

if __name__ == "__main__":
    main()
