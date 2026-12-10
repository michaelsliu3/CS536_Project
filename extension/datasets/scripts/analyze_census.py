#!/usr/bin/env python3
"""Tables from the census (extension/data/datasets/census/prs/*.json), on whatever share of the repositories is done.
The census reads repositories in a seeded random order, so the finished ones are a random sample of the 6,996
non-archived top repositories in our languages, except the giant ones (over 20,000 merged PRs in all), which it reads
last; they are reported apart.

    .venv/bin/python extension/datasets/scripts/analyze_census.py
Writes extension/datasets/results/census_summary.json and prints the tables.
"""
from __future__ import annotations

import collections
import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CENSUS = ROOT / "extension" / "data" / "datasets" / "census"
OUT = ROOT / "extension" / "datasets" / "results" / "census_summary.json"
ALL_REPOS = 6996
MAX_FILES, MAX_LINES = 30, 2000


def main() -> int:
    repos = [json.loads(p.read_text()) for p in sorted((CENSUS / "prs").glob("*.json"))]
    giants = [r for r in repos if (r.get("merged_total") or 0) > 20000]
    normal = [r for r in repos if r not in giants and not r.get("missing")]
    missing = [r for r in repos if r.get("missing")]
    scale = ALL_REPOS / (len(normal) + len(missing))
    out = {"repositories_done": len(repos), "normal": len(normal), "giant": [r["repo"] for r in giants],
           "missing": len(missing), "scale_to_all": round(scale, 2)}

    prs = [(r, p) for r in normal for p in r["prs"]]
    bot = sum(1 for _, p in prs if p[3] == "Bot")
    heavy = [(r, p) for r, p in prs if p[7] >= 4]
    out["merged_prs"] = {"n": len(prs), "per_year_all_repos": round(len(prs) * scale), "by_bots_pct": round(100 * bot / len(prs), 1),
                         "with_1plus_threads_pct": round(100 * sum(p[7] >= 1 for _, p in prs) / len(prs), 1),
                         "with_4plus_threads_pct": round(100 * len(heavy) / len(prs), 1)}
    out["heavy_prs"] = {"n": len(heavy), "per_year_all_repos": round(len(heavy) * scale),
                        "repos_with_any": sum(1 for r in normal if any(p[7] >= 4 for p in r["prs"]))}
    per_repo = sorted((sum(1 for p in r["prs"] if p[7] >= 4) for r in normal), reverse=True)
    out["heavy_prs"]["share_top10_repos_pct"] = round(100 * sum(per_repo[:10]) / max(1, len(heavy)), 1)
    out["heavy_prs"]["share_top1pct_repos_pct"] = round(100 * sum(per_repo[:max(1, len(normal) // 100)]) / max(1, len(heavy)), 1)

    # 95% interval for the heavy-PR count, resampling repositories
    rng = random.Random(536)
    counts = [sum(1 for p in r["prs"] if p[7] >= 4) for r in normal] + [0] * len(missing)
    draws = sorted(sum(rng.choice(counts) for _ in counts) * scale for _ in range(2000))
    out["heavy_prs"]["per_year_ci95"] = [round(draws[50]), round(draws[1949])]

    # sizes of heavy PRs
    files = [p[4] for _, p in heavy]; lines = [p[5] + p[6] for _, p in heavy]
    within = sum(1 for _, p in heavy if p[4] <= MAX_FILES and p[5] + p[6] <= MAX_LINES)
    out["heavy_pr_size"] = {"files_median": statistics.median(files), "lines_median": statistics.median(lines),
                            "within_limit_pct": round(100 * within / max(1, len(heavy)), 1),
                            "lines_p90": sorted(lines)[int(0.9 * len(lines))] if lines else None}
    # language mix (the census language of the repository)
    lang = collections.defaultdict(lambda: {"repos": 0, "merged": 0, "heavy": 0, "repos_with_heavy": 0})
    for r in normal:
        h = sum(1 for p in r["prs"] if p[7] >= 4)
        L = lang[r["lang"]]; L["repos"] += 1; L["merged"] += len(r["prs"]); L["heavy"] += h; L["repos_with_heavy"] += h > 0
    out["by_language"] = {k: {**v, "heavy_pct_of_all_heavy": round(100 * v["heavy"] / max(1, len(heavy)), 1)}
                          for k, v in sorted(lang.items(), key=lambda kv: -kv[1]["heavy"])}
    # repository size on disk, weighted by heavy PRs (build cost)
    sizes = sorted((r.get("disk_kb") or 0) / 1024 for r in normal for p in r["prs"] if p[7] >= 4)
    out["disk_mb_of_heavy_prs_repos"] = {"median": round(statistics.median(sizes)) if sizes else None,
                                         "p90": round(sizes[int(0.9 * len(sizes))]) if sizes else None,
                                         "over_2gb_pct": round(100 * sum(s > 2048 for s in sizes) / max(1, len(sizes)), 1)}
    lic = collections.Counter((r.get("license") or "none") for r in normal for p in r["prs"] if p[7] >= 4)
    out["licence_of_heavy_prs"] = {k: round(100 * v / max(1, len(heavy)), 1) for k, v in lic.most_common(8)}
    out["giant_repositories"] = [{"repo": r["repo"], "merged_12m": len(r["prs"]), "heavy": sum(1 for p in r["prs"] if p[7] >= 4)} for r in giants]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
