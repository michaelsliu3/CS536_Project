# Hand audit of recent human review threads from our own GitHub crawl (December 10, 2026)

One reader (Claude) read 150 review threads written by people on recent, review-heavy GitHub PRs, drawn from the
census of the top repositories, under the same rubric as the ContextCRBench audit
([`../contextcrbench/results/hand_audit.md`](../contextcrbench/results/hand_audit.md)). It also read 30 threads that
the login filter put down to an AI tool or a bot, to check the filter the other way. The questions: if we build our
own dataset from GitHub, are the human threads real findings? What does a reviewer need to see to raise them? How
much of the "human" side is really AI? It is one reader's judgement, not a second-annotator study.

## Summary

| | Recent GitHub (this audit) |
|---|---|
| Human threads that are review findings | **86.0%** [79.5, 90.7] (129 of 150) |
| Findings that need more than the hunk | **58.1%** [49.5, 66.3] |
| Findings our levels would help with (yes or partly) | **11.6%** [7.2, 18.3] (8 yes, 7 partly) |
| Threads that are AI-related | **12.0%** [7.7, 18.2] (18), plus 4 unclear |
| Login filter: threads called "person" that are agent output | **6.7%** [3.7, 11.8] (10, from 4 PRs in 3 repositories), plus 4 unclear |
| Login filter: threads called "AI tool" or "bot" that really are one | **30 of 30** [88.6, 100] |

Brackets are 95% Wilson intervals. The threads cluster (50 repositories, 59 PRs); a bootstrap over repositories gives
wider intervals for the main shares: findings [79.5, 91.8], beyond the hunk [46.9, 68.9], levels help [5.6, 18.3],
AI-related [4.0, 20.8], filter misses [0.0, 14.5]. The last is wide because all 10 misses sit in three repositories.

In short: a GitHub crawl fixes ContextCRBench's main data problem (a third of its threads are not findings), but not
the method problem. Recent human findings need context beyond the hunk more often than either benchmark's, and that
context is mostly project knowledge (conventions, callers, other files, other packages) or knowledge from outside
the repository, which our levels do not bring. The login filter is not enough on its own: some people post agent
output from their own accounts.

## Method

- **Frame.** The census files present when the audit started: 181 repositories read from the seeded random order
  of the top repositories, 81 of them with at least one PR merged between December 10, 2025 and December 9, 2026
  with 4 or more review threads (3,163 such PRs).
- **Sample** (`scripts/hand_audit_recent_sample.py`, seed 537, so it differs from the writer sample's 536).
  Repositories in a seeded order, one PR each first and a second only if needed. For each PR, its review comments
  through the REST API; top-level threads classified by the `writer` rule of `scripts/activity.py` (AI tool by
  login pattern, other bot, PR author, otherwise person). Up to 3 person-written threads per PR and 4 per
  repository, until 150; one AI-tool or bot thread per PR until 30. 96 PRs in 81 repositories were read for this
  (195 REST calls); the 150 human threads come from 59 PRs in 50 repositories. Thread dates run from September 2025
  (PRs open a long time) to December 2, 2026.
- **What was read.** The comment in full, up to 6 replies, the whole `diff_hunk` GitHub stores for the comment
  (the code at the commit the reviewer saw), the PR title and description, and the AI-tool comments on the same
  file. No file contents at the reviewed commit were fetched: the label for what a finding needs is the narrowest
  material the comment and its replies show to be needed, read off the thread.
- **Rubric.** Exactly that of the ContextCRBench audit: `finding` yes / no / unclear, `kind`, `needs_to_see` (the
  commented line, the hunk, the enclosing function, the same file, other code in the repository, outside the
  repository, or the discussion), `would_our_levels_help` (would `H02_function`, `H03_file` or `H04_callees1` put
  that material in front of the reviewer). Three fields added:
  - `ai_related`: the thread is agent output posted from a person's account, repeats or overlaps a point an AI tool
    made on the same PR, or is about AI as its subject.
  - `filter_error`: for threads the rule called "person", is the text really tool output? "yes" only with a
    visible marker (a robot emoji prefix, a templated severity tag such as `[P2]` or `**P1|`, a templated
    `repro:` line); "unclear" where the wording reads generated but carries no marker.
  - `ran_code`: the reviewer says they ran the code, the tests or a reproduction.
- **Privacy.** No usernames are saved: writers are roles, `@mentions` are replaced by `@user`, repositories are
  pseudonyms (`r001` ...) in the results file. The map from pseudonyms to repositories and the comment ids stay in
  the git-ignored `extension/data/datasets/hand_audit_recent/`.
- **Counting** (`scripts/hand_audit_recent_compile.py`). Per-thread rows in `results/hand_audit_recent.jsonl`,
  counts in `results/hand_audit_recent_counts.json`.

## Is it a finding?

| | n | Finding | Not a finding | Unclear |
|---|---|---|---|---|
| **Recent GitHub, human threads** | 150 | **86.0%** [79.5, 90.7] | 12.0% [7.7, 18.2] | 2.0% [0.7, 5.7] |
| ContextCRBench, all threads | 150 | 57.3% [49.3, 65.0] | 36.7% [29.4, 44.6] | 6.0% [3.2, 11.0] |
| ContextCRBench, without the PR author's own notes | 135 | 63.7% [55.3, 71.3] | | |
| AACR-Bench, human references | 25 | 92.0% [75.0, 97.8] | 0% [0, 13.3] | 8.0% [2.2, 25.0] |
| AACR-Bench, all references | 50 | 86.0% [73.8, 93.0] | 4.0% [1.1, 13.5] | 10.0% [4.3, 21.4] |

The gap to ContextCRBench is not only the author notes, which our writer rule removes. Even without them,
ContextCRBench is 22 points lower. Two things likely explain the rest: this sample is limited to review-heavy PRs
(4+ threads), where reviewers engage with the code; and ContextCRBench's threads are older and include many
"why was this changed?" questions that the thread answers. Recent human threads on heavy PRs are as often findings
as AACR's rewritten references, without being rewritten.

What the 18 non-findings are:

| Kind | Threads |
|---|---|
| Out of scope or for later (belongs upstream, pre-existing behaviour) | 4 |
| A question the thread answers, with no problem behind it | 3 |
| A suggestion the replies show to be wrong or already decided | 3 |
| Praise | 2 |
| No content (`IF`) | 2 |
| Pointer ("same here?") | 2 |
| Withdrawn by its writer ("Ignore. See below.") | 1 |
| A note to other reviewers, "not necessarily good or bad" | 1 |

The 3 unclear: a question about a window count that the author answers but the reviewer disputes, an unanswered
question about token binding, and a long compatibility debate with no clear outcome.

Kinds of the 129 findings: defect 38, maintainability or readability 32, docs or comment text 23 (3 of them
Russian translation wording), style or nit 22, performance 6, test request 4, security 2, other 2.

## What a finding needs to be raised

Share of findings, by the narrowest material needed:

| Needs to see | Recent GitHub (129) | ContextCRBench (86) | AACR-Bench (43) |
|---|---|---|---|
| The commented line | 0% [0, 2.9] | 12.8% [7.3, 21.5] | 7.0% [2.4, 18.6] |
| The hunk | 41.9% [33.7, 50.5] | 43.0% [33.1, 53.6] | 58.1% [43.3, 71.6] |
| The enclosing function | 0.8% [0.1, 4.3] | 2.3% [0.6, 8.1] | 0% [0, 8.2] |
| The same file elsewhere | 5.4% [2.7, 10.8] | 11.6% [6.4, 20.1] | 9.3% [3.7, 21.6] |
| Other code in the repository | **34.1%** [26.5, 42.6] | 23.3% [15.6, 33.2] | 25.6% [14.9, 40.2] |
| Outside the repository | **16.3%** [10.9, 23.6] | 7.0% [3.2, 14.4] | 0% [0, 8.2] |
| The discussion | 1.6% [0.4, 5.5] | | |
| **Anything beyond the hunk** | **58.1%** [49.5, 66.3] | 44.2% [34.2, 54.7] | 34.9% [22.4, 49.8] |

(No finding was put down to the commented line alone: the reader had the whole stored hunk and labelled
single-line points "hunk". The ContextCRBench reading used a 20-line window, so the first two rows are best read
together: 41.9% here against 55.8% and 65.1%.)

"Other code in the repository" is, as before, mostly what our levels do not bring: project conventions (alert
reference numbering, naming rules, where components live), callers and uses (whether a function needs to be
`pub(crate)`), and other files (a doc page that contradicts the code, a header that declares a member). "Outside"
is library and platform knowledge: a third stylus button in libinput, `nn.Conv3d` in MLX, Deno's `--allow-env`,
macOS versions, hardware pinouts, another package's normalisation. 10 findings (7.8% [4.3, 13.7]) were found by
running the code: a reviewer who ran the build, removed a guard and saw all tests pass, or reproduced a race.

**Would our levels put the needed material in front of the reviewer?**

| | Recent GitHub | ContextCRBench | AACR-Bench |
|---|---|---|---|
| Yes | 6.2% [3.2, 11.8] | 15.1% [9.1, 24.2] | 9.3% [3.7, 21.6] |
| Partly | 5.4% [2.7, 10.8] | 7.0% [3.2, 14.4] | 7.0% [2.4, 18.6] |
| No (either not needed or not in reach) | 88.4% [81.7, 92.8] | 77.9% [68.1, 85.4] | 83.7% [70.0, 91.9] |

The 15 "yes or partly" are 7 that need the same file (a progress counter that should match three others in the
file, readers of a field elsewhere in the file), 1 the function body, and 7 other repository code that a callee or
the enclosing function at least partly shows (what a helper returns, a trait method). Per thread, a level could help at least partly on 10.0% [6.2, 15.8] and fully on 5.3% [2.7, 10.2], close to
ContextCRBench (12.7% and 8.7%) and AACR (14% and 8%). The ceiling on what our levels can add does not rise with
better data.

## How much of it is AI?

**AI-related threads: 18 of 150 (12.0%), plus 4 unclear.**

- **Agent output posted from a person's account: 10** (6.7%). Three patterns, each in one repository: comments
  prefixed with a robot emoji, answered by replies also prefixed with one (a TypeScript tool repository, 3
  threads); comments with a templated severity tag and a reproduction ("[P2] ...", "**P1|** ...", 4 threads over 2
  PRs of one TypeScript/Python app); comments ending in a templated `repro: static inspection only.` line (a Rust
  CLI, 3 threads). 4 more read like generated text (long, polished, em dashes, "Worth considering.") but carry no
  marker; they are counted as unclear, not as errors.
- **A person repeating or overlapping a point an AI tool made on the same PR: 5.** A suggestion to validate layer
  dimensions that CodeRabbit had made on the same file; "should we pin the npm package versions?" after Copilot said
  so; a `verify_block` for a power-of-two option that Copilot had proposed; two findings on a Redis client, one
  on the same line where Cursor's bot had made the same point, one on state that AI tools had flagged for races. These are real human findings, but a
  benchmark that scores an AI reviewer against them partly scores it against another AI.
- **About AI as a subject: 3** (review of a project's AI contribution policy).

Agent output is concentrated: 3 repositories of 50, 4 PRs of 59. Where a repository does it, it does it on every
PR, so a crawl will meet it in proportion to how many such repositories it reads, and a per-repository check (or a
marker filter) handles it better than a per-comment one.

PRs whose threads include an AI tool's: 34 of the 150 human threads come from them; 88.2% of those are findings
against 85.3% elsewhere, no difference.

## The login filter

**Called "person" but really tool output: 10 of 150 (6.7% [3.7, 11.8]), plus 4 unclear (2.7%).** All 10 carry a
visible marker. A text filter on those markers (robot emoji prefix, `[P0]`-`[P3]` or `P1|` severity tags at the
start, `repro:` lines, `<!-- ... review-comment -->` metadata) would remove them; the 4 unclear ones would need a
classifier or a per-repository rule.

**Called "AI tool" or "bot" and really one: 30 of 30 ([88.6, 100]).** 27 were matched as AI tools (Copilot,
CodeRabbit, Codex, Cursor, cubic) and 3 as other bots. Of the 3 "bots", 2 are AI reviewers whose logins the AI
pattern does not know (an `open-swe` review agent and a `[BUG]`-tagged review bot), and 1 is a static-analysis
alert. That does not let any tool output into the human side; it only undercounts the AI share slightly.

**What the census's "4+ review threads" means for people.** Of the 96 heavy PRs read: 935 top-level threads, of
which 51.8% by people (before removing agent output), 40.3% by AI tools, 4.6% by other bots and 3.3% by the PR's
author. 37 of 96 heavy PRs (38.5% [29.4, 48.5]) have no thread by a person at all, 9 have 1 to 3, and 50 (52.1%
[42.2, 61.8]) have 4 or more. A yield estimate that counts PRs with 4+ threads of any writer roughly doubles the
number with 4+ human threads.

## What it means for a dataset of our own

1. **The labels problem is mostly solved by the source.** Recent human threads on review-heavy PRs are findings
   86% of the time, as often as AACR's references and far more often than ContextCRBench's threads (57%, or 64%
   without author notes). Removing the PR author (by login) and withdrawn remarks (by reading the replies) leaves a
   reference set that does not need a third of it thrown away.
2. **The method problem does not go away; it gets sharper.** Recent human findings need context beyond the hunk
   58% of the time, more than in either benchmark, but our levels reach only one finding in nine (one in five of
   those that need more than the hunk).
   The context people use is the repository's conventions, its callers and other files, and outside knowledge.
   That argues for measuring the context a reviewer would need (and building levels for conventions and callers)
   rather than for more of the same function and file levels.
3. **Filter AI on text as well as login, and per repository.** A login rule leaves about 7% agent output on the
   human side; simple markers catch all of what was found. About 3% more are humans repeating an AI tool; keep
   them, but flag them.
4. **Count yield by human threads.** About half of PRs with 4+ threads have 4+ human threads; the census numbers
   should be read that way.

## Examples

- **The hunk is enough** (rustup): `is_empty` written with `||` where `&&` is meant; the author: "Oh damn ...
  fixing!"
- **Same file, our file level would help** (instaloader): the new progress counter should match the three
  existing ones in the file.
- **A project rule, out of reach** (zaproxy): "The codes must start from 1 and be sequencial".
- **Outside knowledge** (niri): "What about STYLUS3?", citing libinput.
- **Found by running the code** (pkl): nested `let` bindings now produce a wrong error; the reviewer shows the
  output before and after.
- **Agent output from a person's account** (a Rust CLI): a precise finding about a probe deadline, ending in
  `repro: static inspection only.`
- **A person repeating an AI tool** (distrobox): "Should we pin the npm package versions?", after Copilot made the
  same point on the same job.

## Limits

- One reader, no second annotator, no agreement measure. Borderline calls (a design suggestion the author declines,
  a follow-up the reviewer offers "not for this PR", a translation fix) were decided case by case; the reason for
  each is in `results/hand_audit_recent.jsonl`. Following the ContextCRBench audit, out-of-scope and for-later
  remarks count as non-findings unless the problem is introduced by the PR.
- No files at the reviewed commit were read; "needs to see" is inferred from the thread. A reviewer's own knowledge
  of the project can make a "repository" finding look like a "hunk" one and the reverse.
- Clustering: up to 4 threads per repository and 3 per PR; the repository bootstrap intervals above are the honest
  ones for shares that cluster (above all the filter misses).
- The `@mention` scrub also rewrote code that starts with `@` (decorators such as Gherkin's `@When`, scoped npm
  packages) in the saved excerpts.
- The frame is the census at an early point: 181 of its 7,437 repositories, a random sample of them, of which 81
  had heavy PRs. It is a sample of the top repositories by stars, not of all GitHub.
- The thread excerpts in the results file are short quotes for checking the labels, not a dataset to publish.

## Files

- `scripts/hand_audit_recent_sample.py` (sampling and fetching), `scripts/hand_audit_recent_view.py` (printing
  threads for reading), `scripts/hand_audit_recent_compile.py` (counts).
- `results/hand_audit_recent.jsonl` (150 human threads and 30 filter checks), `results/hand_audit_recent_counts.json`.
- Git-ignored: `extension/data/datasets/hand_audit_recent/` (raw sample, labels as written, frame, pseudonym map).
