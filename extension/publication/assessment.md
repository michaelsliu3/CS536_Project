# Can this become a conference paper? (December 9, 2026)

**Status: an assessment, not a plan the team has agreed.** It sets the course project (final report in
`paper/final/CS536_Final_Report.tex`) and the ContextCRBench investigation (`extension/contextcrbench/README.md`)
against what comparable accepted papers had and against the venues open between now and September 2027. Deadlines
marked "verified" were read on the venue's own dates page on December 9 to 10, 2026; others are marked.

## Bottom line

- **Most publishable now: an empirical paper**, not a method paper. Its claims: (1) giving an LLM reviewer more code
  per hunk does not raise how many reference comments it finds; it swaps one comment for another (about 1.5 findings
  per hunk at every level, 490 of 1,419 comments found at some levels and not others); (2) one well-formed request per
  hunk finds more than a coding agent on the same model at under 1% of its tokens; (3) learned selectors, including a
  fine-tuned 7B model, rank hunks only a little better than chance, and the reason is measurable (size dominates the
  signal; labels move with any change to the input).
- **Recommended target: ASE 2027 research track, paper due March 10, 2027 (abstract March 4), verified.** About 12
  weeks from now. A short version can go to a workshop first (Section 5).
- **The three things a reviewer would reject on today, and that must be added:**
  1. **More than one reviewer model.** Every number rests on Qwen3.8-27B. Add at least one strong closed model and one
     other open family on the same outcome table.
  2. **A judge checked against people, and a second judge.** The judge is the reviewer's own model; the audits so far
     were done by an LLM reader. Two team members should grade about 200 reference-and-finding pairs (Cohen's kappa),
     and a judge from another model family should rescore the table.
  3. **A second dataset with human-written comments.** AACR-Bench's references are 74% AI-written and edited into one
     style. A second dataset answers "is this an artefact of AACR?".
- **Is ContextCRBench enough?** For the empirical paper, yes: a second pilot of about 200 comment-heavy PRs (about
  600 findings, Section 10 of the ContextCRBench write-up) is enough as the second dataset, and SWE-PRBench (350 PRs,
  CC BY 4.0) is a cheaper alternative or a third. A larger dataset (the full ContextCRBench build or our own crawl) is
  only needed for a *method* paper, and only if the second pilot shows that context helps on human comments. For a
  *dataset* paper ContextCRBench has a blocker: it has no licence, so a cleaned, rebuilt subset cannot safely be
  redistributed without the authors' consent; building our own from GitHub avoids that.

## 1. Venues and deadlines, December 2026 to September 2027

| Venue | Deadline | Status of the date | Pages | What fits | How we would be judged |
|---|---|---|---|---|---|
| ISSTA 2027 research | abstract Jan 8, paper Jan 11, 2027 | verified (researchr dates page) | 10 + refs (ISSTA norm, not checked) | testing and analysis | too soon to add models and judges; weak topical fit |
| ICML 2027 main | abstract Jan 14, paper Jan 22, 2027 | verified (icml.cc dates page) | 8 + refs and appendix | ML methods | expects a method that works; a selector at chance would not pass |
| FSE 2027 industry | Jan 23, 2027 | verified (researchr) | (not checked) | industrial experience | not industry work |
| FSE 2027 tool demos | Jan 26, 2027 | verified | short | a tool | the outcome-table tooling could be a demo; low value |
| ACL 2027 via ARR | ARR Jan 4, 2027 | from ACL's first call, not opened | 8 + refs | NLP evaluation of LLMs | too soon |
| ICLR 2027 workshops | papers about Feb 1, 2027 (suggested date) | from the ICLR workshop call, per search; workshop list not checked | 4 to 8 | early or negative results | fine for a short version; no DL4C at ICLR 2027 found |
| LangCode @ NAACL 2027 | Feb 5, 2027 | from the ACL portal announcement, not opened | (not checked) | language and code | short version |
| FSE 2027 workshops | Feb 11, 2027 | verified (researchr), workshops not listed | short | short version | depends on the workshop |
| FSE 2027 Ideas, Visions and Reflections | Feb 12, 2027 | verified | 4 to 5 (not checked) | a position | could argue "context swaps comments" as a reflection |
| AIware 2027 main track (with FSE 2027) | Feb 26, 2027 | verified (researchr FSE dates page) | (not checked) | AI-ware, AI for SE | good topical fit; less selective than ASE |
| **ASE 2027 research** | **abstract Mar 4, paper Mar 10, 2027** | **verified (researchr)** | 10 + 2 refs (ASE norm, not checked) | empirical SE with LLMs | **main target**; judged on rigour, generality across models, and practical meaning |
| NeurIPS 2027, main and Evaluations and Datasets track | about mid-May 2027 | not announced; 2026 was May 4 and 6 | 9 + refs | E&D: datasets and evaluation methods | a dataset or evaluation-method paper; needs a released dataset |
| EMNLP 2027 via ARR | about late May 2027 | tentative, third-party tracker | 8 + refs | empirical study of LLM behaviour | a fallback for the empirical paper |
| ICSE 2028 research | about summer 2027 | not announced; ICSE 2027 was June 30, 2026, single cycle from 2027 on | 10 + 2 refs | empirical SE | the fallback after ASE |
| MSR 2028 (data showcase, technical) | about Oct to Nov 2027 | not announced; MSR 2027 was Oct 23 and Nov 10, 2026 | 4 (showcase), 10 (technical) | datasets, mining | a dataset paper, if we build our own |

Already passed for this cycle: FSE 2027 research (Oct 2, 2026), MSR 2027 (Oct to Nov 2026), ICLR 2027 main, ICSE 2027
(June 30, 2026), LLM4Code 2027 at ICSE (its pattern is an October deadline; no 2027 call found).

## 2. What comparable accepted or published papers had

| Paper | Venue | Data | Models | Judge or metric checked against people | Human work on the data | Baselines and ablations |
|---|---|---|---|---|---|---|
| ContextCRBench | FSE 2026 Industry | 67,910 entries, 90 repos, 9 languages; experiments on 1,080 | 8: 4 closed (GPT-3.5, GPT-4, GPT-4o, Claude 3.5 Sonnet), 4 open (Codestral 22B, Qwen2.5-Coder 7B, 14B, 32B) | text metrics (ROUGE, edit similarity), no LLM judge | 3 experts checked 300 filter decisions (over 85% agreement) | 8 context combinations per task |
| SWR-Bench | FSE 2026 | 1,000 PRs, 12 Python projects, each checked by hand | mainstream review tools and LLMs (count not checked) | LLM judge reported against human judgement | every PR verified by hand | proposes a multi-review strategy |
| SWE-PRBench | arXiv, March 2026 (venue not found) | 350 PRs from 700 candidates, human comments only | 8 frontier models | primary judge kappa 0.75, second judge 0.62 | selection rules, labels of where the evidence lies | 3 context configurations; "all 8 models degrade" with more context |
| AACR-Bench | arXiv, January 2026 (an ICML 2026 template; acceptance not confirmed) | 200 PRs, 1,505 comments, 50 repos, 10 languages | mainstream LLMs (count not checked) | (not checked) | AI-found comments verified by experts | context levels |
| FineCR | arXiv, December 2026 | 500 comments, 240 PRs, Python | (not checked) | (not checked) | every comment checked by hand | (not checked) |
| Repoformer | ICML 2024 | RepoEval, CrossCodeEval and a new benchmark | several sizes, plus black-box models as plug-ins | exact match and execution, no judge | none needed | always-retrieve and never-retrieve, a learned when-to-retrieve policy |

**Checklist drawn from them:**

1. Several reviewer models (3 to 8), including at least one strong closed model and more than one open family.
2. A judge checked against people (kappa reported) and ideally a second judge from another family; or a metric that
   needs no judge.
3. Human work on the data: verified references, or an audit with agreement numbers.
4. More than one dataset, or one new dataset with a clear construction and release.
5. Context ablations, and baselines that a reader would try first (always / never retrieve, random, a simple rule).
6. Intervals and paired tests; for a "no effect" claim, an equivalence test with a stated margin.
7. A released artefact (code, data or the outcome table) under a clear licence.

## 3. Our evidence against the checklist

| Item | What we have | Gap | Would a reviewer reject on it? |
|---|---|---|---|
| Reviewer models | one: Qwen3.8-27B, thinking off | no closed model, no second family | **Yes**, at ASE or ICSE: the central claim (context swaps comments) may be a property of one model |
| Judge | same model as the reviewer; audits by one LLM reader (judge right on about 88 to 90% of "covered" calls, misses at least 1 to 3%) | no human agreement, no second judge | **Yes**: "the judge grades its own model" is the first objection |
| Human work on the data | AACR's own expert-verified comments; one LLM reader on 50 AACR and 150 ContextCRBench items | no human annotation by us | Likely a weakness, not a reject, if the judge is fixed |
| Datasets | AACR-Bench (185 PRs, 1,811 hunks, 1,419 comments); a 30-PR ContextCRBench pilot (54 comments) | 74% of AACR's comments are AI-written; the pilot is too small | **Yes**, without a second dataset with human comments |
| Context ablations and baselines | four nested levels; fixed levels, random picks (mean and 95th percentile), cheapest-first, hindsight; Codex CLI on 1,000 hunks | Codex ran with thinking off on a model it does not know | No; this is the strongest part. Expect "the agent baseline is weak", so add a note or a small run with thinking on |
| Statistics | intervals over repositories; a confirmation run on a held-back half that did not repeat a first-half gain | no equivalence test for "no gain" | Fixable in days: state a margin (for example ±2 points) and test it |
| Selectors | 13, including a fine-tuned 7B (AUC 0.655, at the edge of random picks) | none beats random choice clearly | Only if framed as a method paper |
| Feedback loop with a gate | simulated on saved reviews; beats the function level at lower cost, but a size rule does almost as well | not run for real; reviews never saw each other | Yes if it is a headline claim; fine as a secondary result |
| Release | public repository with scripts and tests | the outcome table and contexts are git-ignored; AACR's licence allows release (not checked here) | Fixable: release the table |
| Novelty | learned per-hunk context choice for review, the swap mechanism, the token cost of an agent | SWE-PRBench (March 2026) already reports that models degrade with context; ContextCRBench finds code context helps little | Must be addressed head-on: our new parts are the mechanism (swap, not loss), per-hunk selection, and the agent cost |

## 4. Framings, with honest odds

Odds are my rough reading of a first submission with the stated additions, not a measured rate.

| Framing | Venue | Must add | Effort (one person, full-time weeks) | ContextCRBench as is enough? | Odds |
|---|---|---|---|---|---|
| **(a) Empirical: more context swaps comments; one request beats an agent loop** | ASE 2027 (Mar 10); fallback ICSE 2028 or EMNLP 2027; short version at AIware 2027 or an FSE or ICLR workshop | 2 more reviewer models on the outcome table; human-checked judge plus a second judge; a second human-comment dataset (ContextCRBench pilot 2 or SWE-PRBench); same-level repeat control; equivalence tests | 8 to 10 | **Yes**, as the second dataset (about 200 PRs) | ASE main track about 20 to 30%; a workshop 60 to 80% |
| **(b) Dataset: review-time code, human comments, context labels** | NeurIPS 2027 E&D (about May); MSR 2028 (about Oct to Nov 2027) | a clean build at the reviewed commit, a stricter labeller checked by people, a release with a licence | 10 to 16 | **No**: no licence for redistribution; build our own from GitHub (permissively licensed repositories, recent PRs) | 15 to 25% at NeurIPS E&D; higher at MSR's data showcase |
| **(c) Method: the learned selector and the priced loop** | ICSE 2028 or ICML 2027 later cycles | a dataset where context helps (pilot 2 must show a clear gain); training at scale; a real loop run | 12 to 20, and only if the gain appears | **Only after the full build** (about 2,900 comment-heavy PRs) or our own crawl | under 10% today; 20 to 30% if a clear gain appears |
| **(d) Method of evaluation: the offline outcome table** | a workshop, or part of (a) | the table released; a guide | 3 to 4 | n/a | low as a main-track paper alone; good as a section of (a) |

## 5. Recommended path

**Framing (a) at ASE 2027, with a workshop version on the way.**

| By | Milestone |
|---|---|
| Dec 20, 2026 | Fix the claims and the analysis plan in writing (equivalence margins, which models, which judge, which second dataset). Choose two extra reviewers (for example one Claude or GPT model and one non-Qwen open model) |
| Jan 10, 2027 | Outcome table re-run with the two extra reviewers on AACR's 1,811 hunks at the four levels (about 7,244 reviews each), judged by the same judge; repeat control (same level twice) on a sample |
| Jan 24, 2027 | Human judge check: two people grade about 200 pairs; kappa against the judge. Rescore with a second-family judge |
| Feb 7, 2027 | Second dataset: ContextCRBench pilot 2 (about 200 comment-heavy PRs, stricter labeller) or SWE-PRBench; same tables |
| Feb 26, 2027 | Optional: short version to the AIware 2027 main track (verified deadline) or an FSE 2027 workshop (Feb 11) |
| **Mar 4 / Mar 10, 2027** | **ASE 2027 abstract / paper** |
| Jun 10, 2027 | ASE initial notification; a major revision is due Jul 8 |
| Summer 2027 | If rejected: ICSE 2028 (date not yet announced) or EMNLP 2027 via ARR (about late May, tentative) |
| Mid-2027 | In parallel, only if pilot 2 shows a clear gain: the larger build for framing (c), or our own crawl for (b) |

**Costs to plan for:** the closed reviewer model is the one new bill (about 7,244 reviews of 560 to 3,250 input tokens
each, about 16 million input tokens with the review instructions, plus about 3 million output tokens); the second judge adds about as much again; the
server time for the open models follows the course run (about 2 hours of reviews per 2,400 inputs).

## Sources

Venues (read on their own pages, December 9 to 10, 2026): [FSE 2027 dates](https://conf.researchr.org/dates/fse-2027),
[ASE 2027 dates](https://conf.researchr.org/dates/ase-2027), [ISSTA 2027 dates](https://conf.researchr.org/dates/issta-2027),
[ICML 2027 dates](https://icml.cc/Conferences/2027/Dates), [ICSE 2028](https://conf.researchr.org/home/icse-2028) (no dates
yet). From search results, not opened: [MSR 2027 data showcase](https://2027.msrconf.org/track/msr-2027-data-and-tool-showcase-track),
[ICSE 2027 research track](https://conf.researchr.org/track/icse-2027/icse-2027-research-track), [ACL 2027 first call](https://www.aclweb.org/portal/node/14606),
[LangCode 2027](https://www.aclweb.org/portal/node/14625), [ICLR 2027 workshop call](https://iclr.cc/Conferences/2027/CallForWorkshops),
[NeurIPS 2026 E&D call](https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets), [AIware 2027](https://conf.researchr.org/home/aiware-2027).

Papers: [ContextCRBench](https://arxiv.org/abs/2511.07017) (FSE 2026 Industry), [SWR-Bench](https://arxiv.org/abs/2509.01494),
[SWE-PRBench](https://arxiv.org/abs/2603.26130), [AACR-Bench](https://arxiv.org/abs/2601.19494), [FineCR](https://arxiv.org/abs/2612.01019),
[Repoformer](https://proceedings.mlr.press/v235/wu24a.html). Details of model counts for SWR-Bench, AACR-Bench and FineCR
were not checked in the papers themselves.
