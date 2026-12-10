#!/usr/bin/env python3
"""Compile the hand audit of recent human review threads (sample from hand_audit_recent_sample.py, labels written by
one reader in extension/data/datasets/hand_audit_recent/labels_part*.py).

Writes extension/datasets/results/hand_audit_recent.jsonl (one row per thread: repository pseudonym, language, labels,
a scrubbed excerpt; no usernames, no comment ids) and hand_audit_recent_counts.json (shares with 95% Wilson intervals
and, for the main shares, a 95% interval from a bootstrap over repositories, since threads cluster by repository).
The pseudonym map and comment ids stay in the git-ignored data folder (repo_map.json).
"""
from __future__ import annotations
import json, math, random, runpy
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "extension/data/datasets/hand_audit_recent"
RES = ROOT / "extension/datasets/results"
KIND = {"defect": "defect", "style": "style/nit", "maintainability": "maintainability/readability",
        "docs": "docs/comment text", "test": "test request", "performance": "performance", "security": "security",
        "question": "question/clarification", "other": "other", "praise": "other"}
NEEDS = ["diff_line", "hunk", "function", "file", "repo", "outside", "history"]

# The 30 threads the login rule called AI tool or bot, checked by reading: is each really a tool or bot?
# (index, really_tool, note). "bot" rows that are AI reviewers are counted under ai_as_bot.
TOOL_CHECK = {i: (True, "") for i in range(30)}
TOOL_CHECK[11] = (True, "AI review agent (open-swe) labelled bot, not AI tool")
TOOL_CHECK[26] = (True, "AI review bot ('[BUG]' findings) labelled bot, not AI tool")
TOOL_CHECK[29] = (True, "static analysis alert (CodeQL style), correctly bot")


def wilson(k, n, z=1.96):
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * (c - h), 1), round(100 * (c + h), 1)]


def share(k, n):
    return {"n": k, "of": n, "pct": round(100 * k / n, 1) if n else 0.0, "ci95": wilson(k, n)}


def boot(rows, pred, denom=lambda r: True, reps=2000, seed=537):
    by = {}
    for r in rows:
        by.setdefault(r["repo_id"], []).append(r)
    keys = sorted(by)
    rng, vals = random.Random(seed), []
    for _ in range(reps):
        pick = [r for k in (rng.choice(keys) for _ in keys) for r in by[k]]
        d = [r for r in pick if denom(r)]
        if d:
            vals.append(100 * sum(1 for r in d if pred(r)) / len(d))
    vals.sort()
    return [round(vals[int(0.025 * len(vals))], 1), round(vals[int(0.975 * len(vals)) - 1], 1)]


def main():
    labels, ran, fix = {}, set(), {}
    for f in sorted(DATA.glob("labels_part*.py")):
        ns = runpy.run_path(str(f))
        for row in ns.get("L", []):
            labels[row[0]] = row[1:]
        ran |= ns.get("RAN", set())
        fix.update(ns.get("FIX", {}))
    labels.update(fix)
    sample = json.loads((DATA / "sample.json").read_text())
    human, tool = sample["human"], sample["tool"]
    assert sorted(labels) == list(range(len(human))), "every human thread needs a label"
    repos = sorted({t["repo"] for t in human} | {t["repo"] for t in tool})
    rid = {r: f"r{i + 1:03d}" for i, r in enumerate(repos)}
    (DATA / "repo_map.json").write_text(json.dumps({"repo_ids": rid,
        "human_comment_ids": [t["comment_id"] for t in human], "tool_comment_ids": [t["comment_id"] for t in tool]}, indent=1))
    rows = []
    for i, t in enumerate(human):
        finding, kind, needs, helps, ai, ferr, reason = labels[i]
        rows.append({"item": f"recent-{i + 1:03d}", "group": "human", "repo_id": rid[t["repo"]], "lang": t["lang"],
                     "created_at": (t["created_at"] or "")[:10], "role": t["role"], "pr_has_ai_tool": t["pr_has_ai_tool"],
                     "finding": finding, "kind": KIND[kind], "needs_to_see": needs, "would_our_levels_help": helps,
                     "ai_related": ai, "filter_error": ferr, "ran_code": i in ran, "reason": reason,
                     "comment_first200": " ".join((t["body"] or "").split())[:200]})
    for i, t in enumerate(tool):
        ok, note = TOOL_CHECK[i]
        rows.append({"item": f"recent-tool-{i + 1:02d}", "group": "tool_check", "repo_id": rid[t["repo"]], "lang": t["lang"],
                     "created_at": (t["created_at"] or "")[:10], "role": t["role"], "really_tool_or_bot": ok, "note": note,
                     "comment_first200": " ".join((t["body"] or "").split())[:200]})
    with open(RES / "hand_audit_recent.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    H = [r for r in rows if r["group"] == "human"]
    n = len(H)
    F = [r for r in H if r["finding"] == "yes"]
    nf = len(F)
    c = {"n_threads": n, "repositories": len({r["repo_id"] for r in H}), "prs": len({(t["repo"], t["pr"]) for t in human}),
         "dates": [min(r["created_at"] for r in H), max(r["created_at"] for r in H)],
         "languages": dict(Counter(r["lang"] for r in H).most_common())}
    c["finding"] = {v: share(sum(1 for r in H if r["finding"] == v), n) for v in ("yes", "no", "unclear")}
    c["finding"]["yes"]["repo_bootstrap95"] = boot(H, lambda r: r["finding"] == "yes")
    c["needs"] = {k: share(sum(1 for r in F if r["needs_to_see"] == k), nf) for k in NEEDS}
    beyond = lambda r: r["needs_to_see"] not in ("diff_line", "hunk")
    c["needs_beyond_hunk"] = share(sum(1 for r in F if beyond(r)), nf)
    c["needs_beyond_hunk"]["repo_bootstrap95"] = boot(H, beyond, lambda r: r["finding"] == "yes")
    c["levels_help"] = {v: share(sum(1 for r in F if r["would_our_levels_help"] == v), nf) for v in ("yes", "partly", "no")}
    yp = lambda r: r["would_our_levels_help"] in ("yes", "partly")
    c["levels_help_yes_or_partly"] = share(sum(1 for r in F if yp(r)), nf)
    c["levels_help_yes_or_partly"]["repo_bootstrap95"] = boot(H, yp, lambda r: r["finding"] == "yes")
    c["levels_help_per_thread"] = {"yes_or_partly": share(sum(1 for r in F if yp(r)), n),
                                   "yes": share(sum(1 for r in F if r["would_our_levels_help"] == "yes"), n)}
    c["kinds_of_findings"] = dict(Counter(r["kind"] for r in F).most_common())
    c["kinds_of_non_findings"] = dict(Counter(r["kind"] for r in H if r["finding"] == "no").most_common())
    c["ran_code_findings"] = share(sum(1 for r in F if r["ran_code"]), nf)
    c["ai_related"] = {v: share(sum(1 for r in H if r["ai_related"] == v), n) for v in ("yes", "unclear", "no")}
    c["ai_related"]["yes"]["repo_bootstrap95"] = boot(H, lambda r: r["ai_related"] == "yes")
    c["ai_related_breakdown"] = {
        "agent_output_from_a_person_account": sum(1 for r in H if r["filter_error"] == "yes"),
        "repeats_or_overlaps_an_ai_tool_comment_on_the_pr": sum(1 for r in H if r["ai_related"] == "yes" and r["filter_error"] != "yes"
                                                               and "polic" not in r["reason"].lower()),
        "about_ai_as_a_subject": sum(1 for r in H if r["ai_related"] == "yes" and "polic" in r["reason"].lower())}
    fe = [r for r in H if r["filter_error"] == "yes"]
    c["filter_human_side"] = {"called_person_but_tool_output": share(len(fe), n),
                              "unclear": share(sum(1 for r in H if r["filter_error"] == "unclear"), n),
                              "repos_with_such_threads": len({r["repo_id"] for r in fe}),
                              "prs_with_such_threads": len({(human[int(r['item'][-3:]) - 1]["repo"], human[int(r['item'][-3:]) - 1]["pr"]) for r in fe})}
    c["filter_human_side"]["called_person_but_tool_output"]["repo_bootstrap95"] = boot(H, lambda r: r["filter_error"] == "yes")
    T = [r for r in rows if r["group"] == "tool_check"]
    c["filter_tool_side"] = {"n": len(T), "really_tool_or_bot": share(sum(1 for r in T if r["really_tool_or_bot"]), len(T)),
                             "roles": dict(Counter(r["role"].split(":")[0] for r in T)),
                             "ai_reviewer_labelled_bot": sum(1 for r in T if "labelled bot" in r["note"])}
    c["findings_by_pr_ai_tool"] = {
        "pr_with_ai_tool": share(sum(1 for r in F if r["pr_has_ai_tool"]), sum(1 for r in H if r["pr_has_ai_tool"])),
        "pr_without": share(sum(1 for r in F if not r["pr_has_ai_tool"]), sum(1 for r in H if not r["pr_has_ai_tool"]))}
    frame = json.loads((DATA / "frame.json").read_text())
    c["frame"] = {k: frame[k] for k in ("census_files", "repos_with_heavy_prs", "heavy_prs", "prs_read", "repos_read", "calls")}
    roles = Counter()
    for p in frame["prs"]:
        roles.update(p["by_role"])
    tot = sum(roles.values())
    c["frame"]["top_threads_by_role_in_prs_read"] = {k: share(v, tot) for k, v in roles.items()}
    P = frame["prs"]
    c["frame"]["prs_by_person_threads"] = {
        "none": share(sum(1 for p in P if p["by_role"]["person"] == 0), len(P)),
        "1_to_3": share(sum(1 for p in P if 1 <= p["by_role"]["person"] <= 3), len(P)),
        "4_or_more": share(sum(1 for p in P if p["by_role"]["person"] >= 4), len(P)),
        "with_any_ai_tool_thread": share(sum(1 for p in P if p["by_role"]["ai_tool"] > 0), len(P))}
    (RES / "hand_audit_recent_counts.json").write_text(json.dumps(c, indent=1))
    print(json.dumps({k: c[k] for k in ("n_threads", "repositories", "prs", "finding", "needs_beyond_hunk", "levels_help",
                                         "levels_help_yes_or_partly", "ai_related", "filter_human_side", "filter_tool_side")}, indent=1))


if __name__ == "__main__":
    main()
