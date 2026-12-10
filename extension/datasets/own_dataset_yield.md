# Building our own dataset from the top GitHub repositories: what it would yield (December 10, 2026)

**Status: measured, read-only GitHub API; 13 test PRs built. Nothing released, nothing committed.** Two rounds. The
first (Section "First round" below) sampled 60 repositories and read 116 PRs. The second, asked for because the first
was too thin to decide on, replaces its weakest parts:

| Second-round piece | Write-up | What it measured |
|---|---|---|
| Census | `results/census_summary.json` (script `scripts/census.py`, `scripts/analyze_census.py`) | Every PR merged in the last 12 months, with its review-thread count, size and author type, in a random 469 of the 6,996 non-archived top repositories in our languages (still running; giant repositories read last) |
| Writer sample | [writers_sample.md](writers_sample.md) | Who wrote the threads of 667 heavily reviewed PRs from 112 repositories; the reviewed commit; the yield |
| Hand audit | [hand_audit_recent.md](hand_audit_recent.md) | 150 recent human threads from 50 repositories read by hand, with the AI-tool filter checked |
| Test build | [test_build.md](test_build.md) | 13 qualifying PRs through the unchanged builder |
| Terms | [terms.md](terms.md) | GitHub's terms for crawling and for releasing a dataset |

## Second round: summary

- **Yield: about 40,000 to 50,000 qualifying PRs a year** (4 or more human threads on one reviewed commit that still
  exists), with about **7.7 human threads each**, as many as AACR-Bench's references per PR. That is about 300,000 to
  390,000 human threads a year. The census puts PRs with 4 or more review threads of any writer at 232,000 a year
  [151,000, 349,000]; the writer sample finds that 17% [9, 34] of them qualify (weighted by repository). The two
  intervals together span roughly 20,000 to 80,000 qualifying PRs. The few giant repositories (over 20,000 merged PRs
  in all, about 1.5% of repositories, read last by the census) are not in these numbers yet.
- **AI review tools are the main obstacle, not the data.** On heavily reviewed PRs they write 62% of the top-level
  threads [40, 77] (42% counting repositories alike) and appear on 77% of the PRs. Most heavy PRs fail to qualify
  because fewer than 4 threads are by people. In addition, 7% [4, 12] of threads under people's own accounts are agent
  output; every one carried a visible marker (a robot emoji, a `[P2]`-style tag, "repro: static inspection only"), so a
  text filter removes them. The tool accounts the filter flags are all real tools (30 of 30); 8 LLM review bots were
  missing from its list and are now added.
- **The human comments that remain are much cleaner than ContextCRBench's:** 86% [80, 91] are review findings, against
  57% on ContextCRBench (64% without the author's own notes) and 92% for AACR's human references.
- **But they do not need our levels any more often.** 58% of findings need more than the hunk (ContextCRBench 44%,
  AACR 35%), mostly project conventions, callers, other files (34% of findings) and knowledge from outside the
  repository (16%). Our levels would help on 12% [7, 18] of findings, 10% of threads, the same ceiling as on
  ContextCRBench (13%) and AACR (14%).
- **Building is cheap:** 13 of 13 test PRs built on the first run, median 18 seconds each, all checks passed (one
  hunk boundary differs harmlessly). 2,000 PRs is about 14 hours on the laptop for repositories like these. 19% of
  heavily reviewed PRs are in repositories over 2 GB, which take longer.
- **Losses before the build:** a quarter of qualifying PRs exceed the size limit (30 files, 2,000 lines; 74 to 80%
  pass); 13% of human threads are on another commit than the chosen one; a few comments come back from GitHub with an
  empty diff hunk; the reviewed commit is almost never the PR's last (2%), so rebuilding at it is necessary.
- **Concentrated and lopsided:** the 10 busiest repositories hold half of the heavily reviewed PRs (66% of the
  qualifying ones). By language, heavy PRs are 39% TypeScript, 16% Python, 13% Java, 8% Rust, 8% C++, 7% Go, 5% Ruby,
  and 1% or less each JavaScript, C#, PHP and C. A balanced dataset needs caps per repository and per language.
- **Licences and terms:** 30% of heavily reviewed PRs are in repositories whose licence GitHub cannot name, 13% GPL or
  AGPL, 57% permissive. Crawling for research is allowed if the paper is open access; usernames must not be published;
  a release should carry identifiers plus a rebuild script, with comment text and code only from permissive
  repositories (terms.md).

## Second round: budget for a 2,000-PR dataset

| Stage | How | Time |
|---|---|---|
| Find heavily reviewed PRs | The census (GraphQL, 4 at a time; about 17 hours for all 6,996 repositories at today's speed), or only the busiest few hundred repositories, which hold most of the yield | 2 to 17 hours, no compute |
| Who wrote the threads, which commit | REST, about 2.5 calls per heavy PR; at a qualifying share of 17 to 32%, 6,000 to 12,000 heavy PRs | 3 to 6 hours |
| Filter AI tools and pasted agent output | Login list (updated) plus a text rule for the markers; check a sample by hand | minutes |
| Build the four levels | Unchanged builder | about 14 hours, more for repositories over 2 GB |
| Label findings | One model call per thread (86% are findings, so a cheap first pass works) | about 60 hours with thinking on, much less without |
| Review at four levels and judge | As for AACR | about 45 hours |

## Second round: what it means

- **A dataset of our own is feasible and recent** (December 2025 to December 2026, after most reviewer models'
  training data), with human comments as dense as AACR-Bench's, cleaner than ContextCRBench's, and a licence path for
  release that ContextCRBench lacks.
- **It does not change the central measurement.** On all three datasets about 10 to 14% of review comments hinge on
  code our function, file or callee levels add. A bigger or cleaner dataset gives more such comments in absolute terms
  (about 30,000 to 40,000 a year here, against about 125 in AACR-Bench), which helps train a selector, but the share
  is a property of how people review, not of the dataset.
- **What would change it:** levels that bring what context-needing comments actually need: callers and usages, the
  project's conventions (for example similar code elsewhere, lint and style configuration), and tests.

---

# First round (December 9 to 10, 2026)

The first round's text follows unchanged. Its yield (45,000 qualifying PRs) and its "63% findings" assumption are
superseded by the second round above.

## Summary

- **Data is plentiful; review is concentrated.** The top 10,000 repositories (more than 6,380 stars) include 7,436 in
  our eleven languages. They merge about 2.0 million PRs a year. Only 6.7% of merged PRs have four or more review
  threads, and a third of those have four or more threads written by people on one commit. That leaves about
  **45,000 PRs a year** [16,000, 82,000] with about **340,000 human review threads** [114,000, 664,000] on the
  chosen commit: about 6,000 PRs and 46,000 threads per 1,000 repositories. That is roughly 13 times ContextCRBench's
  comment-heavy PRs (3,550, Section 3 of the ContextCRBench write-up) every year.
- **AI review tools now write a large share of review threads:** 43% of the threads on PRs with four or more threads,
  and they appear on 57% of those PRs (GitHub Copilot by far the most). On a random merged PR they write 38% of
  top-level threads. Separating human from AI comments is now a required filter, not a detail.
- **Stars are a poor way to choose repositories.** In the sample, 5 of 60 repositories hold 79% of the PRs with four
  or more threads, and 36 of 60 have none in a year. Choosing repositories by review activity would give the same
  data from far fewer repositories.
- **Recent commits survive:** the reviewed commit still existed for all 37 qualifying PRs checked, against 13 to 19%
  lost to force-pushes on ContextCRBench's older PRs.
- **The cost is not the crawl but what follows.** Finding the PRs is a few hours of API calls per 1,000 repositories.
  Building the context levels takes about 1 to 6 minutes per PR, and labelling, reviewing and judging scale with the
  threads. A dataset of 2,000 PRs (about 15,000 threads) is a realistic target; the full yearly yield is not.

## 1. Method

| Step | What | Calls |
|---|---|---|
| Population (`scripts/population.py`) | Binary search on `stars:>N` for the star count at rank 10,000; counts per language above it, split at 12,000 stars; one random page of 100 repositories per language and half (seed 536) for classification | 46 search |
| Random PRs (`scripts/activity.py`) | 60 repositories from those pages, 5 or 6 per language, half above and half below 12,000 stars; merged PRs of the last 12 months (since December 10, 2025) by search; 8 at random per repository; review comments of each; for the commit with the most human threads, whether it still exists | 75 search, 342 core |
| All PRs' thread counts (`scripts/activity_threads.py`) | Every merged PR of the last 12 months of the 60 repositories, with its number of review threads (GraphQL search, up to GitHub's 1,000 results per repository, newest first); then up to 6 PRs with 4+ threads per repository read in detail as above | 171 GraphQL points, 166 core |
| Tables and extrapolation (`scripts/analyze_own_yield.py`) | Stratified by language and star band, each stratum weighted by its count in the top 10,000; 95% intervals by resampling repositories within strata and the detailed PRs | none |

Who wrote a thread (top-level review comment, replies left out): the PR's author; an AI review tool (login matches
Copilot, CodeRabbit, Gemini Code Assist, Greptile, Codex, Cursor, Devin and about 30 other names); another bot
(GitHub user type Bot, a `[bot]` login, CI accounts); otherwise a person. Raw results are in
`extension/data/datasets/github_sample/` (git-ignored); the summary is `own_yield_summary.json`.

## 2. The population

| | Count |
|---|---|
| Repositories with more than 6,380 stars (about the top 10,000) | 9,990 |
| Of which not archived | 9,366 |
| In our eleven languages | 7,436: Python 1,833, TypeScript 1,402, JavaScript 1,206, Go 756, C++ 491, Rust 463, Java 462, C 316, C# 216, PHP 196, Ruby 95 |

In the 1,807 repositories read for classification:

- **Lists, tutorials and the like:** 10% by a word rule on name, description and topics ("awesome", "curated",
  "interview", "tutorial" ...). The rule also catches some real software, so this is rough.
- **Archived:** 5.6%.
- **Licences:** MIT 35%, Apache-2.0 22%, GPL or AGPL 14%, BSD 5%; **no licence or one GitHub cannot name: 20%**. Code
  from those 20% should not be redistributed; references and commit ids can be.

## 3. Review activity

**Random merged PRs** (325 PRs from 60 repositories; fewer than 8 where a repository merged fewer):

| | Value |
|---|---|
| Repositories that merged any PR in the last 12 months | 49 of 60 |
| Repositories where any sampled PR had a human review thread | 10 of 60 |
| Merged PRs per repository per year, median / mean | 22 / 331 |
| PRs with at least one human review thread | 4.9% [3.1, 7.8] |
| Top-level review threads on these PRs, by writer | people 60%, AI tools 38%, PR author 2%, other bots 1% (184 threads) |

Most merged PRs get no line comments at all. The rare heavily reviewed PR does not show up in 8 random PRs per
repository, so the rate was measured on every PR instead.

**Every merged PR of the last 12 months, by review threads** (13,047 PRs read):

| | Value |
|---|---|
| PRs with 4 or more review threads (any writer) | 875, 6.7% [6.3, 7.1] |
| Repositories with any such PR | 24 of 60 |
| Share held by the 5 busiest repositories (vitessio/vitess, microsoft/aspire, MariaDB/server, jellyfin/jellyfin, mountain-loop/yaak) | 79% |
| Six repositories hit GitHub's 1,000-result search limit; their oldest PRs were not read | |

**116 of those PRs read in detail** (up to 6 per repository):

| | Value |
|---|---|
| With 4+ human threads on one commit | 37, 31.9% [24.1, 40.8] |
| That commit still exists | 37 of 37 |
| Human threads on that commit, mean | 7.5 (AACR-Bench: 7.7 references per PR) |
| Writers of all their review threads | AI tools 42.7%, people 42.4%, other bots 7.7%, PR author 7.2% |
| PRs with at least one AI-tool thread | 56.9% |
| AI tools seen (threads' PRs) | Copilot 49, CodeRabbit 10, Gemini Code Assist 8, Greptile 5, Codex 4, Cursor 2, Devin 1 |

## 4. Extrapolation

For the 7,436 repositories in our languages, per year, with 95% intervals:

| | Top 10,000, our languages | Per 1,000 repositories |
|---|---|---|
| Merged PRs (includes bot PRs such as dependency updates) | 2.0 million [1.2, 2.9] | 272,000 |
| PRs with 4+ review threads | 141,000 [52,000, 243,000] | 19,000 |
| **PRs with 4+ human threads on one existing commit** | **45,000** [16,000, 82,000] | **6,000** |
| **Human threads on that commit** | **340,000** [114,000, 664,000] | **46,000** |
| Findings, if 63% are findings as on ContextCRBench (author notes already removed) | about 210,000 | about 29,000 |

Assumptions and limits:

- The intervals are wide because a few repositories hold most of the review. A different draw of 60 could move the
  totals by a factor of two either way.
- The 63% is ContextCRBench's rate after its own LLM filter and the removal of the author's notes. Raw threads have
  not been filtered, so their rate is probably lower; it has not been measured.
- Repositories outside our eleven languages (about 2,550 more in the top 10,000) are left out.
- Six busy repositories were read only up to 1,000 PRs; the rate from those PRs was applied to their full count.
- The estimator for the random PRs alone (8 per repository) gives 22,000 such PRs a year, the same order, with an
  interval that includes zero.

## 5. Budget

**Finding the PRs** (one GitHub token: 5,000 core calls and 5,000 GraphQL points an hour):

| Stage | Per 1,000 repositories | Top 10,000, our languages |
|---|---|---|
| Thread counts for every merged PR (GraphQL, 1 point per 100 PRs; busy repositories split by date) | about 3,000 points, under 1 hour | about 25,000 points, about 5 hours |
| Comments of each PR with 4+ threads, plus one commit check (about 2.5 calls each) | about 48,000 calls, about 10 hours | about 350,000 calls, about 70 hours |
| With GraphQL for the comments too (about 20 PRs per query, author and commit per thread) | about 3 hours | about 25 hours (not tested) |

Choosing repositories by review activity first (for example from GH Archive's review-comment events, which another
part of this research looks at) would cut the discovery stage further.

**What follows the crawl** (rates from the ContextCRBench pilot):

| Stage | Rate | 2,000 PRs (about 15,000 threads) | 6,000 PRs (1,000 repositories, one year) |
|---|---|---|---|
| Build the context levels on the laptop | 1 to 6 minutes per PR | 35 to 200 hours | 100 to 600 hours |
| Label the threads, thinking on | about 4 a minute | about 60 hours | about 190 hours |
| Review hunks in files with a reference, four levels, and judge | about 1,400 reviews an hour | about 60,000 reviews, about 45 hours | about 135 hours |

So the crawl is cheap and the dataset is limited by compute: a few thousand PRs is what one GPU server and one
laptop can process in weeks. A cheaper first labelling pass (thinking off, findings only) and building only the
four kept levels would help.

## 6. Risks

- **AI review tools.** They wrote 43% of the threads on heavily reviewed PRs, and some people now paste AI output into
  their own comments. A login list catches the tools' own accounts; it cannot catch human accounts posting tool
  output (the ContextCRBench audit found clang-tidy warnings posted that way). This also changes what "human review"
  means for 2025-2026 PRs: some human comments respond to or repeat the tool's.
- **Concentration.** A handful of busy repositories (database engines, cloud platforms) would dominate. Cap PRs per
  repository, as the ContextCRBench pilot did.
- **Bot PRs inflate the merged counts** (dependency updates); they rarely get review threads, so they do not inflate
  the yield.
- **Rate limits.** One token gives 5,000 calls an hour; GitHub also has secondary limits on bursts. The full top
  10,000 needs several days with one token, or GH Archive.
- **Recency is the main gain.** Every PR here is from December 2025 to December 2026, so no reviewer model released
  before late 2025 can have seen it. ContextCRBench's PRs are 2019 to early 2025.
- **Licences.** 20% of the sampled repositories have no licence GitHub recognises. Keep their PRs out of any released
  dataset, or release only ids and comment text.
- **The same caveats as ContextCRBench apply to the comments:** many threads are questions or notes rather than
  findings, a PR's threads are one reviewer's partial review, and labels have to come from a model.
