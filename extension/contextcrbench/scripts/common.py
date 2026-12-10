"""Shared helpers for the ContextCRBench investigation: paths, the identifier rule used on AACR in November
(`research_notes/contextcrbench_preprocessing/checks/category_split/arrival.py`, copied so both datasets are
measured the same way), and rough text signals for what kind of comment a reference is."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXT = ROOT / "extension"
DATA = EXT / "data" / "contextcrbench"
RESULTS = EXT / "contextcrbench" / "results"
CCRB_RECORDS = ROOT / "data" / "contextcrbench" / "extracted" / "final_json"   # read only
AACR_SAMPLES = ROOT / "data" / "aacr" / "positive_samples.json"                 # read only
AACR_LEVELS = ROOT / "data" / "aacr_hunk" / "context_levels.jsonl"              # read only
AACR_OUTCOMES = ROOT / "data" / "aacr_hunk_selector_files" / "hunk_outcomes.json"
PILOT = ROOT / "data" / "ccrb_hunk"                                              # read only

# --- identifiers a comment names (the rule of arrival.py, unchanged) ---------------------------------------
STOP = set("this that with from have will should would could when then than them they there their which while where "
           "these those into only also been being does doing done make makes made used using uses value values return "
           "returns function method class variable code line lines file files test tests error errors true false null "
           "none self check checks call calls called name names type types data string number list array object objects "
           "default update updated remove removed added change changed changes consider instead because before after "
           "other others each every case cases same different missing existing current new old".split())


def identifiers(note: str) -> set[str]:
    """Code names in a comment: every word of 4+ characters inside backticks, plus words in the prose that look like
    code (an underscore inside, or a lower-case letter followed by an upper-case one)."""
    ids = set()
    for span in re.findall(r"`([^`\n]{2,120})`", note):
        ids.update(re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}", span))
    plain = re.sub(r"`[^`\n]*`", " ", note)
    ids.update(w for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}", plain) if "_" in w.strip("_") or re.search(r"[a-z][A-Z]", w))
    return {w for w in ids if w.lower() not in STOP}


def word_pattern(word: str) -> re.Pattern:
    return re.compile(r"(?<![A-Za-z0-9_])" + re.escape(word) + r"(?![A-Za-z0-9_])")


def first_place(word: str, places: list[tuple[str, str]]) -> str:
    """The name of the first (narrowest) text in `places` that contains `word`, or "nowhere"."""
    pat = word_pattern(word)
    for name, text in places:
        if text and pat.search(text):
            return name
    return "nowhere"


def named_code_class(ids: set[str], places: list[tuple[str, str]]) -> tuple[str, dict]:
    """Where the code a comment names lives, as one class per comment:
    "no code"   - the comment names no identifier;
    <place>     - every named identifier is in that place or a narrower one, and at least one is exactly there;
    "beyond"    - at least one named identifier is in none of the places (repository, library or prose).
    Also returns the place of each identifier."""
    if not ids:
        return "no code", {}
    where = {w: first_place(w, places) for w in ids}
    if any(v == "nowhere" for v in where.values()):
        return "beyond", where
    order = [name for name, _ in places]
    return max(where.values(), key=order.index), where


# --- rough signals of what kind of comment it is (heuristics, reported as such) ------------------------------
PRAISE = re.compile(r"^\W*(lgtm|nice|great|cool|good|awesome|thanks|thank you|love|neat|perfect|excellent|\+1|👍|💯|🎉|❤)", re.I)
QUESTION_START = re.compile(r"^\W*(why|what|how|is|are|does|do|did|can|could|should|would|will|where|when|which|who|any reason|curious)\b", re.I)
NIT = re.compile(r"^\W*(nit|minor|tiny|optional|small)\b|\bnit\s*:|\(nit\)|\bnitpick", re.I)
POINTER = re.compile(r"^\W*(same|ditto|as above|see above|here too|also here|likewise|same here|same as)\b", re.I)
SUGGESTION = re.compile(r"```suggestion")
ACTED = re.compile(r"\b(done|fixed|addressed|updated|changed|good catch|nice catch|good point|will do|removed|added|renamed|"
                   r"resolved|reverted|fixed it|agreed|makes sense|you'?re right)\b", re.I)
PUSHBACK = re.compile(r"(^\W*no\b|\bnot needed\b|\bno need\b|\bintentional|\bon purpose\b|\bby design\b|\bi don'?t think\b|"
                      r"\bnot necessary\b|\bwon'?t fix\b|\bdisagree\b|\bit'?s fine\b|\bthat'?s fine\b|\bis correct\b|\bis expected\b)", re.I)


def comment_kind(first: str) -> dict:
    text = first.strip()
    return {
        "chars": len(text),
        "praise": bool(PRAISE.match(text)) and len(text) < 60 and "?" not in text,
        "question": "?" in text,
        "question_start": bool(QUESTION_START.match(text)),
        "nit": bool(NIT.search(text)),
        "pointer": bool(POINTER.match(text)) and len(text) < 60,
        "suggestion": bool(SUGGESTION.search(text)),
        "short": len(text) < 20,
    }


def reply_signals(replies: list[str]) -> dict:
    joined = "\n".join(r for r in replies if isinstance(r, str))
    return {"replies": len(replies), "acted": bool(ACTED.search(joined)), "pushback": bool(PUSHBACK.search(joined))}
