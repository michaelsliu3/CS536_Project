# Code review datasets besides ContextCRBench: a literature scan (December 9, 2026)

Read from each benchmark's paper (arXiv abstract and HTML) and, where one exists, its dataset card or repository.
Anything not read from a primary source is marked **(not verified)**. Nothing here was downloaded.

## What we need, as the yardstick

1. Real pull requests with **line- or hunk-level** review comments, preferably **written by people**.
2. The code **as the reviewer saw it**: the commit the comment was made on can be checked out, or the dataset stores it.
3. **Enough comments per PR** (AACR-Bench has about 7.7; ContextCRBench about 2.1).
4. Several languages; a licence that allows research use.
5. Ideally a label of **what context a comment needs** (diff, file, other files).
6. Recent PRs, so the reviewer model is less likely to have seen them.

## ContextCRBench: what happened since November 2025

- **Venue:** accepted to the FSE 2026 Industry Track (the first author says so in issue #2, and the paper is listed on the FSE 2026 industry-papers page). arXiv v2 is dated December 30, 2025; no later version.
- **Issue #1 (Hugging Face release):** a Hugging Face staff member offered to host the data. The owner closed the issue and answered that they had not used Hugging Face before and that the data can be downloaded from Google Drive. **No Hugging Face release.**
- **Issue #2 (which entries belong to which task):** a user noted that the 67k released entries carry no task marks. The owner answered that the split "primarily hinges on whether the data is Merged": unmerged entries go to defect localisation and comment generation. No split files were released; the owner points to the raw data "for flexibility" and adds that they "may have misremembered some specific details".
- **Citations found:** FineCR (arXiv 2612.01019, December 1, 2026) cites it as "Hu et al., 2026" and lists two weaknesses: it "provides no labels", and it "removes comments whose commented lines are changed by a later commit". A 2026 Medium post comparing code review benchmarks summarises it without new findings. No paper that re-uses or audits the data was found.
- **No newer data version** was found on arXiv, GitHub or Hugging Face.

## Candidates

| Benchmark | What it is | Size | Languages | Dates | Where the comments come from | Code at review time | Labels | Licence | Fit for us |
|---|---|---|---|---|---|---|---|---|---|
| **AACR-Bench** (arXiv 2601.19494, Jan 2026), for reference | Repository-level review benchmark | 200 PRs, 1,505 comments, 50 repos | 10 | 2025 PRs (from our own copy) | PR comments plus AI-found issues, "AI-assisted, expert-verified" | Repository with full cross-file context | 4 issue categories, context level | Stated in its repo **(not verified here)** | What we used: dense, but three quarters AI-written and small |
| **ContextCRBench** (arXiv 2511.07017) | Comment-level benchmark with issue, PR text and enclosing function | 67,910 entries, 90 repos (99 in the release) | 9 (10 in the release) | Since 2021 in the paper; 2013-2025 in the release | Human GitHub review comments, rule and GPT-4o filtered | No: stores the PR's final state | None | **Not stated** (no LICENSE file) | Only large human-comment source; needs rebuilding at the reviewed commit |
| **SWE-PRBench** (arXiv 2603.26130, Mar 2026) | PR review benchmark against human feedback, with three frozen context configurations | 350 PRs, 65 repos; at least 2 substantive comments per PR | Python 242, JavaScript 37, Go 35, TypeScript 21, Java 15 PRs | A six-month window before the freeze date (exact months **not verified**) | Human initiating comments only, at least 10 words, about specific code, no praise; bots and AI-pattern comments filtered | Base and head commit SHAs "pinning the exact file state at review time" (whether comments on earlier commits are handled **not verified**) | Per PR: where the evidence lies, Type1 Direct / Type2 Contextual (same file) / Type3 Latent (other files), derived automatically from each comment's `is_in_diff` | CC BY 4.0 | **Best complement:** a clean, recent, human-only test set with a context-location label and context configs like our levels |
| **FineCR** (arXiv 2612.01019, Dec 1, 2026) | Review generation and resolution on the same comments | 500 comments, 240 PRs, 349 review rounds, 10 repos | Python only | SWE-bench test-split PRs | Human comments, LLM pipeline then every output manually verified; each requests a change and is traced to the commit that resolved it | **Yes:** the head commit of each review round, "the code that the reviewer saw" | 14 fine-grained criteria in 5 categories (Google, Microsoft, Swimm guidelines) | Data release location and licence **not verified** (arXiv licence only) | **Highest reference quality**, exactly our unit; small and Python only |
| **ReviewBench** (GitHub, Jan 2026) | Open benchmark for AI review agents, public leaderboard | 219 PRs, 187 repos; 2,591 true-positive findings (about 12 per PR) | 19 (TypeScript 68, Python 41, C# 25, Go 19, JavaScript 15 PRs, others) | **Not verified** | Golden findings mostly from LLM review agents (54%) and "ccr" (44%); **human review comments 1.6%**; every finding re-labelled by senior engineers (96.6% agreement) | Yes: mirror repositories keep every task's base and head commits | Severity (high, medium, low), category | MIT | Dense and multi-language, but **AI-sourced like AACR**; useful as an extra test set, not to fix AACR's AI-comment problem |
| **SWR-Bench** (arXiv 2509.01494, v2 Jun 2026; FSE 2026) | PR-level review with the whole repository | 1,000 PRs: 500 with issues, 500 clean | Python (12 SWE-bench projects) | **Not verified** | Issues extracted from review discussions by an LLM, verified manually per PR | Repository snapshot and all commits of the PR | 11 change types | Paper CC BY 4.0; data in an anonymous repository (licence **not verified**) | PR-level, Python only; its clean PRs are a useful false-positive check |
| **CodeFuse-CR-Bench** (arXiv 2509.14856, Sep 2025) | Repository-level, end-to-end review | 601 instances, 70 projects | Python | **Not verified** | Comments chosen by heuristic rules | Repository state, issue and PR details | PR problem domain (9) | **Not verified** | Python only; heuristic references |
| **CodeReviewer** (Microsoft, FSE 2022; Zenodo record 6900648) | Pre-training and fine-tuning data for quality estimation, comment generation, refinement | Large (hundreds of thousands of hunks, exact counts **not verified**) | 9 | Before 2022 | Human GitHub review comments, lightly filtered | **No:** only the old file and the diff hunk; no repository or commit | Needs-comment (quality estimation) | Model is Apache-2.0; dataset licence **not verified** | Large but no repository state, older, noisy; not usable for context levels |
| **CodeReviewQA** (ACL Findings 2025) | Multiple-choice probes of understanding a review comment, for code refinement | 900 examples, 100 per language | 9 | **Not verified** | Human comments, manually curated | Pre- and post-review code of the hunk | Change type | MIT (gated) | Different task (acting on a comment), not writing one |
| **CR-Bench / CR-Bench-v2** (arXiv 2611.02566, Nov 2026) | SWE-bench issues recast as PR review tasks | 584 instances (174 verified) | Python | SWE-bench | Known defects from SWE-bench issues, not review comments | Full repository | Bug category, impact, severity | **Not verified** | Defect detection, not human review comments |
| **c-CRAB** (arXiv 2603.23448, Mar 2026) | Agent review benchmark judged by tests generated from human reviews | **Not verified** | **Not verified** | 2026 | Human reviews turned into tests | **Not verified** | None stated | **Not verified** | Evaluates agents by tests; not a comment-matching set |
| **GoodCodeBench** (arXiv 2612.07307, Dec 2026) | Agents edit code to address maintainability review comments | 100 tasks, 91 repos | 13 | **Not verified** | One real human review comment per task | Offline Docker images without later history | Maintainability dimension | **Not verified** | Resolution, not raising comments |

## Reading

- **No dataset combines ContextCRBench's scale with code at review time and context labels.** ContextCRBench is still the only large, multi-language, human-written source. The others that have the reviewed code (FineCR, SWE-PRBench, ReviewBench, SWR-Bench) have 200 to 1,000 PRs.
- **Two independent results agree with ours that more code context does not help.** SWE-PRBench reports that all 8 models "degrade monotonically" from diff-only to full context, driven by a "collapse of Type2_Contextual issue detection" when file content is added. ContextCRBench's own ablation finds issue and PR text helps more than the enclosing function.
- **Context-need labels exist in two places besides AACR-Bench:** SWE-PRBench's per-PR Type1/2/3 (from whether the human comment's line is inside the diff), and AACR-Bench's per-comment context level. FineCR's 14 criteria describe the concern, not the context.

## Sources

- ContextCRBench: [arXiv 2511.07017](https://arxiv.org/abs/2511.07017), [FSE 2026 industry page](https://conf.researchr.org/details/fse-2026/fse-2026-industry-papers/33/Benchmarking-LLMs-for-Fine-Grained-Code-Review-with-Enriched-Context-in-Practice), [issue #1](https://github.com/kinesiatricssxilm14/ContextCRBench/issues/1), [issue #2](https://github.com/kinesiatricssxilm14/ContextCRBench/issues/2), [Medium comparison of 2026 benchmarks](https://medium.com/@codzee.io/we-compared-the-public-ai-code-review-benchmarks-from-2026-methodology-datasets-metrics-and-269dd35637a6)
- [AACR-Bench, arXiv 2601.19494](https://arxiv.org/abs/2601.19494)
- [SWE-PRBench, arXiv 2603.26130](https://arxiv.org/abs/2603.26130) and [dataset card](https://huggingface.co/datasets/foundry-ai/swe-prbench/blob/main/README.md)
- [FineCR, arXiv 2612.01019](https://arxiv.org/abs/2612.01019)
- [ReviewBench repository README](https://raw.githubusercontent.com/review-bench/ReviewBench/main/README.md) and [GitHub blog post](https://github.blog/ai-and-ml/github-copilot/reviewbench-an-open-benchmark-for-ai-code-review/)
- [SWR-Bench, arXiv 2509.01494](https://arxiv.org/abs/2509.01494)
- [CodeFuse-CR-Bench, arXiv 2509.14856](https://arxiv.org/abs/2509.14856)
- [CodeReviewer README](https://raw.githubusercontent.com/microsoft/CodeBERT/master/CodeReviewer/README.md)
- [CodeReviewQA dataset card](https://huggingface.co/datasets/Tomo-Melb/CodeReviewQA)
- [CR-Bench-v2, arXiv 2611.02566](https://arxiv.org/abs/2611.02566)
- [c-CRAB, arXiv 2603.23448](https://arxiv.org/abs/2603.23448)
- [GoodCodeBench, arXiv 2612.07307](https://arxiv.org/abs/2612.07307)
