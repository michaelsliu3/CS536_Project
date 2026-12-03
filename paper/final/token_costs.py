#!/usr/bin/env python3
"""Every cost figure of the final report, counted in tokens. Calls no model.

    .venv/bin/python paper/final/token_costs.py

The report measures cost as the tokens the model server counted, input plus output, over every
request made for a hunk, and gives it as a multiple of one review per hunk with no context. It
uses no price list. This script recomputes those multiples from the saved reviews:

  - the four fixed levels on all 1,811 hunks,
  - a selector's choice at each budget (the saved out-of-fold scores of the selector runs),
  - the feedback loop with the trained gate, from both starts, and with the 7B model as the gate,
    each next to the same extra tokens spent on second reviews of random hunks and of the largest
    hunks first,
  - Codex CLI against our four levels on the 1,000-hunk sample.

It reuses scripts/analysis/selector_loop.py with every token weighted the same, so the loop's own
decisions (which hunks are reviewed again, what they cover) are those of docs/selector_loop_185.md;
only the cost axis and the equal-cost comparisons change. Writes paper/final/figures/token_numbers.json.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/analysis"))

import selector_loop as loop  # noqa: E402

loop.PRICES = {"input": 1.0, "output": 1.0}          # one token is one token: cost is input plus output tokens

OUT = Path(__file__).resolve().parent / "figures" / "token_numbers.json"
RESULTS = ROOT / "results"
SCORES = {"untrained 7B": ("selector185_llm", "score|zero-shot 7B"),
          "7B fine-tuned, positive label": ("selector185_llm_yesno", "score|LoRA yes/no 7B"),
          "7B fine-tuned, function label": ("selector185_llm_yesno_function", "score|LoRA yes/no 7B")}
SHARES = [0.02, 0.05, 0.1, 0.2]


def scores_of(folder: str, column: str, hunks: list[str]) -> tuple[str, np.ndarray] | None:
    """One selector's out-of-fold score per hunk, from the scores file of its run."""
    path = RESULTS / folder / "llm_oof_scores.csv"
    if not path.exists():
        return None
    with path.open(newline="", encoding="utf-8") as handle:
        lines = list(csv.DictReader(handle))
    if column not in lines[0]:
        print(f"   {folder}: no column {column!r}")
        return None
    by_hunk = {line["hunk"]: float(line[column]) for line in lines}
    return column, np.array([by_hunk[hunk] for hunk in hunks])


def tokens(data: dict, end: np.ndarray, start: np.ndarray | None = None) -> tuple[int, int]:
    """Input and output tokens of the reviews at levels start[h] to end[h] of every hunk."""
    start = np.zeros(len(end), dtype=int) if start is None else start
    total_in = total_out = 0
    for h, row in enumerate(data["reviews"]):
        for k in range(start[h], end[h] + 1):
            total_in += row[k]["in"]
            total_out += row[k]["out"]
    return total_in, total_out


def main() -> int:
    data = loop.load(loop.OUTCOMES, loop.RUN, loop.FOLDS)
    hunks, levels = len(data["hunks"]), data["levels"]
    zero = np.zeros(hunks, dtype=int)
    base = loop.evaluate(data, zero)
    base_in, base_out = tokens(data, zero)
    report: dict = {"hunks": hunks, "prs": data["prs"], "references": data["references"], "unit": "input plus output tokens, as the server counted them"}

    print(f"{hunks:,} hunks, {data['prs']} pull requests, {data['references']:,} reference comments")
    print("\nFixed levels (one review per hunk)")
    report["levels"] = {}
    for k, level in enumerate(levels):
        at = np.full(hunks, k)
        row = loop.evaluate(data, at, at)
        t_in, t_out = tokens(data, at, at)
        entry = {"covered": row["covered"], "recall": row["recall"], "score": row["score"], "input_per_hunk": t_in / hunks, "output_per_hunk": t_out / hunks,
                 "input_per_pr": t_in / data["prs"], "tokens_per_pr": (t_in + t_out) / data["prs"],
                 "times_none": (t_in + t_out) / (base_in + base_out), "times_none_input_only": t_in / base_in}
        report["levels"][level] = entry
        print(f"   {loop.SHORT[level]:11s} covered {entry['covered']:4d}  S {entry['score']:.3f}  input/hunk {entry['input_per_hunk']:8.1f}  output/hunk {entry['output_per_hunk']:6.1f}"
              f"  input/PR {entry['input_per_pr']:9.1f}  tokens x{entry['times_none']:.3f}  (input only x{entry['times_none_input_only']:.3f})")

    print("\nA selector's choice: the hunks it ranks highest get the function level until a share of that level's extra tokens is spent")
    report["selectors"] = {}
    selector = None
    for name, (folder, column) in SCORES.items():
        found = scores_of(folder, column, data["hunks"])
        if found is None:
            continue
        column, score = found
        if name == "untrained 7B":
            selector = score
        entry = {}
        for spend in (0.1, 0.2, 0.3, 0.4, 0.5, 0.7):
            start = loop.selector_start(data["tokens"], score, spend)
            row = loop.evaluate(data, start, start)
            t_in, t_out = tokens(data, start, start)
            entry[str(spend)] = {"covered": row["covered"], "score": row["score"], "upgraded": int((start > 0).sum()),
                                 "times_none": (t_in + t_out) / (base_in + base_out), "times_none_input_only": t_in / base_in}
        report["selectors"][name] = {"column": column, "budgets": entry}
        at = entry["0.3"]
        print(f"   {name:32s} ({column}) at 30%: {at['upgraded']} hunks at the function level, covered {at['covered']}, S {at['score']:.3f}, "
              f"tokens x{at['times_none']:.3f} (input only x{at['times_none_input_only']:.3f})")

    # The best possible choice at the same budget (865 comments, results/selector185_llm/llm_budget_table.csv)
    # spends the same share of the function level's extra tokens, so it has the same multiple as the rows above.

    print("\nThe loop, cost in tokens (trained gate)")
    plain = loop.build_report(data, SHARES, selector=selector, selector_name="untrained 7B", spend=0.3)
    report["loop"] = plain
    first = base["cost_per_pr"]
    per_comment = (base_in + base_out) / base["covered"]
    for r in plain["rows"]:
        line = (f"   {r['start']:10s} {r['policy'][:58]:58s} again {r['hunks_with_more']:5d} extra {r['extra_requests']:5d} covered {r['covered']:4d} S {r['score']:.3f}"
                f" tokens x{r['cost_per_pr'] / first:.3f}")
        if "equal_cost" in r:
            e = r["equal_cost"]
            line += f" | random {e['random_covered_mean']:.1f} (p95 {e['random_covered_p95']:.0f}), as good {e['random_as_good']:.0%} | largest {e['largest_first_covered']}"
            if r["start"] == "no context":
                extra_tokens = (r["cost_per_pr"] - first) * data["prs"] * 1e6
                gained = r["covered"] - base["covered"]
                r["tokens_per_extra_comment_times_first_pass"] = extra_tokens / gained / per_comment
                r["new_comments_per_extra_review"] = gained / r["extra_requests"]
                line += f" | extra comment costs x{r['tokens_per_extra_comment_times_first_pass']:.2f} a first-pass one"
        print(line)

    gate_file = RESULTS / "selector185_llm" / "gate_llm_scores.csv"
    if gate_file.exists():
        print("\nThe loop with the 7B model as the gate")
        given = loop.build_report(data, SHARES, gate=loop.read_gate(gate_file, data), gate_name="7B model asked")
        report["loop_7b_gate"] = given
        for r in given["rows"]:
            if "equal_cost" in r:
                e = r["equal_cost"]
                print(f"   {r['policy'][:58]:58s} again {r['hunks_with_more']:5d} extra {r['extra_requests']:5d} covered {r['covered']:4d} tokens x{r['cost_per_pr'] / first:.3f}"
                      f" | random {e['random_covered_mean']:.1f}, as good {e['random_as_good']:.0%} | largest {e['largest_first_covered']}")

    codex_file = RESULTS / "codex_blocks" / "report_1000_hunks.json"
    if codex_file.exists():
        print("\nCodex CLI against one request per hunk, 1,000 hunks")
        saved = json.loads(codex_file.read_text(encoding="utf-8"))
        n = saved["hunks"]
        codex = saved["levels"]["C01_codex_hunk"]
        codex_total = codex["prompt_tokens"] + codex["output_tokens"]
        report["codex"] = {}
        for name, row in saved["levels"].items():
            total = row["prompt_tokens"] + row["output_tokens"]
            entry = {"requests_per_hunk": row["requests"] / n, "input_per_hunk": row["prompt_tokens"] / n, "output_per_hunk": row["output_tokens"] / n,
                     "tokens_per_hunk": total / n, "new_input_per_hunk": row["new_input_tokens"] / n, "covered": row["covered"], "off_hunk": row["off_hunk"],
                     "codex_times_this": codex_total / total, "this_share_of_codex": total / codex_total,
                     "codex_new_tokens_times_this": (codex["new_input_tokens"] + codex["output_tokens"]) / total}
            report["codex"][name] = entry
            print(f"   {name:15s} requests {entry['requests_per_hunk']:5.1f}  input {entry['input_per_hunk']:9.0f}  output {entry['output_per_hunk']:6.0f}  total {entry['tokens_per_hunk']:9.0f}"
                  f"  new input {entry['new_input_per_hunk']:8.0f}  covered {entry['covered']}  Codex uses x{entry['codex_times_this']:.1f} (this is {entry['this_share_of_codex']:.2%} of Codex;"
                  f" counting only Codex's new input x{entry['codex_new_tokens_times_this']:.1f})")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1, default=float), encoding="utf-8")
    print(f"\nwrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
