"""Read-only GitHub API helper for the own-dataset measurement: `gh api` with a pause between search calls
(30 a minute) and a count of core calls; answers are cached on disk so nothing is asked twice."""
from __future__ import annotations
import hashlib, json, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "extension" / "data" / "datasets" / "github_sample" / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
CALLS = {"search": 0, "core": 0}
_last_search = [0.0]

def api(path: str, search: bool = False):
    """(status, json). Cached by path. 404/422 return (404, None)."""
    key = hashlib.sha1(path.encode()).hexdigest()
    f = CACHE / f"{key}.json"
    if f.is_file():
        d = json.loads(f.read_text())
        return d["status"], d["body"]
    if search:
        wait = 2.2 - (time.time() - _last_search[0])
        if wait > 0:
            time.sleep(wait)
        _last_search[0] = time.time()
    for attempt in range(4):
        r = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github+json", path], capture_output=True, text=True, timeout=120)
        CALLS["search" if search else "core"] += 1
        if r.returncode == 0:
            body = json.loads(r.stdout) if r.stdout.strip() else None
            f.write_text(json.dumps({"path": path, "status": 200, "body": body}))
            return 200, body
        err = r.stderr
        if "HTTP 404" in err or "HTTP 422" in err or "HTTP 409" in err or "HTTP 451" in err:
            f.write_text(json.dumps({"path": path, "status": 404, "body": None, "error": err[:300]}))
            return 404, None
        if "rate limit" in err.lower() or "HTTP 403" in err or "HTTP 429" in err:
            time.sleep(30 * (attempt + 1))
            continue
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"gh api {path} failed: {err[:300]}")

def remaining():
    r = subprocess.run(["gh", "api", "rate_limit", "--jq", ".resources.core.remaining"], capture_output=True, text=True)
    return int(r.stdout.strip())
