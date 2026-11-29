# Fine-tuning the 7B selector on its own Yes/No answer: all 185 AACR pull requests (November 28 to 29, 2026)

**Status: two runs finished on November 29, 2026.** A Qwen2.5-Coder 7B selector, fine-tuned with LoRA on the saved outcome table, ranks the hunks that gain from context better than any selector before it (AUC 0.627 on the label the earlier selectors used, 0.655 on a narrower label, against 0.576 and 0.579 untrained). At the main budget it covers 762 and 765 of the 1,419 reference comments. Random choice with the same budget covers 751.6 on average and 765 at its 95th percentile, so the best selector ties that percentile and does not pass it. The reviewer was not called: training reads only saved results.

This follows the selector results on all 185 pull requests ([selector185_must_fix.md](selector185_must_fix.md)) and the priced loop ([selector_loop_185.md](selector_loop_185.md)). The earlier LoRA attempt, on the first 93 pull requests, is in [selector50_run.md](selector50_run.md).

## 1. What was run

| Part | Choice |
|---|---|
| Pull requests | All 185 buildable AACR-Bench pull requests: 50 repositories, 1,811 reviewed hunks, 1,419 reference comments |
| Model | `Qwen/Qwen2.5-Coder-7B-Instruct`, the untrained selector that was best so far |
| What it reads | The same prompt as when it is asked directly: one line of hunk facts, the diff hunk and the pull request's text, cut to 2,048 tokens, then the question "Would more code likely help the reviewer find real problems in this hunk that it would otherwise miss? Answer with Yes or No only." |
| Score | log P(Yes) − log P(No) at the last token, as for the untrained model. Before any training step the score equals the untrained one (checked on the 1.5B model: correlation 0.9986) |
| What is trained | LoRA adapters only (rank 16, alpha 32, dropout 0.05, on the attention and feed-forward projections); the model's own weights stay frozen |
| Loss | Cross-entropy between the score and the hunk's label, with the rarer yes weighted up |
| Settings | Learning rate 2e-4, 3 passes over the training hunks, batch 4 with 4 accumulation steps, 10% warm-up, bfloat16 |
| Folds | The same five folds of whole repositories as every other selector (fold hash `d9125e9ed7`), so each hunk is scored by a model that never saw its repository. There is no tuning set and no locked test set |
| Seeds | Three. Each seed trains five models, one per fold. The three seeds' scores are averaged by rank |
| Label, run 1 | "Some wider level covers more reference comments than no context": 337 of 1,811 hunks. This is the label of the earlier selectors |
| Label, run 2 | "The function level alone covers more than no context": 179 hunks, all of them among the 337. A yes from the selector buys the function level, so this label matches what the answer is used for |
| Compared with | The untrained 7B model scored in the same run, logistic regression on hunk facts, random choice with the same budget (1,000 orders), cheapest hunks first, each fixed level, and the hindsight choice |
| Hardware and time | One RTX PRO 6000 GPU, about 24 GB of its memory. About 14 minutes per fold (273 steps), 3.5 hours per run |

The reviewer (Qwen3.8-27B) and the judge are not part of this. The labels come from the outcome table that was already saved.

## 2. Ranking

AUC of each selector against the label of its run, with 95% intervals over repositories. 0.5 is a coin flip.

| Selector | Run 1: 337 positive hunks | Run 2: 179 positive hunks |
|---|---|---|
| 7B, fine-tuned (three seeds averaged) | 0.627 [0.593, 0.670] | 0.655 [0.615, 0.705] |
| 7B, each seed alone | 0.628, 0.616, 0.620 | 0.601, 0.665, 0.644 |
| 7B, untrained | 0.576 [0.542, 0.616] | 0.579 [0.538, 0.622] |
| Logistic regression on hunk facts | 0.545 [0.512, 0.579] | 0.574 [0.526, 0.617] |

Fine-tuning raises the AUC by about 0.05 on the first label and 0.08 on the second. The seeds agree closely in run 1 and less in run 2, where there are about half as many positive hunks.

**The label is not what makes run 2 look better.** Scoring each run's saved scores against the other run's label gives:

| Trained on | AUC against the 337 | AUC against the 179 |
|---|---|---|
| The 337 (run 1) | 0.627 | 0.644 |
| The 179 (run 2) | 0.617 | 0.655 |

Each model is a little better on its own label, by about 0.01. The 179 hunks are simply easier to rank than the 337, for the untrained model too. These four numbers are `sklearn.metrics.roc_auc_score` of the `score|LoRA yes/no 7B` column against the `y_wider` and `y_function` columns of the two `llm_oof_scores.csv` files, with no intervals.

## 3. Comments covered with a budget

Hunks are upgraded to the function level in the selector's order until the given share of that level's extra tokens is spent. No context for every hunk covers 742 comments, the function level for every hunk 753, and the hindsight choice 861 to 867. **Bold**: above the 95th percentile of random choice.

| Budget | Untrained 7B | Fine-tuned, 337 label | Fine-tuned, 179 label | Random, average | Random, 95th percentile |
|---|---|---|---|---|---|
| 10% | 752 | **757** | 753 | 746.1 | 755 |
| 20% | **764** | **763** | **769** | 749.1 | 761 |
| 30% (the main budget, cost 1.08) | 757 | 762 | 765 | 751.6 | 765 |
| 40% | 764 | 756 | **770** | 753.9 | 768 |
| 50% | 763 | 760 | 758 | 754.5 | 769 |
| 70% | 760 | 758 | 760 | 755.5 | 768 |

The severity-weighted score tells the same story with fewer passes: the model of run 1 is above random's 95th percentile at the 10% budget only, and the model of run 2 at the 20% budget only. At the main budget the scores are 0.592 and 0.598, against 0.599 for random's 95th percentile.

Paired differences at the main budget, in comments covered, with 95% intervals over repositories:

| Against | Fine-tuned, 337 label | Fine-tuned, 179 label | Untrained 7B |
|---|---|---|---|
| No context for every hunk | +20 [+2, +39] | +23 [+1, +42] | +15 [−2, +31] |
| Function level for every hunk | +9 [−18, +35] | +12 [−11, +34] | +4 [−21, +29] |
| Cheapest hunks first | +4 [−23, +31] | +7 [−20, +30] | −1 [−20, +16] |
| Logistic regression on hunk facts | +23 [+3, +45] | +19 [−4, +39] | +18 [−2, +39] in run 1, +11 [−8, +30] in run 2 |

The untrained 7B model covers 757 comments here and 759 in the earlier write-ups. The earlier number is from the laptop in float16, this one from the GPU in bfloat16; a few hunks near the budget's cut change places.

**Other levels.** Both models were trained for the question of the function level. When their yes buys the file or the callees instead, they are no better than the untrained model, and mostly worse. At the 30% budget: file 743 (run 1) and 746 (run 2) against 752 untrained; callees 756 and 752 against 765.

## 4. What can and cannot be claimed

1. **Can be claimed:** fine-tuning the 7B model on the saved table improves its ranking of the hunks that gain from context, on both labels and with three seeds each.
2. **Can be claimed:** at the main budget the fine-tuned selector covers more comments than no context (the intervals exclude zero for both models), for 8% more cost.
3. **Can be claimed:** it is the best selector so far at the main budget (762 and 765 against 759 for the untrained model on the laptop and 757 in the same run).
4. **Cannot be claimed:** that it beats random choice. At the main budget it ties the 95th percentile at best, and across the six budgets it is above that percentile once or twice.
5. **Cannot be claimed:** that it beats giving every hunk the function level, or cheapest hunks first. Both intervals include zero. It does use 30% of the function level's extra tokens.
6. **Cannot be claimed:** that the narrower label is the reason run 2 does better. Trained on either label, the model ranks the 179 hunks about equally well (Section 2).
7. **Cannot be claimed:** anything about the priced loop with this selector as its first step. That was not simulated.

## 5. Limits

- **One reviewer run.** The labels come from one review per hunk and level. Two runs of the same level already disagree on 6.1% of comments ([aacr_confirmation_run.md](aacr_confirmation_run.md), Section 6), so part of each label is noise.
- **Few positives.** 337 and 179 hunks, split over five folds.
- **Settings were not tuned.** The LoRA settings are the ones the notebook already had; no other learning rate, rank or number of passes was tried.
- **One model size.** Only the 7B model was fine-tuned this way. The earlier LoRA runs (0.5B and 3B, a new classification layer, the first 93 pull requests) reached 0.512 and 0.531.
- **A direct pick among the four levels was not built.** It needs one label per level; the function, file and callees levels have 179, 205 and 212 positive hunks.

## 6. How to reproduce

Inputs are the three files that `scripts/analysis/run_selector185.py inputs` writes under `data/aacr_hunk_selector_files/`. On a machine with one GPU of at least 24 GB:

```bash
# run 1: the label of the earlier selectors
python scripts/analysis/run_selector185.py llm --out results/selector185_llm_yesno \
    --zero-shot-sizes 7 --skip-embeddings --skip-lora --yesno-lora-sizes 7

# run 2: the function label
python scripts/analysis/run_selector185.py llm --out results/selector185_llm_yesno_function \
    --label function --zero-shot-sizes 7 --skip-embeddings --skip-lora --yesno-lora-sizes 7
```

The training is section 11b of `notebooks/selector50_llm_a100.ipynb`, which the script executes. Every seed and fold is cached under the output folder, so a stopped run continues where it stopped. The run needs `torch`, `transformers` and `peft`.

Results: `results/selector185_llm_yesno/` and `results/selector185_llm_yesno_function/` (`llm_auc.csv`, `llm_size_comparison.csv`, `llm_budget_table.csv`, `llm_bootstrap.csv`, `llm_groups.csv`, `llm_oof_scores.csv`, `llm_manifest.json`, `frontier_llm.png`). The training logs are next to them and are not committed.
