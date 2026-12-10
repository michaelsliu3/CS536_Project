#!/usr/bin/env python3
"""Census of review activity in the top GitHub repositories (read-only GitHub API).

    .venv/bin/python extension/datasets/scripts/census.py list      # every repository above the star threshold, our languages
    .venv/bin/python extension/datasets/scripts/census.py prs       # every PR merged in the last 12 months, per repository

`list` uses the search API (30 calls a minute), splitting star ranges so no query passes GitHub's 1,000-result cap.
`prs` reads each repository's PRs merged in the last 12 months with GraphQL search, splitting the date range until
each window holds at most 1,000 results (the search cap), so even the busiest repositories are read in full. Per PR it keeps
the number, merge date, author and author type, files and lines changed, and the number of review threads. Per
repository: size on disk, licence, archived flag, primary language. Repositories are processed in a seeded random
order and each one is saved when done, so a stopped run is a random subset and a restart skips what is saved.
Pauses when the GraphQL allowance (5,000 points an hour) runs low.

Output in extension/data/datasets/census/ (git-ignored): repos.json, prs/<owner>__<name>.json, census.log.
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "extension" / "data" / "datasets" / "census"
STARS = 6380          # the 10,000th repository by stars on 2026-12-10 (population.py)
LANGS = ["Python", "TypeScript", "JavaScript", "Go", "C++", "Rust", "Java", "C", "C#", "PHP", "Ruby"]
QUERY_LANG = {"C++": "cpp", "C#": "csharp"}
MAX_PRS = 5000        # PRs read per repository at most; a few bot-driven repositories merge tens of thousands a year
SINCE = (datetime(2026, 12, 10, tzinfo=timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")


class GatewayError(RuntimeError):
    pass


_last = [0.0]
import threading
_lock = threading.Lock()
GAP = 0.35            # seconds between the starts of two API calls, over all workers


def gh(args: list[str], tries: int = 6, gateway_tries: int = 2) -> dict:
    """One API call, at most one a second. Rate limits wait and retry; a gateway error (502/504: the query took too
    long on GitHub's side) is retried `gateway_tries` times and then raised as GatewayError, so the caller can ask
    for a smaller page."""
    gateway = 0
    for attempt in range(tries):
        with _lock:
            wait = GAP - (time.time() - _last[0])
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
        r = subprocess.run(["gh", "api", *args], capture_output=True, text=True, timeout=180)
        if r.returncode == 0:
            return json.loads(r.stdout)
        err = r.stderr
        if "Could not resolve" in err or "HTTP 404" in err:
            return {"_missing": err[:200]}
        if "HTTP 502" in err or "HTTP 504" in err or "timeout" in err.lower() or "unexpected end of JSON" in err:
            gateway += 1
            if gateway > gateway_tries:
                raise GatewayError(err[:200])
            time.sleep(10)
            continue
        limited = "rate limit" in err.lower() or "HTTP 403" in err or "HTTP 429" in err or "secondary" in err.lower()
        wait = 180 * (attempt + 1) if limited else 5 * (attempt + 1)
        print(f"  retry in {wait}s: {err.strip()[:120]}", flush=True)
        time.sleep(wait)
    raise RuntimeError(err[:300])


# ---------- list ----------

def search_count(q: str) -> int:
    time.sleep(2.2)
    return gh(["search/repositories", "-X", "GET", "-f", f"q={q}", "-f", "per_page=1"])["total_count"]


def ranges(lang: str, lo: int, hi: int | None) -> list[tuple[int, int | None, int]]:
    """Star ranges [lo, hi] with fewer than 1,000 repositories each."""
    qs = f"stars:{lo}..{hi}" if hi else f"stars:>={lo}"
    n = search_count(f"{qs} language:{QUERY_LANG.get(lang, lang)} fork:false")
    if n <= 1000 or (hi is not None and hi - lo < 2):
        return [(lo, hi, n)]
    mid = lo * 2 if hi is None else (lo + hi) // 2
    return ranges(lang, lo, mid) + ranges(lang, mid + 1, hi)


def cmd_list() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    repos = {}
    for lang in LANGS:
        for lo, hi, n in ranges(lang, STARS + 1, None):
            qs = f"stars:{lo}..{hi}" if hi else f"stars:>={lo}"
            for page in range(1, 11):
                time.sleep(2.2)
                d = gh(["search/repositories", "-X", "GET", "-f", f"q={qs} language:{QUERY_LANG.get(lang, lang)} fork:false",
                        "-f", "per_page=100", "-f", f"page={page}", "-f", "sort=stars"])
                for it in d.get("items", []):
                    repos[it["full_name"]] = {"repo": it["full_name"], "lang": lang, "stars": it["stargazers_count"],
                                              "archived": it["archived"], "size_kb": it["size"],
                                              "license": (it.get("license") or {}).get("spdx_id"),
                                              "description": (it.get("description") or "")[:200], "topics": it.get("topics", [])}
                if len(d.get("items", [])) < 100:
                    break
            print(f"{lang} {lo}..{hi}: {n} expected, {len(repos)} listed so far", flush=True)
    (OUT / "repos.json").write_text(json.dumps(sorted(repos.values(), key=lambda r: -r["stars"]), indent=0))
    print(f"{len(repos)} repositories")
    return 0


# ---------- prs ----------

META = """query($owner: String!, $name: String!) { rateLimit { remaining resetAt }
  repository(owner: $owner, name: $name) { diskUsage isArchived primaryLanguage { name } licenseInfo { spdxId }
    pullRequests(states: MERGED) { totalCount } } }"""

SEARCH = """query($q: String!, $after: String, $size: Int!) { rateLimit { remaining resetAt }
  search(query: $q, type: ISSUE, first: $size, after: $after) { issueCount pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest { number mergedAt author { __typename login } changedFiles additions deletions
      reviewThreads { totalCount } } } } }"""

START = datetime(2025, 12, 10).date()
END = datetime(2026, 12, 9).date()


def wait_if_low(rl: dict) -> None:
    if rl["remaining"] < 100:
        reset = datetime.fromisoformat(rl["resetAt"].replace("Z", "+00:00"))
        wait = max(30, (reset - datetime.now(timezone.utc)).total_seconds() + 30)
        print(f"  GraphQL allowance low ({rl['remaining']}); waiting {wait/60:.0f} min", flush=True)
        time.sleep(wait)


PAGE = """query($owner: String!, $name: String!, $after: String, $size: Int!) { rateLimit { remaining resetAt }
  repository(owner: $owner, name: $name) {
    pullRequests(states: MERGED, first: $size, after: $after, orderBy: {field: UPDATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes { number mergedAt updatedAt author { __typename login } changedFiles additions deletions reviewThreads { totalCount } } } } }"""
GIANT = 20000         # repositories with more merged PRs in all are read by date-window search instead
_last_search = [0.0]


def paged_prs(owner: str, name: str, out: list, notes: dict) -> None:
    """Merged PRs newest update first, until the update date falls before the window (a PR merged in the window was
    updated in it). No search, so no search limit."""
    after, size = None, 100
    since = START.isoformat()
    while True:
        args = ["graphql", "-f", f"query={PAGE}", "-f", f"owner={owner}", "-f", f"name={name}", "-F", f"size={size}"] + (["-f", f"after={after}"] if after else [])
        try:
            d = gh(args)
        except GatewayError:
            if size > 10:
                size = max(10, size // 2); continue
            notes["failed_windows"].append("paging"); return
        if "_missing" in d or not (d.get("data") or {}).get("repository"):
            notes["failed_windows"].append("paging"); return
        wait_if_low(d["data"]["rateLimit"])
        conn = d["data"]["repository"]["pullRequests"]; notes["queries"] += 1
        for n in conn["nodes"]:
            if n["updatedAt"][:10] < since:
                return
            if n["mergedAt"] and since <= n["mergedAt"][:10] <= END.isoformat():
                a = n["author"] or {}
                out.append([n["number"], n["mergedAt"][:10], a.get("login"), a.get("__typename"), n["changedFiles"],
                            n["additions"], n["deletions"], n["reviewThreads"]["totalCount"]])
        if not conn["pageInfo"]["hasNextPage"]:
            return
        after = conn["pageInfo"]["endCursor"]


def window_prs(repo: str, lo, hi, out: list, notes: dict) -> None:
    """Every PR of `repo` merged between the dates lo and hi (inclusive), by search; a window with more than
    1,000 results (the search cap) is split in two."""
    span = f"{lo.isoformat()}..{hi.isoformat()}" if hi > lo else lo.isoformat()
    q = f"repo:{repo} is:pr is:merged merged:{span}"
    after, size, first = None, 100, True
    while True:
        args = ["graphql", "-f", f"query={SEARCH}", "-f", f"q={q}", "-F", f"size={size}"] + (["-f", f"after={after}"] if after else [])
        wait = 2.2 - (time.time() - _last_search[0])          # search: at most about 27 a minute
        if wait > 0:
            time.sleep(wait)
        _last_search[0] = time.time()
        try:
            d = gh(args)
        except GatewayError:
            if size > 10:
                size = max(10, size // 2); continue
            notes["failed_windows"].append(span); return
        if "_missing" in d or not d.get("data"):
            notes["failed_windows"].append(span); return
        s = d["data"]["search"]
        wait_if_low(d["data"]["rateLimit"])
        if first and s["issueCount"] > 1000 and hi > lo:
            mid = lo + (hi - lo) // 2
            window_prs(repo, lo, mid, out, notes)
            window_prs(repo, mid + timedelta(days=1), hi, out, notes)
            return
        if first and s["issueCount"] > 1000:
            notes["capped_days"].append({"day": span, "merged": s["issueCount"]})
        first = False
        notes["queries"] += 1
        for n in s["nodes"]:
            if n:
                a = n["author"] or {}
                out.append([n["number"], (n["mergedAt"] or "")[:10], a.get("login"), a.get("__typename"), n["changedFiles"],
                            n["additions"], n["deletions"], n["reviewThreads"]["totalCount"]])
        if not s["pageInfo"]["hasNextPage"]:
            return
        after = s["pageInfo"]["endCursor"]


def one_repo(i: int, n_all: int, r: dict, allow_giant: bool) -> str:
    """Census of one repository; returns "done", "giant" (left for later) or "skipped" (already saved)."""
    path = OUT / "prs" / (r["repo"].replace("/", "__") + ".json")
    if path.is_file():
        return "skipped"
    owner, name = r["repo"].split("/", 1)
    d = gh(["graphql", "-f", f"query={META}", "-f", f"owner={owner}", "-f", f"name={name}"])
    repo = ((d.get("data") or {}).get("repository")) if "_missing" not in d else None
    if not repo:
        path.write_text(json.dumps({**r, "missing": True, "prs": []}))
        return "done"
    meta = {"disk_kb": repo["diskUsage"], "archived": repo["isArchived"], "merged_total": repo["pullRequests"]["totalCount"],
            "primary_language": (repo["primaryLanguage"] or {}).get("name"), "license": (repo["licenseInfo"] or {}).get("spdxId")}
    if meta["merged_total"] > GIANT and not allow_giant:
        print(f"[{i}/{n_all}] {r['repo']}: {meta['merged_total']:,} merged PRs in all; read at the end", flush=True)
        return "giant"
    rows, notes = [], {"failed_windows": [], "capped_days": [], "queries": 0}
    if meta["merged_total"] > GIANT:
        notes["method"] = "date-window search"
        window_prs(r["repo"], START, END, rows, notes)
    elif meta["merged_total"]:
        notes["method"] = "paging"
        paged_prs(owner, name, rows, notes)
    rows = list({x[0]: x for x in rows}.values())      # a PR seen twice is kept once
    path.write_text(json.dumps({**r, **meta, **notes, "complete": not notes["failed_windows"] and not notes["capped_days"],
                                "fields": ["number", "merged", "author", "author_type", "files", "additions", "deletions", "review_threads"],
                                "prs": rows}))
    heavy = sum(1 for x in rows if x[7] >= 4)
    print(f"[{i}/{n_all}] {r['repo']}: {len(rows)} merged PRs, {heavy} with 4+ threads, {notes['queries']} queries"
          + (f", {len(notes['failed_windows'])} windows failed" if notes["failed_windows"] else ""), flush=True)
    return "done"


def cmd_prs(seed: int, limit: int | None, workers: int = 4) -> int:
    """Ordinary repositories first, `workers` at a time, in a seeded random order (so a stopped run is a random
    sample); the giant ones last, one at a time, by paced search."""
    from concurrent.futures import ThreadPoolExecutor
    repos = json.loads((OUT / "repos.json").read_text())
    repos = [r for r in repos if not r["archived"]]
    random.Random(seed).shuffle(repos)
    (OUT / "prs").mkdir(parents=True, exist_ok=True)
    todo = list(enumerate(repos[:limit], 1))
    giants = []
    def run(item):
        i, r = item
        try:
            return item, one_repo(i, len(repos), r, False)
        except Exception as error:  # noqa: BLE001 - one repository's failure must not stop the census
            print(f"[{i}/{len(repos)}] {r['repo']}: FAILED {type(error).__name__}: {str(error)[:150]}", flush=True)
            return item, "failed"
    with ThreadPoolExecutor(workers) as pool:
        for item, status in pool.map(run, todo):
            if status == "giant":
                giants.append(item)
    for i, r in giants:
        try:
            one_repo(i, len(repos), r, True)
        except Exception as error:  # noqa: BLE001
            print(f"[{i}/{len(repos)}] {r['repo']}: FAILED {type(error).__name__}: {str(error)[:150]}", flush=True)
    print("census finished")
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["list", "prs"])
    p.add_argument("--seed", type=int, default=536)
    p.add_argument("--limit", type=int)
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    return cmd_list() if a.step == "list" else cmd_prs(a.seed, a.limit, a.workers)


if __name__ == "__main__":
    sys.exit(main())
