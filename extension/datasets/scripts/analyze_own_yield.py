#!/usr/bin/env python3
"""Step 3: tables and the extrapolation from population.json and activity.json (no API calls).
Writes extension/datasets/own_yield_summary.json and prints the tables."""
import collections, json, random, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gh import ROOT

S = ROOT / "extension/data/datasets/github_sample"

def wilson(k, n, z=1.96):
    if n == 0: return (None, None)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (round(100 * (c - h), 1), round(100 * (c + h), 1))

def main():
    pop = json.loads((S / "population.json").read_text())
    act = json.loads((S / "activity.json").read_text())
    out = {}
    # --- population -------------------------------------------------------------------------------------------
    counts = pop["counts"]
    langs = [k for k in counts if k not in ("all", "all_not_archived")]
    n11 = sum(counts[l]["upper"] + counts[l]["lower"] for l in langs)
    out["population"] = {"top10k_threshold_stars": pop["threshold"], "top10k": counts["all"], "not_archived": counts["all_not_archived"],
                         "in_11_languages": n11, "per_language": {l: counts[l]["upper"] + counts[l]["lower"] for l in langs}}
    repos = pop["repos"]
    n = len(repos)
    lic = collections.Counter((r["license"] or "none") for r in repos.values())
    out["classification_sample"] = {"repos": n, "not_software_words_pct": round(100 * sum(r["not_software_words"] for r in repos.values()) / n, 1),
                                    "archived_pct": round(100 * sum(r["archived"] for r in repos.values()) / n, 1),
                                    "fork_pct": round(100 * sum(r["fork"] for r in repos.values()) / n, 1),
                                    "licenses_top": dict(lic.most_common(10)),
                                    "no_or_other_licence_pct": round(100 * (lic["none"] + lic["NOASSERTION"]) / n, 1)}
    # --- activity ---------------------------------------------------------------------------------------------
    R = act["repos"]
    prs = [p for r in R for p in r["prs"]]
    tops = collections.Counter()
    for p in prs:
        for k in ("human", "author", "ai_tool", "bot"):
            tops[k] += p[k]
    allthreads = sum(tops.values())
    with_human = [p for p in prs if p["human"] > 0]
    q4 = [p for p in prs if p["best_commit_threads"] >= 4]
    q4ok = [p for p in q4 if p["best_commit_exists"]]
    exists_n = [p for p in prs if p["best_commit_exists"] is not None]
    ai_prs = [p for p in prs if p["ai_tool"] > 0]
    out["activity"] = {
        "repos": len(R), "repos_with_merged_prs_12m": sum(r["merged_prs_12m"] > 0 for r in R),
        "repos_with_any_human_thread_in_sample": sum(any(p["human"] > 0 for p in r["prs"]) for r in R),
        "merged_prs_12m_median": statistics.median(r["merged_prs_12m"] for r in R),
        "merged_prs_12m_mean": round(statistics.mean(r["merged_prs_12m"] for r in R), 1),
        "sampled_prs": len(prs),
        "top_level_threads": dict(tops), "threads_total": allthreads,
        "share_threads_pct": {k: round(100 * v / allthreads, 1) if allthreads else None for k, v in tops.items()},
        "prs_with_any_human_thread_pct": round(100 * len(with_human) / len(prs), 1), "ci": wilson(len(with_human), len(prs)),
        "human_threads_per_pr_mean": round(statistics.mean(p["human"] for p in prs), 2),
        "human_threads_per_pr_among_reviewed": round(statistics.mean(p["human"] for p in with_human), 2) if with_human else None,
        "prs_4plus_one_commit_pct": round(100 * len(q4) / len(prs), 1), "ci_4plus": wilson(len(q4), len(prs)),
        "best_commit_exists_pct": round(100 * sum(p["best_commit_exists"] for p in exists_n) / len(exists_n), 1) if exists_n else None,
        "ci_exists": wilson(sum(p["best_commit_exists"] for p in exists_n), len(exists_n)),
        "threads_on_best_commit_among_4plus_mean": round(statistics.mean(p["best_commit_threads"] for p in q4), 2) if q4 else None,
        "human_commits_per_reviewed_pr_mean": round(statistics.mean(p["human_commits"] for p in with_human), 2) if with_human else None,
        "prs_with_ai_tool_threads_pct": round(100 * len(ai_prs) / len(prs), 1), "ci_ai_prs": wilson(len(ai_prs), len(prs)),
        "repos_with_ai_tool_threads": sum(any(p["ai_tool"] > 0 for p in r["prs"]) for r in R),
        "ai_tool_logins": dict(collections.Counter(l for p in prs for l in p["ai_logins"]).most_common(15)),
    }
    # --- extrapolation, stratified by language and band ----------------------------------------------------------
    strata = collections.defaultdict(list)
    for r in R:
        sampled = len(r["prs"])
        share = (sum(1 for p in r["prs"] if p["best_commit_threads"] >= 4 and p["best_commit_exists"]) / sampled) if sampled else 0.0
        threads = (sum(p["best_commit_threads"] for p in r["prs"] if p["best_commit_threads"] >= 4 and p["best_commit_exists"]) / sampled) if sampled else 0.0
        strata[(r["lang"], r["band"])].append({"prs": r["merged_prs_12m"] * share, "threads": r["merged_prs_12m"] * threads,
                                               "merged": r["merged_prs_12m"]})
    def estimate(st):
        tot = {"prs": 0.0, "threads": 0.0, "merged": 0.0}
        for (lang, band), rows in st.items():
            N = counts[lang][band]
            for k in tot:
                tot[k] += N * statistics.mean(x[k] for x in rows)
        return tot
    point = estimate(strata)
    rng = random.Random(536); draws = []
    for _ in range(2000):
        st = {k: [rng.choice(v) for _ in v] for k, v in strata.items()}
        draws.append(estimate(st))
    def ci(key):
        xs = sorted(d[key] for d in draws); return (round(xs[50]), round(xs[1949]))
    out["extrapolation_11_languages"] = {
        "repos": n11,
        "merged_prs_per_year": round(point["merged"]), "ci_merged": ci("merged"),
        "prs_4plus_human_threads_one_existing_commit_per_year": round(point["prs"]), "ci_prs": ci("prs"),
        "threads_on_that_commit_per_year": round(point["threads"]), "ci_threads": ci("threads"),
        "per_1000_repos": {"merged_prs": round(1000 * point["merged"] / n11), "prs_4plus": round(1000 * point["prs"] / n11),
                           "threads": round(1000 * point["threads"] / n11)},
    }
    # --- step 2b: thread counts on every recent merged PR, and the heavy ones read in detail ---------------------
    th = json.loads((S / "activity_threads.json").read_text())["repos"]
    detail = [d for r in th for d in r["detail"]]
    ok = [d for d in detail if d["best_commit_threads"] >= 4 and d["best_commit_exists"]]
    four_human = [d for d in detail if d["best_commit_threads"] >= 4]
    seen = sum(r["prs_seen"] for r in th); heavy = sum(r["prs_4plus_threads"] for r in th)
    dt = collections.Counter()
    for d in detail:
        for k in ("human", "author", "ai_tool", "bot"): dt[k] += d[k]
    dtot = sum(dt.values())
    q = len(ok) / len(detail) if detail else 0.0
    out["heavy_prs"] = {
        "prs_read": seen, "prs_with_4plus_review_threads": heavy, "pct_4plus": round(100 * heavy / seen, 2), "ci_4plus": wilson(heavy, seen),
        "repos_with_any_4plus": sum(r["prs_4plus_threads"] > 0 for r in th),
        "detailed": len(detail), "with_4plus_human_one_commit": len(four_human), "and_commit_exists": len(ok),
        "q_pct": round(100 * q, 1), "ci_q": wilson(len(ok), len(detail)),
        "commit_exists_pct_among_4plus_human": round(100 * len(ok) / len(four_human), 1) if four_human else None,
        "threads_on_best_commit_mean_among_ok": round(statistics.mean(d["best_commit_threads"] for d in ok), 2) if ok else None,
        "thread_writers_in_detailed_pct": {k: round(100 * v / dtot, 1) for k, v in dt.items()} if dtot else None,
        "detailed_prs_with_ai_tool_pct": round(100 * sum(d["ai_tool"] > 0 for d in detail) / len(detail), 1) if detail else None,
        "ai_tool_logins": dict(collections.Counter(l for d in detail for l in d["ai_logins"]).most_common(15)),
    }
    mean_threads = statistics.mean(d["best_commit_threads"] for d in ok) if ok else 0.0
    st2 = collections.defaultdict(list)
    for r in th:
        p4 = r["prs_4plus_threads"] / r["prs_seen"] if r["prs_seen"] else 0.0
        st2[(r["lang"], r["band"])].append({"merged": r["merged_prs_12m"], "p4": r["merged_prs_12m"] * p4})
    def est2(st, qq, mt):
        tot = {"merged": 0.0, "heavy": 0.0}
        for (lang, band), rows in st.items():
            N = counts[lang][band]
            tot["merged"] += N * statistics.mean(x["merged"] for x in rows)
            tot["heavy"] += N * statistics.mean(x["p4"] for x in rows)
        return {**tot, "prs": tot["heavy"] * qq, "threads": tot["heavy"] * qq * mt}
    pt = est2(st2, q, mean_threads)
    draws = []
    for _ in range(2000):
        st = {k: [rng.choice(v) for _ in v] for k, v in st2.items()}
        dd = [rng.choice(detail) for _ in detail]
        okd = [d for d in dd if d["best_commit_threads"] >= 4 and d["best_commit_exists"]]
        qq = len(okd) / len(dd); mt = statistics.mean(d["best_commit_threads"] for d in okd) if okd else 0.0
        draws.append(est2(st, qq, mt))
    def ci2(key):
        xs = sorted(d[key] for d in draws); return (round(xs[50]), round(xs[1949]))
    findings_rate = 0.63   # ContextCRBench by reading, author notes excluded (Section 4b of the ContextCRBench write-up)
    out["extrapolation_from_thread_counts"] = {
        "repos": n11, "merged_prs_per_year": round(pt["merged"]), "ci_merged": ci2("merged"),
        "prs_4plus_review_threads_per_year": round(pt["heavy"]), "ci_heavy": ci2("heavy"),
        "prs_4plus_human_threads_one_existing_commit_per_year": round(pt["prs"]), "ci_prs": ci2("prs"),
        "threads_on_that_commit_per_year": round(pt["threads"]), "ci_threads": ci2("threads"),
        "findings_per_year_if_63pct": round(pt["threads"] * findings_rate),
        "per_1000_repos": {k: round(1000 * pt[k] / n11) for k in ("merged", "heavy", "prs", "threads")},
    }
    out["extrapolation_11_languages"]["findings_per_year_if_63pct"] = round(point["threads"] * findings_rate)
    (ROOT / "extension/datasets/own_yield_summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
