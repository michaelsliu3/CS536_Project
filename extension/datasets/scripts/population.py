#!/usr/bin/env python3
"""Step 1: the top 10,000 GitHub repositories by stars (read-only search API). Counts per language above the
rank-10,000 star threshold, and a seeded sample of repository pages per language for classification and for the
activity sample. Writes extension/data/datasets/github_sample/population.json."""
import json, math, random, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gh import api, CALLS, ROOT

T = 6380            # stars:>6380 holds about 10,000 repositories (binary search, 2026-12-10)
SPLIT = 12000       # about the middle of the top 10,000 by rank (stars:>13437 holds 4,072)
LANGS = ["Go", "Python", "C#", "C++", "C", "Rust", "Java", "JavaScript", "TypeScript", "Ruby", "PHP"]
NOT_SOFTWARE = re.compile(r"\b(awesome|curated|list of|roadmap|interview|tutorials?|course|book|guide|learn(ing)?|cheat ?sheet|"
                          r"resources|collection|free[- ]programming|notes|papers|leetcode|algorithms? (in|implemented)|examples?|"
                          r"system design|public apis|developer roadmap|dotfiles|wallpapers?|prompts?)\b", re.I)

def q(s):
    return s.replace("C++", "C%2B%2B").replace(" ", "+").replace("#", "%23")

def main():
    rng = random.Random(536)
    out = {"threshold": T, "split": SPLIT, "counts": {}, "pages": {}}
    out["counts"]["all"] = api(f"search/repositories?q=stars:>{T}&per_page=1", search=True)[1]["total_count"]
    out["counts"]["all_not_archived"] = api(f"search/repositories?q=stars:>{T}+archived:false&per_page=1", search=True)[1]["total_count"]
    repos = {}
    for lang in LANGS:
        n_hi = api(f"search/repositories?q={q(f'language:{lang} stars:>{SPLIT}')}&per_page=1", search=True)[1]["total_count"]
        n_lo = api(f"search/repositories?q={q(f'language:{lang} stars:{T+1}..{SPLIT}')}&per_page=1", search=True)[1]["total_count"]
        out["counts"][lang] = {"upper": n_hi, "lower": n_lo}
        for band, n, qual in (("upper", n_hi, f"stars:>{SPLIT}"), ("lower", n_lo, f"stars:{T+1}..{SPLIT}")):
            pages = max(1, min(10, math.ceil(n / 100)))
            p = rng.randint(1, pages)
            s, b = api(f"search/repositories?q={q(f'language:{lang} {qual}')}&sort=stars&order=desc&per_page=100&page={p}", search=True)
            out["pages"][f"{lang}/{band}"] = {"page": p, "pages": pages, "n": n}
            for it in (b or {}).get("items", []):
                text = " ".join([it.get("name") or "", it.get("description") or "", " ".join(it.get("topics") or [])])
                repos[it["full_name"]] = {"lang": lang, "band": band, "stars": it["stargazers_count"], "archived": it["archived"],
                                         "fork": it["fork"], "license": (it.get("license") or {}).get("spdx_id"),
                                         "not_software_words": bool(NOT_SOFTWARE.search(text)), "pushed_at": it.get("pushed_at"),
                                         "description": (it.get("description") or "")[:200]}
    out["repos"] = repos
    out["calls"] = dict(CALLS)
    dest = ROOT / "extension" / "data" / "datasets" / "github_sample" / "population.json"
    dest.write_text(json.dumps(out, indent=1))
    tot = {k: v for k, v in out["counts"].items()}
    print(json.dumps(tot, indent=1)); print(len(repos), "repositories sampled for classification", CALLS)

if __name__ == "__main__":
    main()
