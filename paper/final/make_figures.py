#!/usr/bin/env python3
"""The final report's figures, drawn at the page's size from saved results. Calls no model.

    .venv/bin/python paper/final/token_costs.py      # first: every cost, counted in tokens
    .venv/bin/python paper/final/make_figures.py

Reads the report on all 185 pull requests (data/aacr_hunk/outcomes/.../confirmation_report.json, written by
scripts/analysis/confirmation_run_report.py; only its full-dataset part is drawn), the selectors' budget
table (results/selector185_llm/) and paper/final/figures/token_numbers.json. Cost is input plus output
tokens as a multiple of one review per hunk with no context; no price list is used. Writes
paper/final/figures/levels.pdf, frontier.pdf and numbers.json (the points drawn in frontier.pdf).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/analysis"))

from figure_style import AQUA, BLUE, INK, INK2, MUTED, ORANGE, style  # noqa: E402

OUT = Path(__file__).resolve().parent / "figures"
RUN = ROOT / "data/aacr_hunk/outcomes/qwen3.8-27b_aacr-hunk_kept4"
RESULTS = ROOT / "results/selector185_llm"
NAMES = {"H01_min": "no context", "H02_function": "function", "H03_file": "file", "H04_callees1": "callees"}
SMALL, TINY = 7.5, 6.5


def setup():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": SMALL, "pdf.fonttype": 42, "font.family": "DejaVu Sans"})
    return plt


def levels_figure(report: dict, path: Path) -> None:
    """Each wider level against no context on all 185 pull requests: the change in the share of
    reference comments covered (points of recall), for all comments and by group, with 95% intervals."""
    plt = setup()
    from matplotlib.lines import Line2D
    groups = report["sets"]["all"]["groups"]
    wider = list(NAMES)[1:]
    colors = dict(zip(wider, (BLUE, ORANGE, AQUA)))
    panels = [("by severity", [("all", "all comments"), ("blocking", "blocking"), ("should_fix", "should fix"), ("nit", "nit")]),
              ("by context label", [("Diff Level", "diff level"), ("File Level", "file level"), ("Repo Level", "repository level")])]
    fig, axes = plt.subplots(1, 2, figsize=(5.5, 1.95), facecolor="white", gridspec_kw={"width_ratios": [1, 1]})
    fig.subplots_adjust(left=0.215, right=0.985, top=0.9, bottom=0.3, wspace=0.72)
    for ax, (title, rows) in zip(axes, panels):
        style(ax, "x")
        ax.set_facecolor("white")
        for i, (key, _) in enumerate(rows):
            for j, level in enumerate(wider):
                y = len(rows) - 1 - i + (1 - j) * 0.24
                point, low, high = (100 * v for v in groups[key]["vs_none"][level])
                ax.plot([low, high], [y, y], color=colors[level], linewidth=1.4, zorder=2, solid_capstyle="round")
                ax.plot([point], [y], marker="o", markersize=4.0, color=colors[level], markeredgecolor="white", markeredgewidth=0.7, zorder=3)
        ax.axvline(0, color=INK2, linewidth=0.8, zorder=1)
        ax.set_xlim(-11, 20)
        ax.set_ylim(-0.55, len(rows) - 0.45)
        ax.set_yticks(range(len(rows)), [f"{label} ({groups[key]['n']:,})" for key, label in reversed(rows)])
        ax.tick_params(axis="y", labelsize=SMALL, labelcolor=INK)
        ax.tick_params(axis="x", labelsize=TINY)
        ax.set_title(title, fontsize=SMALL, color=INK2, loc="left", pad=3)
        ax.set_xlabel("change in recall (points)", fontsize=SMALL, color=INK2)
    fig.legend(handles=[Line2D([], [], color=colors[level], linewidth=1.4, marker="o", markersize=4.0, markeredgecolor="white", label=NAMES[level])
                        for level in wider], loc="lower center", ncol=3, frameon=False, fontsize=SMALL, labelcolor=INK2,
               bbox_to_anchor=(0.6, -0.025), handletextpad=0.5, columnspacing=1.6)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def frontier_figure(points: dict, path: Path, size: tuple[float, float] = (5.5, 2.15), random: bool = True, dpi: int | None = None) -> None:
    """Reference comments covered against tokens: the fixed levels, a selector at one budget, the
    loop and the same tokens without its gate, and the two choices made with the outcomes known.
    The report uses the defaults. The talk's appendix slide uses a taller picture without the
    random series (size=(5.5, 2.75), random=False, dpi=576, a .png path)."""
    plt = setup()
    from matplotlib.lines import Line2D
    fig, ax = plt.subplots(figsize=size, facecolor="white")
    fig.subplots_adjust(left=0.085, right=0.625, top=0.97, bottom=0.195)
    style(ax, "y")
    ax.set_facecolor("white")
    for r in points["loop"][1:]:
        if random:
            ax.plot([r["x"], r["x"]], [r["random_mean"], r["random_p95"]], color=MUTED, linewidth=0.9, zorder=2)
            ax.plot([r["x"]], [r["random_mean"]], marker="o", markersize=3.6, color=MUTED, markeredgecolor="white", markeredgewidth=0.6, zorder=3)
        ax.plot([r["x"]], [r["largest"]], marker="D", markersize=4.2, markerfacecolor="none", markeredgecolor=INK2, markeredgewidth=0.9, zorder=6)
    ax.plot([r["x"] for r in points["loop"]], [r["covered"] for r in points["loop"]], color=BLUE, linewidth=1.5, marker="o", markersize=4.6,
            markeredgecolor="white", markeredgewidth=0.8, zorder=5)
    for r in points["loop"][1:]:
        ax.annotate(f"{r['share']:.0%}", (r["x"], r["covered"]), xytext=(-3, 4), textcoords="offset points", ha="right", va="bottom",
                    fontsize=TINY, color=BLUE)
    for level, (x, covered) in points["fixed"].items():
        ax.plot([x], [covered], marker="s", markersize=4.6, color=INK, markeredgecolor="white", markeredgewidth=0.7, zorder=4)
        ax.annotate(NAMES[level], (x, covered), xytext=(-3 if x == 1 else 0, -5), textcoords="offset points", ha="left" if x == 1 else "center",
                    va="top", fontsize=TINY, color=INK)
    b = points["budget"]
    ax.plot([b["x"]], [b["selector"]], marker="^", markersize=8.5, markerfacecolor="none", markeredgecolor=AQUA, markeredgewidth=1.1, zorder=7)
    for x, covered, label in ((b["x"], b["best"], "best possible per-hunk choice"), (points["known"]["x"], points["known"]["covered"], "gate that knows the outcome")):
        ax.plot([x], [covered], marker="*", markersize=8.5, color=ORANGE, markeredgecolor="white", markeredgewidth=0.6, zorder=7)
        ax.annotate(f"{label}: {covered}", (x, covered), xytext=(6, 0), textcoords="offset points", ha="left", va="center", fontsize=TINY, color=INK2)
    ax.set_xlim(0.9, 3.22)
    ax.set_ylim(722, 922)
    ax.set_xlabel("tokens, as a multiple of one no-context review per hunk", fontsize=SMALL, color=INK2)
    ax.set_ylabel("comments covered (of 1,419)", fontsize=SMALL, color=INK2)
    ax.tick_params(labelsize=TINY)
    handles = [Line2D([], [], linestyle="none", marker="s", markersize=4.6, color=INK, label="one fixed level for every hunk"),
               Line2D([], [], linestyle="none", marker="^", markersize=7, markerfacecolor="none", markeredgecolor=AQUA, markeredgewidth=1.1,
                      label="7B selector, 30% budget"),
               Line2D([], [], color=BLUE, linewidth=1.5, marker="o", markersize=4.6, label="loop with the trained gate\n(label: hunks reviewed again)"),
               Line2D([], [], color=MUTED, linewidth=0.9, marker="o", markersize=3.6, label="same tokens at random\n(average to 95th percentile)") if random else None,
               Line2D([], [], linestyle="none", marker="D", markersize=4.2, markerfacecolor="none", markeredgecolor=INK2, label="same tokens, largest hunks first"),
               Line2D([], [], linestyle="none", marker="*", markersize=8.5, color=ORANGE, label="best possible (outcomes known)")]
    fig.legend(handles=[h for h in handles if h is not None], loc="center left", bbox_to_anchor=(0.632, 0.56), frameon=False, fontsize=TINY, labelcolor=INK2, handletextpad=0.6,
               labelspacing=0.9)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, facecolor="white", **({"dpi": dpi} if dpi else {}))
    plt.close(fig)


def main() -> int:
    report = json.loads((RUN / "confirmation_report.json").read_text(encoding="utf-8"))
    tokens = json.loads((OUT / "token_numbers.json").read_text(encoding="utf-8"))
    with (RESULTS / "llm_budget_table.csv").open(newline="", encoding="utf-8") as handle:
        budget = {row["method"]: row for row in csv.DictReader(handle) if row["upgrade_to"] == "H02_function" and row["spend"] == "0.3"}

    hunks = tokens["hunks"]
    fixed = {level: (entry["times_none"], entry["covered"]) for level, entry in tokens["levels"].items()}
    rows = tokens["loop"]["rows"]
    first = rows[0]["cost_per_pr"]                       # one review per hunk with no context, in tokens
    assert rows[0]["start"] == "no context" and rows[0]["policy"] == "no loop"
    plain = [r for r in rows if r["start"] == "no context" and (r["policy"] == "no loop" or "equal_cost" in r)]
    looped = [{"x": r["cost_per_pr"] / first, "covered": r["covered"], "share": r["hunks_with_more"] / hunks,
               "random_mean": r.get("equal_cost", {}).get("random_covered_mean"), "random_p95": r.get("equal_cost", {}).get("random_covered_p95"),
               "largest": r.get("equal_cost", {}).get("largest_first_covered")} for r in plain]
    start = next(r for r in rows if r["start"] == "selector" and r["policy"] == "no loop")
    known = next(r for r in rows if "hindsight" in r["policy"])
    seven = budget["zero-shot 7B"]
    points = {"unit": tokens["unit"] + ", as a multiple of one review per hunk with no context", "fixed": fixed, "loop": looped,
              "budget": {"x": start["cost_per_pr"] / first, "selector": int(seven["covered"]), "random_mean": float(seven["covered_mean"]),
                         "random_p95": float(seven["covered_p95"]), "best": int(budget["hindsight (upper bound)"]["covered"])},
              "known": {"x": known["cost_per_pr"] / first, "covered": known["covered"]}}
    assert start["covered"] == int(seven["covered"]), "the loop's accounting and the notebooks' disagree on the selector's start"

    levels_figure(report, OUT / "levels.pdf")
    frontier_figure(points, OUT / "frontier.pdf")
    (OUT / "numbers.json").write_text(json.dumps(points, indent=1), encoding="utf-8")
    print(json.dumps(points, indent=1))
    print(f"drew {OUT / 'levels.pdf'} and {OUT / 'frontier.pdf'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
