#!/usr/bin/env python3
"""Review one change of the benchmark the way the project's pipeline does, in a terminal: the
selector decides how much code the reviewer is shown, the reviewer makes one request, and (with
--judge) the judge checks its findings against the benchmark's comments.

    .venv/bin/python scripts/demo/review_change.py comfyanonymous__ComfyUI__6033__h0001 --judge
    .venv/bin/python scripts/demo/review_change.py <hunk id> --budget 0.4 --judge
    .venv/bin/python scripts/demo/review_change.py <hunk id> --selector untrained
    .venv/bin/python scripts/demo/review_change.py <hunk id> --level H01_min     # no selector: this level

It reuses the run's own code and settings (profile `cloud-hunk-kept` of notebooks/outcome_table.ipynb):
the same saved context levels, review prompt, request, parser, retry rule and judge as
scripts/outcome/run_reviews.py and run_judgments.py. The reviewer and judge calls are real and need
the model server.

The selector step is a lookup. The fine-tuned selector's adapters were not kept, so its score for
the hunk is the saved one of results/selector185_llm_yesno_function/ (made by a model that was
trained without this hunk's repository); `--selector untrained` reads the untrained 7B model's
saved score from the same file. The budget rule is the selector runs' rule: hunks are upgraded
to the function level in the selector's order until a share `--budget` of that level's extra
tokens is spent (notebooks/selector50_llm_a100.ipynb, `upgrade_choice`).

`--contexts FILE` reads the levels from another file in the same format: a smaller one (for
example one pull request's line of data/aacr_hunk/context_levels.jsonl, which starts faster than
the whole file), or the context file of a dataset folder built for a change that is not in the
benchmark (`scripts/dataset/build_dataset.py FOLDER --unit hunk` on a positive_samples.json with
that pull request). Such a change has no saved selector score. Give its score with `--score`
(computed separately with the same question and model as the saved column; it is then ranked
among the benchmark's saved scores and the same budget rule applies), or name the level with
`--level`. `--judge` then reads the comments of that folder's positive_samples.json, and does
nothing when there are none.

    .venv/bin/python scripts/demo/review_change.py psf__requests__1276__h0001 \\
        --contexts data/demo_requests_1276/context_levels.jsonl --selector untrained --score 1.3596
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
import textwrap
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
for folder in (PROJECT_ROOT, PROJECT_ROOT / "scripts" / "outcome"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from run_reviews import make_reviewer  # noqa: E402 - the outcome scripts' own
from src.review_outcomes import backends, table  # noqa: E402
from src.review_outcomes.judge import normalize_separators  # noqa: E402
from src.review_outcomes.profiles import dataset_path, read_notebook_profile  # noqa: E402
from src.review_outcomes.prompts import load_review_prompt  # noqa: E402
from src.review_outcomes.retry import RetryPolicy  # noqa: E402

PROFILE = "cloud-hunk-kept"
BASE, UP = "H01_min", "H02_function"
NAMES = {"H01_min": "the change alone", "H02_function": "its function", "H03_file": "its file", "H04_callees1": "the code it calls"}
SCORES = PROJECT_ROOT / "results" / "selector185_llm_yesno_function" / "llm_oof_scores.csv"
OUTCOMES = PROJECT_ROOT / "data" / "aacr_hunk_selector_files" / "hunk_outcomes.json"
SELECTORS = {"fine-tuned": ("score|LoRA yes/no 7B", "7B code model, fine-tuned (saved score)"),
             "untrained": ("score|zero-shot 7B", "7B code model, untrained (saved score)")}

BOLD, DIM, BLUE, GREEN, YELLOW, RESET = "\033[1m", "\033[2m", "\033[34m", "\033[32m", "\033[33m", "\033[0m"


def say(label: str, text: str = "", color: str = BLUE) -> None:
    print(f"{color}{BOLD}{label:<10}{RESET} {text}", flush=True)


def more(text: str) -> None:
    print(f"{'':<10} {text}", flush=True)


def wrapped(text: str, width: int = 88, indent: str = " " * 11) -> str:
    return "\n".join(textwrap.fill(" ".join(part.split()), width, initial_indent=indent, subsequent_indent=indent)
                     for part in text.strip().split("\n\n"))


def selector_choice(hunk: str, selector: str, budget: float, score: float | None = None) -> dict:
    """Where the saved score puts the hunk, and whether the budget rule reaches it. A hunk without
    a saved score (a change from outside the benchmark) is placed by `score`: its rank is one more
    than the number of saved scores above it, and it is upgraded when the budget, spent on the
    benchmark's hunks in the selector's order, reaches that rank."""
    column = SELECTORS[selector][0]
    with SCORES.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    outcomes = {row["hunk"]: row["levels"] for row in json.loads(OUTCOMES.read_text(encoding="utf-8"))["rows"]}
    ids = [row["hunk"] for row in rows]
    if hunk in ids and score is not None:
        raise SystemExit(f"{hunk} has a saved selector score; --score is for a hunk without one")
    if hunk not in ids and score is None:
        raise SystemExit(f"{hunk} has no saved selector score: give one with --score, or name the level with --level")
    extra = [outcomes[h][UP]["tokens"] - outcomes[h][BASE]["tokens"] for h in ids]
    order = sorted(range(len(ids)), key=lambda i: -float(rows[i][column]))  # stable, as numpy's stable argsort
    limit, spent, reached = budget * sum(max(e, 0) for e in extra) + 1e-9, 0.0, 0
    for i in order:
        spent += extra[i]
        if spent > limit:
            break
        reached += 1
    if score is not None:
        rank = 1 + sum(float(row[column]) > score for row in rows)
        return {"rank": rank, "hunks": len(ids), "reached": reached, "upgrade": rank <= reached, "outside": True}
    rank = order.index(ids.index(hunk)) + 1
    return {"rank": rank, "hunks": len(ids), "reached": reached, "upgrade": rank <= reached, "outside": False}


def references_file(contexts: Path | None, config: dict) -> Path:
    """The comments a review is judged against: the positive_samples.json next to a context file
    given with --contexts when there is one (a dataset folder of its own), else the profile's."""
    own = Path(contexts).resolve().parent / "positive_samples.json" if contexts else None
    return own if own and own.is_file() else dataset_path(config)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("hunk", help="a hunk id of the saved outcome table, e.g. comfyanonymous__ComfyUI__6033__h0001")
    parser.add_argument("--selector", choices=sorted(SELECTORS), default="fine-tuned")
    parser.add_argument("--budget", type=float, default=0.3, help="share of the function level's extra tokens to spend (default 0.3)")
    parser.add_argument("--level", choices=sorted(NAMES), help="skip the selector and review at this level")
    parser.add_argument("--score", type=float, help="the selector's score for a hunk that has no saved one (a change from outside the benchmark)")
    parser.add_argument("--judge", action="store_true", help="check the findings against the benchmark's comments")
    parser.add_argument("--contexts", type=Path, help="a context-levels file to read in place of the profile's")
    parser.add_argument("--out", type=Path, default=PROJECT_ROOT / "data" / "aacr_hunk" / "demo_reviews",
                        help="where the review and judgment records are written")
    args = parser.parse_args(argv)
    started = time.monotonic()
    logging.getLogger().setLevel(logging.ERROR)  # the stages' own log lines stay out of the terminal
    table.log.setLevel(logging.ERROR)

    config = read_notebook_profile(PROFILE)
    contexts = args.contexts or PROJECT_ROOT / config["contexts"]
    cells = {cell.level: cell for cell in table.discover_cells(contexts, [args.hunk], sorted(NAMES))}
    if BASE not in cells:
        raise SystemExit(f"{args.hunk} is not in {contexts}")
    first = cells[BASE]
    title = (first.parts.pr_title or "").strip() if first.parts else ""
    print(f"{BOLD}review-change{RESET} {first.pr.replace('__', '/', 1).replace('__', ' #')}, hunk {int(args.hunk[-4:])}", flush=True)
    say("change", f"{first.file}  lines {first.span[0]} to {first.span[1]}" + (f'  ("{title}")' if title else ""), DIM)
    print(flush=True)

    if args.level:
        level = args.level
        say("1 selector", f"skipped: {NAMES[level]} was asked for")
    else:
        choice = selector_choice(args.hunk, args.selector, args.budget, args.score)
        level = UP if choice["upgrade"] else BASE
        if choice["outside"]:
            say("1 selector", SELECTORS[args.selector][1].replace("(saved score)", f"(score {args.score:+.2f}, given)"))
            more(f"would more code help the reviewer?  it would rank {choice['rank']:,} among the benchmark's {choice['hunks']:,} hunks")
        else:
            say("1 selector", SELECTORS[args.selector][1])
            more(f"would more code help the reviewer?  rank {choice['rank']:,} of {choice['hunks']:,} hunks")
        more(f"a {args.budget:.0%} budget reaches the top {choice['reached']:,}  ->  "
             + (f"{GREEN}{BOLD}yes: show {NAMES[UP]}{RESET}" if choice["upgrade"] else f"{YELLOW}{BOLD}no: send {NAMES[BASE]}{RESET}"))
    cell = cells[level]
    say("2 context", f"{NAMES[level]}: {cell.input_tokens:,} tokens of text"
        + (f"  ({NAMES[BASE]}: {first.input_tokens:,})" if level != BASE else ""))

    spec = config["reviewer"]
    prompt = load_review_prompt(config.get("prompt", "codex"))
    reviewer = make_reviewer(spec)
    say("3 reviewer", f"{spec['model'].split('/')[-1]}, one request ...")
    review = table.run_reviews([cell], reviewer, prompt, args.out, max_input_tokens=spec["max_input_tokens"], force=True,
                               retry=RetryPolicy.from_spec(spec, prompt.follow_up))[0]
    reply = review.get("reply") or {}
    if review["status"] != "ok":
        say("", f"the review failed: {review['status']} {review.get('error', '')}", YELLOW)
        return 1
    findings = review["parsed"]["findings"]
    more(f"{reply.get('prompt_tokens') or cell.input_tokens:,} tokens in with the review instructions, "
         f"{reply.get('completion_tokens'):,} out, {reply.get('seconds')} s  ->  {len(findings)} finding{'s' if len(findings) != 1 else ''}")
    for number, finding in enumerate(findings, 1):
        where = f"line {finding['from_line']}" if finding.get("from_line") else "off the hunk"
        print(f"\n{'':<10} {BOLD}finding {number}{RESET} {DIM}({where}){RESET}", flush=True)
        print(wrapped(finding.get("note") or finding.get("body") or ""), flush=True)

    covered = None
    if args.judge:
        print(flush=True)
        references = table.references_by_entry(references_file(args.contexts, config), [cell])
        on_file = [c for c in references[cell.entry]["comments"]
                   if c.get("note") and normalize_separators(c.get("path")) == normalize_separators(cell.file)]
    if args.judge and not on_file:
        say("4 judge", "no comment to check against on this file: nothing judged", DIM)
    elif args.judge:
        say("4 judge", f"against the benchmark's {len(on_file)} comment{'s' if len(on_file) != 1 else ''} on this file ...")
        judge = backends.judge_caller(make_reviewer(config["judge"]))
        judgment = table.run_judgments([review], references, judge, args.out, force=True)[0]
        covered = judgment["covered"]
        matched = [number for number, r in enumerate(judgment["records"], 1) if r.get("matched_gt_indices")]
        if covered:
            more(f"{GREEN}{BOLD}finding {', '.join(map(str, matched))} matches a benchmark comment{RESET}  "
                 f"({covered} of the {len(on_file)} on this file covered)")
        else:
            more(f"{YELLOW}{BOLD}no finding matches a benchmark comment{RESET}  (0 of the {len(on_file)} on this file covered)")

    print(flush=True)
    total_in = reply.get("prompt_tokens") or cell.input_tokens
    say("done", f"1 reviewer request, {total_in:,} input tokens, {time.monotonic() - started:.1f} s", GREEN)
    summary = {"hunk": args.hunk, "selector": None if args.level else args.selector, "budget": None if args.level else args.budget,
               "score_given": None if args.level else args.score,
               "level": level, "input_tokens": total_in, "output_tokens": reply.get("completion_tokens"),
               "review_seconds": reply.get("seconds"), "seconds": round(time.monotonic() - started, 1),
               "findings": len(findings), "covered": covered}
    table.write_json(args.out / "last_run.json", summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
