#!/usr/bin/env python3
"""Who writes the review threads on heavily reviewed PRs: a seeded sample drawn from the census (read-only REST API).

    .venv/bin/python extension/datasets/scripts/writers_sample.py fetch     # freeze the frame, draw, fetch
    .venv/bin/python extension/datasets/scripts/writers_sample.py analyze   # tables, intervals, yield

Frame: positions 1..K_TARGET (default 240) of the census's seeded random order over the 6,996 non-archived top
repositories: the census files (extension/data/datasets/census/prs/) of those positions, with giants (more than 20,000
merged PRs in all, read at the end of the census) left out and counted apart. `analyze` refuses to run while any
position is not saved yet. Heavy PR: 4 or more review threads (any writer).

Sample: seeded (536), at most 4 heavy PRs per repository, all repositories with heavy PRs, topped up to 20 PRs for
repositories with 100 or more heavy PRs (weighted figures only). Per PR: `pulls/N`, every
page of `pulls/N/comments`, and `commits/SHA` for the commit with the most human threads. Writer of a top-level
thread by `activity.writer` (PR author, AI review tool by login, other bot, person), with the AI list extended below.
REST only (the census holds the GraphQL allowance). Answers are cached by gh.api, so a rerun asks nothing twice.

Writes extension/data/datasets/writers/sample.json, human_threads.jsonl (no usernames), and
extension/datasets/results/writers_sample.json.
"""
from __future__ import annotations

import collections
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import activity  # noqa: E402
from gh import CALLS, ROOT, api, remaining  # noqa: E402

CENSUS = ROOT / "extension" / "data" / "datasets" / "census"
OUT = ROOT / "extension" / "data" / "datasets" / "writers"
RESULTS = ROOT / "extension" / "datasets" / "results"
N_REPOS = 6996
PER_REPO = 4
# Top-up: a repository with at least TOPUP_MIN heavy PRs gets TOPUP_TO sampled PRs in all, so the weighted estimates do
# not rest on 4 PRs of a repository holding a third of the frame. Unweighted figures use the first 4 ("base") only.
TOPUP_MIN = 100
TOPUP_TO = 20
SEED = 536
# More AI review tools, counted only for app or bot accounts (a person's login can contain "cody" or "mesa"). The
# last two lines were added after reading one top-level comment of every unlisted bot account in the sample: these
# write review prose about the change. Left as other bots: github-code-quality (CodeQL), aseprite-bot (clang-tidy),
# graphify-labs (says its findings are deterministic).
EXTRA_AI = re.compile(r"gemini|cline|augment|sweep|bugbot|macroscope|mesa|kilo|zencoder|reviewpad|panto|presubmit|"
                      r"sourcegraph|cody|continue-|aider|manus|openhands|copilot-swe|"
                      r"gitar-bot|aikido-pr|nexus-check|robin-agent|corridor-security|superagent-security|"
                      r"openjiuwen-collaboration-bot|codacy-production", re.I)


def is_app(comment: dict) -> bool:
    u = comment.get("user") or {}
    return u.get("type") == "Bot" or (u.get("login") or "").endswith("[bot]")


def writer(comment: dict, author: str) -> str:
    w = activity.writer(comment, author)
    if w in ("human", "bot") and is_app(comment) and EXTRA_AI.search(((comment.get("user") or {}).get("login") or "")):
        return "ai_tool"
    return w


MENTION = re.compile(r"(?<![\w.`/])@([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))")
CODE = re.compile(r"```.*?(?:```|$)|`[^`\n]*`", re.S)


def mask_mentions(text, known: set) -> str | None:
    """Replace @-mentions with @user: those of accounts seen on the PR everywhere, any other one outside code
    (so a decorator such as @property in a suggestion block stays)."""
    if not text:
        return text
    low = {k.lower() for k in known if k}
    out, last = [], 0
    for m in CODE.finditer(text):
        out.append(MENTION.sub("@user", text[last:m.start()]))
        out.append(MENTION.sub(lambda x: "@user" if x.group(1).lower() in low else x.group(0), m.group(0)))
        last = m.end()
    out.append(MENTION.sub("@user", text[last:]))
    return "".join(out)


def ai_name(comment: dict) -> str:
    login = ((comment.get("user") or {}).get("login") or "").lower().replace("[bot]", "")
    return login


K_TARGET = int(__import__("os").environ.get("K_TARGET", "240"))


def frame(k_target: int = K_TARGET) -> dict:
    """Positions 1..k_target of the census's seeded order: saved repositories, giants left for the end of the census,
    and any not saved yet (the analysis refuses to run while that list is not empty)."""
    repos = [r for r in json.loads((CENSUS / "repos.json").read_text()) if not r["archived"]]
    random.Random(536).shuffle(repos)                         # the census's own order
    saved = {p.stem for p in (CENSUS / "prs").glob("*.json")}
    giants = set(re.findall(r"\] ([^ :]+): [\d,]+ merged PRs in all; read at the end", (CENSUS / "census.log").read_text()))
    members, giant_members, missing = [], [], []
    for pos, r in enumerate(repos[:k_target], 1):
        key = r["repo"].replace("/", "__")
        if key in saved:
            members.append(r["repo"])
        elif r["repo"] in giants:
            giant_members.append(r["repo"])
        else:
            missing.append(r["repo"])
    return {"k0": k_target, "repos": members, "giants": giant_members, "not_saved_yet": missing, "saved_files_total": len(saved)}


def cmd_fetch() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    fr = frame()
    heavy = {}
    rows_by_repo = {}
    for repo in fr["repos"]:
        d = json.loads((CENSUS / "prs" / (repo.replace("/", "__") + ".json")).read_text())
        h = [x for x in d.get("prs", []) if x[7] >= 4]
        heavy[repo] = len(h)
        rows_by_repo[repo] = {"prs": len(d.get("prs", [])), "heavy": h, "license": d.get("license"),
                              "primary_language": d.get("primary_language"), "lang": d.get("lang"), "disk_kb": d.get("disk_kb")}
    sample = []
    for repo in sorted(fr["repos"]):
        h = sorted(rows_by_repo[repo]["heavy"])
        base = random.Random(f"{SEED}:{repo}").sample(h, min(PER_REPO, len(h)))   # per repository, so the frame can grow
        extra = []
        if len(h) >= TOPUP_MIN:
            rest = [x for x in h if x not in base]
            extra = random.Random(f"{SEED}:{repo}:topup").sample(rest, min(TOPUP_TO - len(base), len(rest)))
        for stage, x in [("base", x) for x in base] + [("topup", x) for x in extra]:
            sample.append({"repo": repo, "stage": stage, "number": x[0], "author": x[2], "author_type": x[3], "files": x[4],
                           "additions": x[5], "deletions": x[6], "review_threads": x[7]})
    print(f"frame: K0={fr['k0']} positions, {len(fr['repos'])} repositories saved, {len(fr['giants'])} giants left out, "
          f"{len(fr['not_saved_yet'])} not saved yet; "
          f"{sum(heavy.values())} heavy PRs in {sum(1 for v in heavy.values() if v)} repositories; sample {len(sample)} PRs", flush=True)
    human_out = open(OUT / "human_threads.jsonl", "w", encoding="utf-8")
    done = []
    for i, s in enumerate(sample, 1):
        if i % 20 == 1 and remaining() < 1600:
            print("stopping: core allowance under 1,600", flush=True)
            break
        repo, number = s["repo"], s["number"]
        st, pull = api(f"repos/{repo}/pulls/{number}")
        if st != 200 or not pull:
            done.append({**s, "error": "pull not found"}); continue
        author = (pull.get("user") or {}).get("login") or s["author"]
        comments, page = [], 1
        while True:
            st, got = api(f"repos/{repo}/pulls/{number}/comments?per_page=100&page={page}")
            if st != 200 or not got:
                break
            comments += got
            if len(got) < 100:
                break
            page += 1
        top = [c for c in comments if c.get("in_reply_to_id") is None]
        replies = collections.defaultdict(list)
        for c in comments:
            if c.get("in_reply_to_id") is not None:
                replies[c["in_reply_to_id"]].append(c)
        kinds = collections.Counter()
        ai_tools = collections.Counter()
        per_commit = collections.Counter()
        human_top = []
        replies_to_ai_by_people = 0
        for c in top:
            w = writer(c, author)
            kinds[w] += 1
            if w == "ai_tool":
                ai_tools[ai_name(c)] += 1
                replies_to_ai_by_people += sum(1 for r in replies[c["id"]] if writer(r, author) in ("human", "author"))
            if w == "human":
                per_commit[c.get("original_commit_id")] += 1
                human_top.append(c)
        best = max(per_commit, key=lambda k: (per_commit[k], k)) if per_commit else None
        exists = None
        if best:
            st, _ = api(f"repos/{repo}/commits/{best}")
            exists = st == 200
        on_best = [c for c in human_top if c.get("original_commit_id") == best]
        rec = {**s, "author": None, "base_sha": (pull.get("base") or {}).get("sha"), "head_sha": (pull.get("head") or {}).get("sha"),
               "changed_files": pull.get("changed_files"), "additions_pr": pull.get("additions"), "deletions_pr": pull.get("deletions"),
               "top_level_threads": len(top), **{f"w_{k}": kinds.get(k, 0) for k in ("human", "author", "ai_tool", "bot")},
               "ai_tools": dict(ai_tools), "replies_by_people_to_ai": replies_to_ai_by_people,
               "human_commits": len(per_commit), "best_commit": best, "best_commit_threads": per_commit.get(best, 0),
               "best_commit_exists": exists, "best_is_head": best == (pull.get("head") or {}).get("sha") if best else None,
               "on_best_empty_hunk": sum(1 for c in on_best if not (c.get("diff_hunk") or "").strip()),
               "on_best_file_level": sum(1 for c in on_best if c.get("subject_type") == "file")}
        done.append(rec)

        known = {author} | {(c.get("user") or {}).get("login") for c in comments}

        def role(c):
            w = writer(c, author)
            return {"human": "person", "author": "pr_author", "bot": "bot"}.get(w, f"ai_tool:{ai_name(c)}" if w == "ai_tool" else w)
        for c in human_top:
            human_out.write(json.dumps({
                "repo": repo, "pr": number, "comment_id": c.get("id"), "path": c.get("path"), "side": c.get("side"),
                "line": c.get("line"), "original_line": c.get("original_line"), "start_line": c.get("start_line"),
                "subject_type": c.get("subject_type"), "original_commit": c.get("original_commit_id"),
                "on_chosen_commit": c.get("original_commit_id") == best, "author_association": c.get("author_association"),
                "created_at": c.get("created_at"), "body": mask_mentions(c.get("body"), known), "diff_hunk": c.get("diff_hunk"),
                "replies": [{"by": role(r), "body": mask_mentions(r.get("body"), known)} for r in sorted(replies[c["id"]], key=lambda r: r.get("created_at") or "")],
            }, ensure_ascii=False) + "\n")
        if i % 20 == 0:
            print(f"[{i}/{len(sample)}] {repo}#{number}: {len(top)} threads, {per_commit.get(best, 0)} human on best; calls {dict(CALLS)}", flush=True)
    human_out.close()
    (OUT / "sample.json").write_text(json.dumps({"frame": fr, "heavy_per_repo": heavy,
                                                 "repo_info": {k: {kk: vv for kk, vv in v.items() if kk != "heavy"} for k, v in rows_by_repo.items()},
                                                 "sample": done, "calls": dict(CALLS)}, indent=1))
    print(f"done: {len(done)} PRs; calls {dict(CALLS)}")
    return 0


# ---------- analysis ----------

def weighted(prs, heavy, value, keep=lambda p: True):
    """Frame estimate: each sampled PR stands for heavy[repo] / n_sampled[repo] heavy PRs of its repository."""
    n = collections.Counter(p["repo"] for p in prs)
    num = den = 0.0
    for p in prs:
        if not keep(p):
            continue
        w = heavy[p["repo"]] / n[p["repo"]]
        num += w * value(p); den += w
    return num / den if den else float("nan")


def boot(prs, heavy, stat, reps=2000, seed=536):
    by = collections.defaultdict(list)
    for p in prs:
        by[p["repo"]].append(p)
    repos = sorted(by)
    rng = random.Random(seed)
    vals = []
    for _ in range(reps):
        pick = [rng.choice(repos) for _ in repos]
        sample, h = [], {}
        for j, r in enumerate(pick):
            key = f"{r}#{j}"
            h[key] = heavy[r]
            sample += [{**p, "repo": key} for p in by[r]]
        v = stat(sample, h)
        if v == v:
            vals.append(v)
    vals.sort()
    return [round(vals[int(0.025 * len(vals))], 4), round(vals[int(0.975 * len(vals)) - 1], 4)]


def cmd_analyze() -> int:
    d = json.loads((OUT / "sample.json").read_text())
    if d["frame"]["not_saved_yet"]:
        raise SystemExit(f"frame incomplete: {d['frame']['not_saved_yet']} not saved by the census yet; fetch again later")
    heavy = d["heavy_per_repo"]
    prs = [p for p in d["sample"] if "error" not in p]
    base = [p for p in prs if p.get("stage", "base") == "base"]
    qual = lambda p: p["best_commit_threads"] >= 4 and bool(p["best_commit_exists"])  # noqa: E731
    small = lambda p: (p["changed_files"] or 0) <= 30 and (p["additions_pr"] or 0) + (p["deletions_pr"] or 0) <= 2000  # noqa: E731
    res = {"frame_positions": d["frame"]["k0"], "frame_repos": len(d["frame"]["repos"]), "giants_left_out": d["frame"]["giants"],
           "heavy_prs_in_frame": sum(heavy.values()), "repos_with_heavy": sum(1 for v in heavy.values() if v),
           "sampled_prs": len(prs), "sampled_prs_base": len(base), "sampled_repos": len({p["repo"] for p in prs}),
           "topped_up_repos": sorted({p["repo"] for p in prs if p.get("stage") == "topup"}), "calls": d["calls"],
           "note": "weighted: every sampled PR (base and top-up), weight = repository heavy PRs / sampled PRs of it; "
                   "unweighted and the counts below: base sample only (at most 4 per repository)"}

    def share(stat_value, keep=lambda p: True):
        f = lambda ps, h: weighted(ps, h, stat_value, keep)  # noqa: E731
        return {"weighted": round(f(prs, heavy), 4), "ci95": boot(prs, heavy, f),
                "unweighted": round(sum(stat_value(p) for p in base if keep(p)) / max(1, sum(1 for p in base if keep(p))), 4)}

    res["qualifying_share"] = share(lambda p: float(qual(p)))
    res["qualifying_and_size_ok_share"] = share(lambda p: float(qual(p) and small(p)))
    res["human_threads_on_chosen_commit_if_qualifying"] = share(lambda p: p["best_commit_threads"], keep=qual)
    res["size_limit_pass_if_qualifying"] = share(lambda p: float(small(p)), keep=qual)
    res["any_ai_tool_thread"] = share(lambda p: float(p["w_ai_tool"] > 0))
    res["commit_exists_if_any_human"] = share(lambda p: float(bool(p["best_commit_exists"])), keep=lambda p: p["best_commit"] is not None)
    res["chosen_commit_is_head_if_qualifying"] = share(lambda p: float(bool(p["best_is_head"])), keep=qual)
    tot = lambda p: max(1, p["top_level_threads"])  # noqa: E731
    for k in ("human", "author", "ai_tool", "bot"):
        f = lambda ps, h, k=k: ratio(ps, h, f"w_{k}", "top_level_threads")  # noqa: E731
        res[f"writer_share_{k}"] = {"weighted": round(f(prs, heavy), 4), "ci95": boot(prs, heavy, f),
                                    "unweighted": round(sum(p[f"w_{k}"] for p in base) / sum(p["top_level_threads"] for p in base), 4)}
    ai = collections.Counter()
    for p in base:
        ai.update(p["ai_tools"])
    res["ai_tools_threads"] = dict(ai.most_common())
    res["replies_by_people_to_ai_threads"] = sum(p["replies_by_people_to_ai"] for p in base)
    res["ai_tool_threads_total"] = sum(p["w_ai_tool"] for p in base)
    res["top_level_threads_total"] = sum(p["top_level_threads"] for p in base)
    q = [p for p in base if qual(p)]
    res["qualifying_unweighted_n"] = len(q)
    res["qualifying_empty_hunks"] = sum(p["on_best_empty_hunk"] for p in q)
    res["qualifying_file_level"] = sum(p["on_best_file_level"] for p in q)
    res["qualifying_by_language"] = dict(collections.Counter(d["repo_info"][p["repo"]]["lang"] for p in q).most_common())
    res["qualifying_by_repo_top"] = collections.Counter(p["repo"] for p in q).most_common(10)

    # yield: heavy PRs in the frame scaled to all 6,996 non-archived repositories, times the qualifying share
    scale = N_REPOS / res["frame_positions"]
    heavy_total = res["heavy_prs_in_frame"] * scale
    def yield_stat(ps, h):
        return weighted(ps, h, lambda p: float(qual(p)))
    qs = res["qualifying_share"]
    # interval: resample repositories for both the heavy count and the share
    by = collections.defaultdict(list)
    for p in prs:
        by[p["repo"]].append(p)
    frame_repos = d["frame"]["repos"]
    rng = random.Random(SEED)
    ys, ts = [], []
    for _ in range(2000):
        pick = [rng.choice(frame_repos) for _ in frame_repos]
        hv = sum(heavy[r] for r in pick) * scale
        sample, h = [], {}
        for j, r in enumerate(pick):
            if r in by:
                key = f"{r}#{j}"; h[key] = heavy[r]; sample += [{**p, "repo": key} for p in by[r]]
        s = weighted(sample, h, lambda p: float(qual(p))) if sample else 0.0
        t = weighted(sample, h, lambda p: p["best_commit_threads"], keep=qual) if any(qual(p) for p in sample) else 0.0
        ys.append(hv * s); ts.append(hv * s * t)
    ys.sort(); ts.sort()
    thr = res["human_threads_on_chosen_commit_if_qualifying"]["weighted"]
    res["yield_per_year_left_out_giants"] = {
        "scale": round(scale, 3), "heavy_prs": round(heavy_total),
        "qualifying_prs": round(heavy_total * qs["weighted"]), "qualifying_prs_ci95": [round(ys[50]), round(ys[1949])],
        "human_threads_on_chosen_commit": round(heavy_total * qs["weighted"] * thr), "threads_ci95": [round(ts[50]), round(ts[1949])],
        "qualifying_prs_within_size_limit": round(heavy_total * res["qualifying_and_size_ok_share"]["weighted"])}
    # concentration: per-repository estimates of qualifying PRs (heavy PRs x the repository's sampled share), and the
    # yield if a dataset kept at most `cap` qualifying PRs per repository a year
    per_repo = {r: heavy[r] * sum(qual(p) for p in ps) / len(ps) for r, ps in by.items()}
    tot_q = sum(per_repo.values())
    top = sorted(per_repo.values(), reverse=True)
    res["concentration"] = {
        "repos_with_a_qualifying_sampled_pr": sum(1 for v in per_repo.values() if v > 0),
        "repos_with_a_qualifying_sampled_pr_scaled": round(sum(1 for v in per_repo.values() if v > 0) * scale),
        "top1_share_of_qualifying": round(top[0] / tot_q, 3), "top5_share": round(sum(top[:5]) / tot_q, 3),
        "top10_share": round(sum(top[:10]) / tot_q, 3),
        "yield_capped_per_repo": {str(cap): round(sum(min(cap, v) for v in per_repo.values()) * scale) for cap in (25, 50, 100, 200)},
        "heavy_prs_top1_share": round(max(heavy.values()) / sum(heavy.values()), 3)}
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "writers_sample.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    return 0


def ratio(ps, h, num_key, den_key):
    """Weighted ratio of sums (threads of one kind over all threads), each PR weighted as in weighted()."""
    n = collections.Counter(q["repo"] for q in ps)
    num = den = 0.0
    for q in ps:
        w = h[q["repo"]] / n[q["repo"]]
        num += w * q[num_key]; den += w * q[den_key]
    return num / den if den else float("nan")


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "fetch"
    sys.exit(cmd_fetch() if step == "fetch" else cmd_analyze())
