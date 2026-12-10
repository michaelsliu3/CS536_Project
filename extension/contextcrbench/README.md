# Is ContextCRBench a better dataset than AACR-Bench? (December 9, 2026)

**Status: research only.** Nothing new was reviewed or judged; no model server was used. The numbers come from
read-only passes over the local copy of ContextCRBench (all 68,938 records), the 30-PR pilot of November 20 to 21
(reviews and judging already saved), the finished AACR-Bench run (185 PRs), GitHub lookups of PRs (read only), the
paper and its repository, and three audits done by reading. Scripts and small results are in this folder; large
derived files are in `extension/data/contextcrbench/` (git-ignored).

## Summary

- **ContextCRBench fixes two of AACR-Bench's problems:** size (58,340 comment threads against 1,419 references) and
  AI-written references (all of its comments were written by people).
- **It brings problems of its own:** more than a third of its threads are not review findings (by reading), it has 2.1
  threads per PR against 7.7, it stores code after the review, it has no labels, and its PRs are older.
- **It does not change the method's problems:** the reviewer still writes about 1.5 findings per hunk whatever it is
  shown, and few comments (about 9% of threads) hinge on code that the function, file or callees levels add. Most
  comments that need more than the hunk need callers, conventions or other files.
- **The one open question with a hint of good news:** on the 30-PR pilot, the wider levels raise recall by +5.6 points
  (AACR: +0.6), and the judge's errors do not explain it. But that rests on 54 references (interval −3 to +15).
- **Recommendation:** before any large build, a second pilot of about 200 comment-heavy PRs (about 600 findings) to
  measure that gain to ±3 points, with a stricter labeller checked against the 150 threads read here. If the gain is
  real, ContextCRBench is worth building at scale; if not, a new dataset alone will not rescue the selector, and the
  levels themselves need to change (Section 10).

## 1. What ContextCRBench is

**The paper** (arXiv 2511.07017, "Benchmarking LLMs for Fine-Grained Code Review with Enriched Context in
Practice", v1 November 10, 2025, v2 December 30, 2025):

- 90 repositories, ten per language in nine languages, chosen among the 100 most-starred per language, with over
  5,000 issues and PRs; crawled in April 2025; PRs and issues created since January 2021 "to mitigate the risk of
  overlap with the models' pre-training corpora".
- 153.7k issues and PRs in, 67,910 entries out. Filters: merged PRs and closed issues only, size under 1 MB, bot
  comments removed, documentation-only files removed, comments whose position in the final diff is null removed, then
  an LLM (GPT-4o is named as an example) that drops low-quality comments ("LGTM", generic talk). Three experts checked
  300 of the LLM's decisions: over 85% agreement. No counts per filter stage are given.
- Each entry ties one line-level review comment to its diff hunk, with "textual context" (the linked issue and the
  PR's title and description) and "code context" (the smallest enclosing function, method or class, before and after
  the change, found with Tree-sitter).
- Three tasks: hunk-level quality estimation (QE, all 67,910 entries), line-level defect localization (DL) and review
  comment generation (RCG), 13,512 entries each. The QE target is whether the PR was merged (balanced merged and
  unmerged within each group), not whether the hunk drew a comment. Experiments use a 1,080-entry subset.
- **Its own result on context** (Tables 5 to 7): textual context helps much more than code context. For comment
  generation, the closest task to ours, adding the enclosing code before and after the change raises the closed
  models' average ROUGE-1 from 17.72 to 18.09 (+2.1% relative) and the open models' from 14.70 to 15.11 (+2.8%);
  issue and PR text add +5.7% and +8.5%. For defect localization the open models get worse with any code context
  (Pass@1 −3.8% to −8.7% relative). The paper reads this as models "more susceptible to the noise introduced by
  longer contexts".
- Released on Google Drive through https://github.com/kinesiatricssxilm14/ContextCRBench (18 commits, last on
  February 27, 2026; no licence file; two closed issues: a Hugging Face release request and a question about how the
  tasks' data are divided). The paper's text has several internal inconsistencies (2.7 million against 153.7k issues
  and PRs; "merged only" against unmerged entries used for DL and RCG).

**The local copy differs from the paper:** 68,938 records, 99 repositories, a tenth language (Ruby, which the
repository's README says was "not used in the paper"), 5,735 unmerged PRs, and 12,755 of 58,340 threads (22%) made
before 2021.

## 2. AACR-Bench's problems, sorted

The final report and the November notes name these problems. Some belong to the dataset and could change with a new
one; others belong to the method (the reviewer, the judge, the per-hunk label) and travel with us to any dataset.

| AACR-Bench problem | Belongs to | On AACR-Bench | On ContextCRBench | Verdict |
|---|---|---|---|---|
| Too small to train a selector | dataset | 185 PRs, 1,419 references, 337 positive hunks | 58,340 threads; about 6,500 findings from comment-heavy PRs after the rebuild, about 11,000 with GitHub's unlisted threads (Section 8) | **Solved**, at a building and labelling cost |
| References mostly written by AI tools, all edited into one style | dataset | 1,057 of 1,419 by AI tools; the human ones read like edited text | All by people, raw review threads | **Solved**, but raw threads bring the next row |
| References that are not review findings | dataset | 4% by reading | 37% by reading: answered questions, the author's own notes, withdrawn or refuted remarks (Section 4b) | **Worse**; needs the GitHub lookup and a stricter labeller |
| Few references per PR | dataset | 7.7 per PR | 2.1 per PR; 3.4 on comment-heavy PRs after the rebuild, 5.8 with unlisted threads | **Worse**; partly fixed by choosing PRs |
| Few comments hinge on code our levels add | dataset and levels | named code: about 9%; by reading 9% of findings fully, 7% partly | named code: about 7%; by reading 15% of findings fully, 7% partly (about 9% of threads) | **About the same** |
| More context does not raise recall | both | +0.6 points [−1.5, +2.6] | Pilot +5.6 [−3.3, +14.7], kept after judge correction (+4.9 to +10.5) | **Open**: the one hint of a difference, 54 references |
| The reviewer writes about 1.5 findings per hunk whatever it sees, so context swaps comments | method | 1.53 / 1.50 / 1.50 / 1.51 | 1.58 / 1.57 / 1.52 / 1.43 | **Same** |
| The per-hunk label is noisy (runs disagree on 6.1% of comments, levels on 15.2%) | method | measured on 5 PRs | not measured | **Expected the same** |
| The judge is the reviewer's own model | method | 90% of "covered" calls right | 88% right; misses at least 3% | **Same**, and not the cause of either result |
| No labels for comment kind, context or severity | dataset | the benchmark's own context and category labels | none; our labeller needed | **Worse** |
| Code at review time | dataset | the reviewed commit is given | stores the PR's final state; the rebuild loses 28 to 30% of threads (Section 8) | **Worse**, handled by the pilot pipeline |
| The reviewer may have seen the PRs | dataset | 2025 PRs | 22% of threads before 2021, 19% from 2024 and 2025 | **Worse** |
| "No reference" does not mean nothing to find | dataset | several sources per PR | only part of the review is listed (3.4 of 5.8 threads on the chosen commit); one human reviewer | **Worse** for precision; recall still works |
| Comments whose line changed later are missing | dataset | (not applicable) | removed by the benchmark's filter, so fixed defects are under-represented | **New** |

## 3. Size and density

ContextCRBench is large but thin: most PRs carry one comment thread.

| | AACR-Bench | ContextCRBench |
|---|---|---|
| PRs | 196 (185 buildable) | 27,651 |
| Reference comments (distinct threads) | 1,506 (1,419 on built PRs) | 58,340 |
| References per PR, mean / median | 7.7 / 6 | 2.1 / 1 |
| Commented files per PR, mean | 3.4 | 1.5 |
| Commented hunks per PR, mean | (not counted) | 1.7 |

Keeping only comment-heavy PRs brings the density close to AACR's and still leaves far more data:

| PRs with at least | PRs | Threads | Mean threads per PR | Repositories |
|---|---|---|---|---|
| 1 thread | 27,651 | 58,340 | 2.1 | 99 |
| 3 | 5,906 | 31,173 | 5.3 | 93 |
| 4 | 3,550 | 24,105 | 6.8 | 86 |
| 6 | 1,606 | 15,609 | 9.7 | 74 |
| 10 | 508 | 7,921 | 15.6 | 52 |

The PRs with four or more threads are 23% Go, 18% Python, 18% C#, about 10% each C, C++, Rust and Java, and 3%
each JavaScript and TypeScript. These are threads before the rebuild; Section 8 gives what survives it.

## 4. What kind of comments they are

AACR-Bench's references are polished statements of a problem; even the ones it marks as written by people read like
edited text ("The `_validate_input` method incorrectly rejects dictionary inputs despite ..."). ContextCRBench's are raw
review comments.

| Share of references | AACR, all (1,383) | AACR, by people (357) | ContextCRBench, all threads (58,340) | Pilot (54) |
|---|---|---|---|---|
| Median length (characters) | 276 | 205 | 106 | 109 |
| Contain a question mark | 4.9% | 0.3% | 42.0% | 42.6% |
| Start like a question ("why", "can", "should" ...) | 0.4% | 0.0% | 21.9% | 14.8% |
| Have a suggestion block | 18.9% | 0.0% | 7.1% | 14.8% |
| Under 20 characters | 0.0% | 0.0% | 5.1% | 11.1% |

Rough signals over all ContextCRBench threads (regular expressions in `scripts/common.py`, so only indicative): 1.2%
praise, 1.2% pointers such as "same as above", 2.7% marked as nits, 60.5% have a reply, and in 19.7% a reply
signals the point was taken ("done", "fixed", "good catch"), in 5.7% that it was pushed back. ContextCRBench's own
LLM filter already removed some of this; our labeller still called 15 of the pilot's 54 comments "not a finding"
(praise, "As above.", questions the thread settles). Section 4b checks these rates by reading.

### 4b. Read by hand: 150 ContextCRBench threads and 50 AACR references

One reader read a seeded sample (15 threads per language; 25 human and 25 AI AACR references) under one rubric. The
full method, counts and examples are in [results/hand_audit.md](results/hand_audit.md). It is one reader with no second
annotator.

| | ContextCRBench (150) | AACR-Bench (50) |
|---|---|---|
| A review finding | **57.3%** [49.3, 65.0] | **86.0%** [73.8, 93.0] |
| Not a finding | **36.7%** [29.4, 44.6] | 4.0% [1.1, 13.5] |
| Unclear | 6.0% | 10.0% |
| Findings that need more than the hunk | 44.2% [34.2, 54.7] | 34.9% [22.4, 49.8] |
| Findings our levels (function, file, callees) would help with: fully / partly | 15.1% / 7.0% | 9.3% / 7.0% |

- **More than a third of ContextCRBench's threads are not findings**: questions the thread answers (18 of 55), notes by
  the PR's own author (15, which the GitHub lookup removes), remarks for later (7), claims the replies refute (6),
  withdrawn remarks (4), praise and pointers (5). The text signals of Section 4 caught 2 of the 55, and the pilot
  labeller's 72% looks like an upper bound: it kept answered questions and author notes.
- **The findings lean more on context than AACR's** (44% against 35% need more than the hunk), but mostly on code our
  levels do not bring: callers and usages, project conventions, other files (23% and 26% of findings). Fully in reach
  of our levels: 15% of findings, so about 9% of all threads, against about 8% of AACR's references.
- **AACR's "human" references are edited into the benchmark's style:** none of the 25 read is a question or was
  rejected. Comparisons between the two datasets set edited findings against raw review threads.
- Three of the 150 are clang-tidy warnings posted from a person's account, so some tool output passes the bot filter.

## 5. Do the comments need the code our levels add?

The question behind the whole project is whether a reviewer needs more than the diff to raise a comment. A cheap,
label-free proxy, used on AACR in November: take the code names a comment mentions (words in backticks, and
`snake_case` or `camelCase` words) and find the narrowest place that holds all of them. The same rule runs on both
datasets. On AACR and the pilot it uses the built levels; on all of ContextCRBench it uses the stored hunk, the
stored enclosing scope (ContextCRBench's "function") and the stored file. On the pilot's 54 references the two ways
give the same class for 50.

| Narrowest place holding the named code | AACR, built levels (1,383) | Pilot, built levels (54) | ContextCRBench, stored code (58,340) |
|---|---|---|---|
| Names no code | 18.3% | 55.6% | 50.5% |
| The hunk | 40.8% | 18.5% | 23.3% (10.4% the commented line itself) |
| The function around it | 2.7% | 3.7% | 3.1% |
| The rest of the file | 4.1% | 1.9% | 3.8% |
| The code it calls | 2.1% | 1.9% | (not stored) |
| The PR's text | 1.0% | 0 | (not measured) |
| None of these | 30.9% | 18.5% | 19.3% |

- **The share of comments whose named code only a wider level brings is about the same: 7 to 9%** (function, file and
  callees). It is the same in every language (5 to 9%) and every year (5 to 7%).
- **Half of ContextCRBench's comments name no code at all** ("Please add the unit tests."), against 18% on AACR. The
  proxy cannot say what those need. The labeller called 62% of the pilot's findings file- or repository-level; Section
  4b reads a sample to settle it.
- **Among comments that do name code,** the function and file levels hold it for 14% on ContextCRBench against 8% on
  AACR. So human comments lean a little more on nearby code, but on few comments in absolute terms.

## 6. The pilot, measured the way AACR was

The final report's per-hunk measurements, repeated on the 30-PR pilot with the same code
(`scripts/per_hunk_compare.py`). Both runs use the same reviewer, judge, prompt and four levels; the pilot reviews the
108 hunks in a file with a reference.

| | AACR (185 PRs, 1,419 refs) | Pilot (30 PRs, 54 refs) | Pilot, 39 refs the labeller calls findings |
|---|---|---|---|
| Recall, no context / function / file / callees | 52.3 / 53.1 / 52.3 / 53.2% | 24.1 / 25.9 / 31.5 / 31.5% | 28.2 / 33.3 / 38.5 / 33.3% |
| Wider levels minus no context, points [95% interval over PRs] | +0.6 [−1.5, +2.6] | +5.6 [−3.3, +14.7] | +6.8 [−5.1, +19.7] |
| Findings per hunk, four levels | 1.53 / 1.50 / 1.50 / 1.51 | 1.58 / 1.57 / 1.52 / 1.43 | |
| Hunks gaining / losing a reference, function, file, callees | 179/181, 205/194, 212/206 | 8/6, 10/5, 9/5 | 7/5, 10/5, 7/5 |
| References covered at all four / no / some levels | 36% / 30% / 35% | 11% / 57% / 31% | 13% / 51% / 36% |
| Positive hunks (a wider level covers more) | 1.82 per PR, 18.6% of hunks | 0.53 per PR, 14.8% | 0.43 per PR, 12.0% |
| Mean input tokens per hunk, four levels | 563 / 1,173 / 2,039 / 3,248 | 708 / 1,368 / 2,198 / 3,066 | |

By the labeller's context label (pilot; 11 to 15 references each): diff-level 33 / 27 / 33 / 40%, file-level
31 / 54 / 54 / 38%, repository-level 18 / 18 / 27 / 18%. On AACR, by its own label, the file level moves diff-level
references −3.3 points and file- and repository-level references +2.7 and +5.0 (final report, Table A2).

- **The reviewer behaves the same:** about 1.5 findings per hunk whatever it is shown. That is a property of the
  reviewer, and it comes along to any dataset.
- **The one hint of a difference:** on the pilot the wider levels gain more hunks than they lose (27 against 16 over
  the three levels; AACR 596 against 581), and the file level lifts recall from 24% to 32%. With 54 references the
  interval runs from −3 to +15 points, so this is a direction, not a result.
- **The references are harder to cover.** 57% are covered at no level, against 30% on AACR. Part of that is the
  comments (questions, praise), part the judge (Section 7).
- **Positives are scarcer per PR** (0.53 against 1.82) but similar per reference (16 per 54 against 337 per 1,419), so
  they scale with the references kept, which Section 8 counts.

## 7. The judge on short human comments

The judge is the reviewer's own model, and it had only been checked on AACR's long references. One grader read every
reference-and-finding pair of the pilot (60 judged covered, 145 judged not covered) and a seeded AACR sample of the
same size and mix. Method, cases and patterns: [results/judge_audit.md](results/judge_audit.md).

| | Pilot (all by people) | AACR sample |
|---|---|---|
| "Covered" calls that are right (unclear left out) | 87.8% [75.8, 94.3] | 89.8% [78.2, 95.6] |
| Same, unclear counted as wrong | 71.7% | 73.3% |
| "Not covered" calls that are misses (a lower bound) | 2.8% [1.1, 6.9] | 1.4% [0.4, 4.9] |

- **The judge does as well on short human comments as on AACR's.** The two rates cannot be told apart.
- **Its errors do not explain either result.** On the pilot every reference was read, so recall was recounted: the
  wider-minus-no-context gain is +5.6 points as judged (3 references in 54) and +4.9 to +10.5 after correction, depending on how unclear cases are counted. On AACR the error rates
  do not depend on the level, so correcting them lowers every level by about 4.7 points and leaves the differences
  as they were.
- **How it goes wrong:** short references matched on topic alone, opposite conclusions matched ("is incorrect"
  against "is correct and necessary"), the same code with a different concern, and misses where the finding says
  the same thing in other words.

## 8. Rebuilding at the reviewed commit: what survives

ContextCRBench stores each PR's final state, so every PR has to be rebuilt at the commit each comment was made on
(plan.md, Section 3). The pilot looked up 120 random PRs. Here 120 more PRs with at least four threads were looked up
the same way (12 per language, at most 2 per repository, seed 536, the pilot's own lookup code), to see whether
heavily reviewed PRs survive as well.

| | 120 random PRs (pilot) | 120 PRs with 4+ threads |
|---|---|---|
| ContextCRBench threads | 257 (2.1 per PR) | 758 (6.3 per PR) |
| Usable: found, commit still there, written by someone other than the PR's author or a bot | 180 (70%) | 545 (72%) |
| Lost: commit gone (force-push) | 49 (19%) | 99 (13%) |
| Lost: written by the PR's author | 27 (11%) | 110 (15%) |
| Lost: bot | 1 | 4 |
| Kept with one entry per PR (the commit with the most threads) | 1.3 per PR (median 1) | 3.4 per PR (median 3) |
| Kept with one entry per reviewed commit | 1.5 per PR, 0.9 entries per PR | 4.5 per PR, 1.6 entries per PR |
| PRs left with nothing | 29 of 120 | 21 of 120 |
| PRs within the pilot's size limit (30 files, 2,000 lines) | 112 | 99 |
| Review threads GitHub has on the chosen commit (others than the author, no bots) | 1.9 per PR | 5.8 per PR |
| Review threads GitHub has on the PR, all commits | 5.0 per PR | 15.2 per PR |

- **Heavy PRs survive the rebuild as well as random ones** (72% of threads), and give 3.4 references per PR at one
  commit: under half of AACR's 7.7 per PR, but 2.6 times a random PR.
- **ContextCRBench lists only part of the review.** On the chosen commit GitHub has 5.8 threads per heavy PR, of which
  ContextCRBench lists 3.4. Taking all threads on that commit (decision 2 of plan.md) gets to three quarters of AACR's
  density. The threads it leaves out look like the ones it keeps (median 94 characters against 97; questions 25%
  against 32%; more suggestion blocks, 25% against 9%; `scripts/unlisted_threads.py`), but they did not pass its LLM
  filter, so they need our labeller like the rest.
- **A rough size for a full build** from the heavy PRs: 3,550 PRs, about 2,900 within the size limit, at 3.4 listed
  references each about 10,000 threads (about 17,000 with the unlisted threads). The author's own notes are already
  gone after the lookup; of the rest, reading suggests about 65% are findings (57% of all threads, Section 4b), so
  about 6,500 findings (about 11,000 with the unlisted threads). That is 4.5 to 8 times AACR-Bench's 1,419
  references, and the labeller has to be stricter than the pilot's to get there.

## 9. Other datasets

A scan of the literature since November 2025 is in [results/alternatives.md](results/alternatives.md). In short:

- **ContextCRBench** was accepted to the FSE 2026 Industry Track. No newer data version and no Hugging Face release.
  In its issue #2 the authors confirm that the tasks are split by merge status and that no split files exist. One
  paper cites it so far (FineCR, December 2026), criticising the missing labels and the removal of comments whose lines
  changed later, both points found here too.
- **No other dataset has its scale together with human comments and the code at review time.** The ones that store the
  reviewed code hold 200 to 1,000 PRs: SWE-PRBench (350 PRs, human comments only, CC BY 4.0, labelled by where the
  evidence for a comment lies), FineCR (500 hand-checked comments, Python only), ReviewBench (219 PRs, but 98% of its
  findings come from AI tools, AACR's problem again), SWR-Bench and CodeFuse-CR-Bench (Python only).
- **Two independent results agree with ours:** SWE-PRBench reports that all eight models it tested get worse as more
  context is added, mostly on issues that need the same file; ContextCRBench's own ablation finds the enclosing code
  helps comment generation by 2 to 3% relative.
- **Best complement:** SWE-PRBench as a small, recent, human-only test set with a context-location label close to our
  levels.

## 10. Recommendation and next steps

**Second pilot, about 200 comment-heavy PRs** (at least four threads, within the size limit), before any large build.
The aim is to measure the wider-minus-no-context gain on human findings to about ±3 points; the interval widths of
AACR (±2 on 1,419 references) and the pilot (±9 on 54) both scale to about 550 references for that.

| Step | What | Where, roughly how long |
|---|---|---|
| 1 | Look up the PRs on GitHub with the pilot's code; keep one commit per PR and add GitHub's unlisted threads on it | laptop, about 1 hour; about 1,150 threads |
| 2 | Labeller v2: stricter "finding" rule (answered questions, author notes, withdrawn and refuted remarks are not findings); check it against the 150 threads read here before using it | server or Claude; about 4 hours for 1,150 threads with thinking on |
| 3 | Build the four levels with the unchanged builder | laptop, 4 to 8 hours (these repositories are large) |
| 4 | Review hunks in files with a finding at the four levels, plus a second review at the same level on a sample: the control the final report asked for | server, about 4 to 5 hours |
| 5 | Judge, then the tables of Section 6 with intervals | server about 1.5 hours; laptop |

**What the result decides:**

- **Gain clearly above zero:** ContextCRBench is the dataset for the selector. Build the comment-heavy PRs (about 2,900
  within the size limit), train on it, and test on AACR-Bench and on SWE-PRBench.
- **Gain near zero, as on AACR:** more data built the same way will not help. The levels are the problem: most
  comments that need context need callers, usages, conventions or other files, which no level brings today.
  The next design step is levels built around those (callers and tests are already built as `H05` and `H06`), not
  a larger dataset.

**Decisions for the team** (open since plan.md, Section 9, sharpened here): one commit per PR or one entry per reviewed
commit; whether to add the threads ContextCRBench does not list; whether to keep Ruby; and which judge or second
judge to use for the final numbers.

## 11. How this was measured

| Script (in `scripts/`) | What it does | Output |
|---|---|---|
| `common.py` | Paths; the identifier rule of the November AACR check, copied unchanged; rough comment signals | |
| `profile_records.py` | One read-only pass over all 68,938 records | `extension/data/contextcrbench/records.jsonl` |
| `summarize_records.py` | Density, comment kinds, named code, years | `results/records_summary.json` |
| `named_code_built.py` | Named code on the built levels, AACR (185 PRs) and the pilot (30 PRs) | `results/named_code_built.json` |
| `per_hunk_compare.py` | The final report's per-hunk measurements, on AACR and the pilot | `results/per_hunk_compare.json` |
| `lookup_heavy_prs.py` | GitHub lookup of comment-heavy PRs, with the pilot's own lookup code | `extension/data/contextcrbench/github_heavy/` |
| `rebuild_yield.py` | What survives the rebuild, random and comment-heavy PRs | `results/rebuild_yield.json` |
| `unlisted_threads.py` | GitHub's threads on the chosen commit that ContextCRBench does not list | `results/unlisted_threads.json` |
| `hand_audit_sample.py`, `hand_audit_compile.py` | The hand audit of Section 4b (one reader) | `results/hand_audit.md`, `.jsonl`, `_counts.json` |
| (judge audit) | Section 7, read by one grader | `results/judge_audit.md`, `.jsonl`, `_summary.json` |
| (literature scan) | Section 9 | `results/alternatives.md` |

Paper and repository facts in Section 1 were read from arXiv 2511.07017 (v1 and v2, HTML) and
https://github.com/kinesiatricssxilm14/ContextCRBench on December 9, 2026. The audits and the scan were done by
Claude subagents and are one reader's judgement each.
