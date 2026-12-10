#!/usr/bin/env python3
"""Step 2: review activity on a seeded sample of about 60 repositories from the top 10,000 (read-only API).
Per repository: merged PRs of the last 12 months (search count) and 8 of them at random; per PR: its review
comments, top-level threads split by writer (PR author, AI review tool, other bot, person), threads per reviewed
commit, and whether the commit with the most human threads still exists.
Writes extension/data/datasets/github_sample/activity.json."""
import json, math, random, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gh import api, CALLS, ROOT, remaining

SINCE = "2025-12-10"
AI_TOOLS = re.compile(r"coderabbit|copilot|gemini-code-assist|sourcery|codeant|greptile|ellipsis|qodo|codium|cursor|claude|devin|"
                      r"graphite|korbit|bito|kodus|codegen|openai|chatgpt|codex|amazon-q|q-developer|jules|pr-agent|what-the-diff|"
                      r"baz-reviewer|diamond|tabnine|windsurf|codeflash|cubic|entelligence|recurseml|refacto|llamapreview|gitstream|"
                      r"mergify|codacy-ai|deepsource-ai|ai-review|aireview|reviewbot-ai|kiro", re.I)
BOTS = re.compile(r"\[bot\]$|^github-actions|^codecov|^sonarcloud|^sonarqube|^dependabot|^renovate|^k8s-ci-robot|^netlify|^vercel|"
                  r"^reviewdog|^clang-tidy|^lgtm-com|^coveralls|^mergeable|^stale|^allcontributors|bot$", re.I)
PER_LANG = {"Go": 6, "Python": 6, "C#": 5, "C++": 5, "C": 5, "Rust": 6, "Java": 5, "JavaScript": 6, "TypeScript": 6, "Ruby": 5, "PHP": 5}
PRS_PER_REPO = 8

def writer(c, author):
    u = c.get("user") or {}
    login = u.get("login") or ""
    if AI_TOOLS.search(login): return "ai_tool"
    if u.get("type") == "Bot" or BOTS.search(login): return "bot"
    if login == author: return "author"
    return "human"

def main():
    rng = random.Random(536)
    pop = json.loads((ROOT / "extension/data/datasets/github_sample/population.json").read_text())
    by = {}
    for name, r in sorted(pop["repos"].items()):
        by.setdefault((r["lang"], r["band"]), []).append(name)
    chosen = []
    for lang, n in PER_LANG.items():
        up, lo = by.get((lang, "upper"), []), by.get((lang, "lower"), [])
        k_up = n // 2
        chosen += [(x, lang, "upper") for x in rng.sample(up, min(k_up, len(up)))]
        chosen += [(x, lang, "lower") for x in rng.sample(lo, min(n - k_up, len(lo)))]
    results = []
    for i, (repo, lang, band) in enumerate(chosen, 1):
        if remaining() < 1000:
            print("stopping: fewer than 1,000 core calls left"); break
        qs = f"repo:{repo}+is:pr+is:merged+merged:>={SINCE}"
        s, b = api(f"search/issues?q={qs}&sort=created&order=desc&per_page=100&page=1", search=True)
        total = (b or {}).get("total_count", 0)
        items = (b or {}).get("items", [])
        pages = max(1, min(10, math.ceil(total / 100)))
        p = rng.randint(1, pages)
        if p != 1:
            s, b2 = api(f"search/issues?q={qs}&sort=created&order=desc&per_page=100&page={p}", search=True)
            items = (b2 or {}).get("items", []) or items
        sample = rng.sample(items, min(PRS_PER_REPO, len(items)))
        prs = []
        for it in sample:
            number, author = it["number"], (it.get("user") or {}).get("login")
            comments, page = [], 1
            while True:
                s, got = api(f"repos/{repo}/pulls/{number}/comments?per_page=100&page={page}")
                if s != 200 or not got: break
                comments += got
                if len(got) < 100: break
                page += 1
            top = [c for c in comments if c.get("in_reply_to_id") is None]
            kinds = {"human": 0, "author": 0, "ai_tool": 0, "bot": 0}
            per_commit = {}
            ai_logins = set()
            for c in top:
                w = writer(c, author); kinds[w] += 1
                if w == "ai_tool": ai_logins.add((c.get("user") or {}).get("login"))
                if w == "human":
                    per_commit[c.get("original_commit_id")] = per_commit.get(c.get("original_commit_id"), 0) + 1
            best = max(per_commit, key=per_commit.get) if per_commit else None
            exists = None
            if best:
                s, _ = api(f"repos/{repo}/commits/{best}")
                exists = s == 200
            replies = len(comments) - len(top)
            prs.append({"number": number, "author": author, "created_at": it.get("created_at"), **kinds,
                        "replies": replies, "human_commits": len(per_commit), "best_commit_threads": per_commit.get(best, 0),
                        "best_commit_exists": exists, "ai_logins": sorted(x for x in ai_logins if x)})
        results.append({"repo": repo, "lang": lang, "band": band, "stars": pop["repos"][repo]["stars"],
                        "license": pop["repos"][repo]["license"], "not_software_words": pop["repos"][repo]["not_software_words"],
                        "archived": pop["repos"][repo]["archived"], "merged_prs_12m": total, "prs": prs})
        hp = sum(1 for x in prs if x["best_commit_threads"] >= 4)
        print(f"[{i}/{len(chosen)}] {repo} ({lang}, {band}): {total} merged PRs in 12 months; {len(prs)} sampled, {hp} with 4+ human threads on one commit; calls {CALLS}", flush=True)
    out = ROOT / "extension/data/datasets/github_sample/activity.json"
    out.write_text(json.dumps({"since": SINCE, "prs_per_repo": PRS_PER_REPO, "repos": results, "calls": dict(CALLS)}, indent=1))
    print("wrote", out, CALLS)

if __name__ == "__main__":
    main()
