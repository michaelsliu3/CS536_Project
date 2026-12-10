# Hand audit of reference comments: ContextCRBench against AACR-Bench (December 9, 2026)

One reader (Claude) read 150 ContextCRBench comment threads and 50 AACR-Bench reference comments under the same
rubric. The question: what share of the references are real review findings, and what does a reviewer need to see
to raise each one? This checks the text heuristics of `records_summary.json`, the named-code measure, and the
labeller's 39 of 54 on the 30-PR pilot. It is one reader's judgement, not a second-annotator study.

## Method

- **Sample** (`scripts/hand_audit_sample.py`, seed 536). ContextCRBench: 150 distinct threads (first record of each
  `thread` key in `extension/data/contextcrbench/records.jsonl`), 15 per language, at most 3 per repository, from
  70 repositories. AACR-Bench: 25 human-written and 25 AI-written references from 25 repositories, placed on the
  hunk that holds their last line, as `named_code_built.py` does.
- **What was read.** ContextCRBench: the first comment, up to three replies, and about 20 lines of the stored hunk
  around the commented line. The stored code is the PR's final state, so for some threads the fix is already in it
  (noticed on 6 of the 86 findings; likely more). AACR: the comment and the H01 diff of its hunk; AACR comments
  have no replies.
- **Rubric.** `finding`: yes / no / unclear ("no" = praise, process talk, a question the thread answers with no
  problem behind it, a note by the PR's author, a pointer such as "See above", a remark its writer withdraws, or a
  claim the replies show to be wrong). `kind`. For findings, `needs_to_see`: the narrowest of the commented line,
  the hunk, the enclosing function, the same file elsewhere, other code in the repository, outside the repository
  (language or API rules, domain knowledge), or the discussion. `would_our_levels_help`: would `H02_function`,
  `H03_file` or `H04_callees1` put that material in front of the reviewer.
- **Counting** (`scripts/hand_audit_compile.py`): shares with 95% Wilson intervals. Per item results in
  `hand_audit.jsonl`, counts in `hand_audit_counts.json`.

## Is it a finding?

| | n | Finding | Not a finding | Unclear |
|---|---|---|---|---|
| ContextCRBench | 150 | **57.3%** [49.3, 65.0] | **36.7%** [29.4, 44.6] | 6.0% [3.2, 11.0] |
| AACR-Bench, all | 50 | **86.0%** [73.8, 93.0] | 4.0% [1.1, 13.5] | 10.0% [4.3, 21.4] |
| AACR-Bench, human | 25 | 92.0% [75.0, 97.8] | 0% [0, 13.3] | 8.0% [2.2, 25.0] |
| AACR-Bench, AI | 25 | 80.0% [60.9, 91.1] | 8.0% [2.2, 25.0] | 12.0% [4.2, 30.0] |

What the 55 ContextCRBench non-findings are:

| Kind | Threads |
|---|---|
| A question the thread answers, with no problem behind it ("Why was this change needed?") | 18 |
| A note by the PR's own author (explaining the change, asking the reviewers something) | 15 |
| Out of scope or for later (pre-existing behaviour, an idea for another PR) | 7 |
| A claim the replies show to be wrong | 6 |
| Withdrawn by its writer (struck through, "Rescinding this") | 4 |
| Praise, a maintainer's process note | 3 |
| Pointer ("See above", "same as on the other file") | 2 |

The author's own notes (10% of threads) match the pilot's lookup on GitHub, where 27 of 257 threads were by the PR's
author. They can be removed with that lookup; the other non-findings need a reader or a labeller.

Three of the 150 are clang-tidy warnings posted through a person's account in one repository (aseprite), so the
dataset's bot filter does not remove all tool output.

## What a finding needs to be raised

Share of findings, by the narrowest material needed:

| Needs to see | ContextCRBench (86) | AACR-Bench (43) |
|---|---|---|
| The commented line | 12.8% [7.3, 21.5] | 7.0% [2.4, 18.6] |
| The hunk | 43.0% [33.1, 53.6] | 58.1% [43.3, 71.6] |
| The enclosing function | 2.3% [0.6, 8.1] | 0% [0, 8.2] |
| The same file elsewhere | 11.6% [6.4, 20.1] | 9.3% [3.7, 21.6] |
| Other code in the repository | 23.3% [15.6, 33.2] | 25.6% [14.9, 40.2] |
| Outside the repository | 7.0% [3.2, 14.4] | 0% [0, 8.2] |
| **Anything beyond the hunk** | **44.2%** [34.2, 54.7] | **34.9%** [22.4, 49.8] |

"Other code in the repository" is mostly code our levels do not bring: callers and usages (`updateQueueOffset seems
not be used`, `Isn't buildValidParams used in a lot of places?`), project conventions (the standard ARM guard macro,
lint rules), other files (requirements, other locale files) and the semantics of a component elsewhere. Only callees
are in reach (`H04_callees1`).

**Would our levels put the needed material in front of the reviewer?**

| | ContextCRBench findings | AACR-Bench findings |
|---|---|---|
| Yes | 15.1% [9.1, 24.2] | 9.3% [3.7, 21.6] |
| Partly | 7.0% [3.2, 14.4] | 7.0% [2.4, 18.6] |
| No (either not needed or not in reach) | 77.9% [68.1, 85.4] | 83.7% [70.0, 91.9] |

On ContextCRBench, the 19 "yes or partly" are 10 findings that need the same file, 2 the function, and 7 the
repository through a callee. Per thread, that is 19 of 150 (12.7%) where a level could help at least partly, and 13
(8.7%) where it would fully; on AACR, 7 of 50 references (14%) and 4 (8%).

## Comparison with the earlier numbers

**(a) The pilot's labeller called 39 of 54 a finding (72.2% [59.1, 82.4]).** This reading gives 57.3% [49.3, 65.0].
The intervals overlap, but the reading is stricter: the labeller had no instruction to drop author notes,
out-of-scope remarks or withdrawn ones, and it accepted several answered questions. Read 72% as an upper bound.

**(b) The named-code measure** (`records_summary.json`: of all threads, 50.5% name no code, 23.3% name only hunk
code, 3.1% function, 3.8% file, 19.3% beyond the file; `named_code_built.json` gives the same picture on AACR).

- It agrees that the function and file levels matter rarely (6.9% by named code; 13.9% of findings by reading).
- It cannot tell what a comment that names no code needs. Of 38 findings that name no code, 24 need only the
  line or the hunk, 5 the same file, 5 other repository code and 4 outside knowledge.
- "Beyond the file" by named code is not the same as "needs the repository": of 18 such findings, 7 need only the
  hunk (the name is a library or language construct), 8 need the repository, 1 outside knowledge.

**(c) The text heuristics** (`praise`, `pointer`, `short` in `records_summary.json`, together 5.9% of threads)
**badly underestimate the non-findings.** In the sample they flag 5 threads, of which 2 are non-findings, and catch
2 of the 55 non-findings. A question mark says little either: of threads with one, 52% are findings; without one,
64%. Anything built on these heuristics should assume about a third of ContextCRBench threads are not findings.

**(d) AACR's human references are rewritten.** They read like the AI ones (full sentences, backticked names, a fix
stated), not like GitHub review comments: none of the 25 is a question and none was rejected. AACR's "written by a
person" means a person's finding in the benchmark's words, not the comment as written.

## Examples

- **Same file, and our file level would help** (terminal): "I think this needs to be called in
  `AdaptDispatch::AssignColor` too ... otherwise that's not going to work." Reply: "Thank you for the catch!"
- **The hunk is enough, and the fix is already in the stored code** (sway): "Can we assert that we've not assigned
  past the array end here?" Reply: "Done".
- **A question with no problem behind it** (OpenRA): "Was there a specific reason to drop the `* 3` here?" The
  author explains why it is no longer needed.
- **The author's own note** (elasticsearch): "Convenience method so that the errors we return actual contain the
  template name we failed on."
- **A project convention, out of our levels' reach** (opencv): "Please use this guard for ARM tolerance values:
  `#if defined(__arm__) || defined(__aarch64__)`"
- **Callers, out of reach** (strapi): "Isn't buildValidParams used in a lot of places? Did you check the impact
  removing this has?"
- **Tool output posted as a review comment** (aseprite): "warning: variable 'reader' of type 'ContextReader' can be
  declared 'const' [misc-const-correctness]"
- **An AACR reference that is wrong** (AI-written, PowerShell): it describes an "unnecessary nesting level" that the
  diff does not have.

## Limits

- One reader, no second annotator, no agreement measure. Borderline cases (a design suggestion the author declines,
  a question that exposes a real gap) were decided case by case and are marked in `hand_audit.jsonl`.
- ContextCRBench threads were read on the stored final-state code, which can hide what the reviewer saw.
- Sample sizes are small for subgroups (AACR human and AI: 25 each).
