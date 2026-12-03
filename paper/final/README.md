# Final report

**The report is `CS536_Final_Report.tex`** (PDF: `CS536_Final_Report.pdf`), with `references.bib` and the figures under `figures/`.
It is the course's final report: 5 to 8 pages in the NeurIPS-style template, unlimited appendix, link to
the repository; content: motivation, methods, main results, experiments, observations, lessons learned.
The main text ends on page 8; references and two appendices follow (12 pages in all).

The first version, `main.tex` with `main.pdf` (November 28 and 29, 2026), was removed on December 3, 2026
because the second version is the report that is handed in. It remains in git history (last at commit `da9f3c4`).
The report was called `main_v2.tex` until December 3, 2026, when it was renamed to match the deck
(`presentations/CS536_Final_Presentation.pptx`); its earlier history is under that name.

## Rules the report follows (Michael, December 3, 2026)

- **Only the final setup and the full dataset.** Every result is on all 185 pull requests. The report
  does not mention earlier setups or partial runs (the first 93 and the other 92 pull requests, one
  request per pull request, the ten-level pilot, the midpoint pilot, the proposal's plan). Those are
  recorded in the documents under `docs/`.
- **Cost is counted in tokens, never in money.** Cost is the input plus output tokens the model server
  counted, over every request made for a hunk, given as a multiple of one review per hunk with no
  context (2.47 million tokens). `token_costs.py` recounts every cost this way from the saved reviews.
  The run records under `docs/` still use the dollar-weighted cost of the analysis scripts, so their
  multiples differ (for example 1.32 there against 1.50 here for the function level).
- **Plain terms.** "Best possible choice" (made with the outcomes known) in place of "oracle"; the loop's
  "threshold" in place of its "price"; the judge is named as Qwen3.8-27B.
- **The introduction** gives what was done before and what the report adds, then the research
  questions (second to last paragraph), then the contributions and results (last paragraph).
- The method states the recall, precision, severity-score and AUC formulas, says that the severity
  weights (5, 2, 0.5) are hyperparameters we chose, describes the outcome table and what it makes
  possible, and summarises the gate's 36 inputs (full list in Appendix A, Table 4).
- The limitations name the time and hardware (one RTX PRO 6000 with 96 GB of video memory, 110 GB of
  system memory) and say that a stronger reviewer, open or closed-weight, can replace the 27B model.
  They also say that the dataset is small and needed a lot of preparation, and that better results
  need more data and time. The preparation steps are listed in Appendix A ("Preparing the data",
  from `scripts/dataset/build_dataset.py`), with what a larger benchmark such as ContextCRBench would
  need on top (from the header of `src/tracer_context/ccrb.py`).
- CodeReviewer is not cited and has no entry in `references.bib`.

Earlier decisions that still hold: the kickoff's "observations" are Section 4.5 (RQ3) and its "lessons
learned" are a paragraph of the conclusion; the wording is plain; references are numbered in order of
citation (`neurips_unsrt.bst`).

## Build

```bash
.venv/bin/python paper/final/token_costs.py      # figures/token_numbers.json: every cost, in tokens
.venv/bin/python paper/final/make_figures.py     # figures/levels.pdf, figures/frontier.pdf, figures/numbers.json
cd paper/final && tectonic CS536_Final_Report.tex   # CS536_Final_Report.pdf; runs BibTeX and the extra passes itself
```

Neither script calls a model. They read the report on all 185 pull requests
(`data/aacr_hunk/outcomes/qwen3.8-27b_aacr-hunk_kept4/confirmation_report.json`, local; only its
full-dataset part is used), the selectors' saved scores and budget table (`results/selector185_llm*/`),
the saved reviews, and the Codex report (`results/codex_blocks/report_1000_hunks.json`). The last build
had no overfull-box warnings. `figures/protocol.pdf` (Figure 1) is a copy of `protocol/protocol_v2.pdf`.

`neurips_2026.sty` is copied unchanged from `docs/report_format/neurips_2026/`. As in the midpoint report,
the style runs in `nonanonymous` mode with line numbers off and the conference notice suppressed; margins
and fonts are untouched. The conference checklist is not included.

## Where each number comes from

| Part of the report | Source |
|---|---|
| Table 1 (recall, precision, severity score), Figure 3 and Table 5 (groups), wording | the `all` part of `confirmation_report.json`; `scripts/analysis/confirmation_run_report.py`; `docs/aacr_confirmation_run.md` |
| Every token count and token multiple (Tables 1, 2, 3, 6, 7, Figure 2 and the text) | `paper/final/token_costs.py`, written to `figures/token_numbers.json` |
| Table 2 (selectors) and the must-fix paragraph | `results/selector185_llm/llm_auc.csv`, `llm_budget_table.csv`; `docs/selector185_must_fix.md` |
| The fine-tuned 7B selector: the first two rows of Table 2, its paragraph in Section 4.2, Table 6 and the appendix paragraphs | `results/selector185_llm_yesno/` (positive label) and `results/selector185_llm_yesno_function/` (function label); `docs/selector_yesno_lora_run.md` |
| Figure 2 and the loop, with both gates (text, Tables 7 and 8) | which hunks are reviewed again and what they cover: `scripts/analysis/selector_loop.py` (`docs/selector_loop_185.md`); the token axis and the equal-token comparisons: `token_costs.py` |
| The gate's inputs (Table 4) | `features` in `scripts/analysis/selector_checks.py` and `gate_inputs` in `scripts/analysis/selector_loop.py` |
| Table 3 (Codex) and the split in Section 4.4 | `results/codex_blocks/report_1000_hunks.json`; `docs/codex_blocks_run.md` |
| Run times (Section 5, Appendix A) | `docs/aacr_confirmation_run.md`, `docs/codex_blocks_run.md`, `docs/selector_yesno_lora_run.md`; the server's memory sizes are as Michael gave them |

## Still provisional

Nothing is waiting on a run. The Codex comparison was stopped on purpose at 1,000 of the 1,811 hunks, a
random sample.

## References

Every entry of `references.bib` was checked against its source page on November 28, 2026: the arXiv
abstract pages for 2601.19494, 2511.07017, 2310.04408, 2203.09095, 2603.27277, 2409.12186, 2309.06180,
2106.09685; the PMLR pages for Repoformer (v235) and Shi et al. (v202); the model card of
`Qwen/Qwen3.8-27B`; and the `openai/codex` repository. Papers are cited by what those pages show. A venue
is given only where the page names one.

The report has no thank-you line, as in the midpoint report. The statement on the use of tools and the
team-contribution lines were confirmed by Michael on November 28, 2026.

## Not claimed

Every number is from a saved result or one of the documents above; the token counts and the equal-token comparisons of the loop were recomputed from the saved reviews on December 3, 2026. The
report does not claim that a selector saves tokens at equal quality, that context improves coverage, or
that the loop's gain comes from the added context. For the fine-tuned selector it does not claim a win
over random choice (it ties the 95th percentile at the main budget), or that the function label is the
reason it does better than the positive label.
