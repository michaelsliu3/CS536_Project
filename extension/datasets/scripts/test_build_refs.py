#!/usr/bin/env python3
"""Test build, step 3: write work/references.jsonl (thread id and the hunk GitHub returned with each comment) so the
ContextCRBench pilot's unchanged check (`scripts/dataset/contextcrbench.py check <root>`) can run on the test-build
folder. Reads the cached REST answers of test_build_select.py; no new calls when cached."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gh import ROOT, api  # noqa: E402

OUT = ROOT / "extension" / "data" / "datasets" / "own_pilot"
rows = []
for e in json.loads((OUT / "positive_samples.json").read_text()):
    repo, number = re.search(r"github.com/([^/]+/[^/]+)/pull/(\d+)", e["githubPrUrl"]).groups()
    comments, page = [], 1
    while True:
        s, got = api(f"repos/{repo}/pulls/{number}/comments?per_page=100&page={page}")
        if s != 200 or not got: break
        comments += got
        if len(got) < 100: break
        page += 1
    by_id = {c["id"]: c for c in comments}
    for ref in e["comments"]:
        rows.append({"thread": ref["thread"], "hunk_as_reviewed": by_id[ref["github_comment_id"]]["diff_hunk"]})
(OUT / "work" / "references.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
print(len(rows), "references written")
