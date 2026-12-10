# Test build: PRs from our own GitHub crawl through the unchanged builder (December 10, 2026)

**Status: run once, on the laptop, read-only REST calls.** The question: do PRs found by the crawl go through our
existing builder (`scripts/dataset/build_dataset.py`) unchanged, how long does that take, and what goes wrong? The
user approved cloning about 10 repositories of at most 2 GB each.

## Summary

- **All 13 PRs built on the first run, with no change to the builder,** in 5 min 40 s together: median 18 s per PR,
  longest 59 s (30 s of that a retry after a GitHub 502). The ContextCRBench pilot took a median of 26 s and up to
  about 6 min on its largest repositories.
- **The build reproduces the code the reviewer saw:** every one of the 74 references lands on exactly one hunk, the
  commented line has the same text as on GitHub for all 74, and the hunk matches GitHub's line for line up to the
  comment for 73 (the last differs only in where git and GitHub start the hunk).
- **74 references from 13 PRs: 5.7 per PR** (AACR-Bench 7.7, ContextCRBench comment-heavy PRs 3.4).
- **For 12 of 13 PRs the reviewed commit is not the PR's head,** so building at the reviewed commit matters here as it
  did on ContextCRBench.
- **The 2,000-PR build estimate (35 to 200 hours) is too high for repositories like these:** at 15 to 60 s per PR,
  2,000 PRs take about 10 to 30 hours. The upper end still holds for the very large repositories that hold much of the
  review (Section 5).

## 1. The PRs

From the 37 PRs of the first round with 4+ human review threads on one reviewed commit that still exists
(`activity_threads.json`), seed 536, at most 1 per repository and 2 per language, repository at most 2 GB on GitHub,
PR at most 30 files and 2,000 changed lines (`scripts/test_build_select.py`). `thoughtbot/guides` (3 of the 37) was
left out: it is a style guide in Markdown with no code for the builder.

| PR | Language | Repository on GitHub | Files, lines changed | Human threads on the reviewed commit (kept) | Hunks (in a file with a reference) | Build time |
|---|---|---|---|---|---|---|
| rancher/rancher 57641 | Go | 191 MB | 6, 745 | 6 | 12 (9) | 24 s |
| moby/buildkit 7233 | Go | 69 MB | 1, 16 | 2 | 2 (2) | 20 s |
| zxing/zxing 2077 | Java | 245 MB | 3, 124 | 4 | 10 (9) | 18 s |
| azahar-emu/azahar 1769 | C++ | 87 MB | 10, 544 | 6 | 11 (5) | 21 s |
| google/gemma.cpp 903 | C++ | 12 MB | 11, 1,233 | 15 | 22 (4) | 59 s (one retry) |
| jsdom/jsdom 4156 | JavaScript | 64 MB | 1, 46 | 4 | 2 (2) | 48 s |
| jellyfin/jellyfin 16944 | C# | 80 MB | 2, 293 | 7 | 10 (9) | 18 s |
| Orange-OpenSource/hurl 4853 | Rust | 770 MB | 5, 496 | 2 | 5 (2) | 16 s |
| lldap/lldap 1456 | Rust | 4 MB | 1, 380 | 8 | 6 (6) | 14 s |
| mgba-emu/mgba 3726 | C | 63 MB | 12, 254 | 6 | 23 (7) | 34 s |
| arendst/Tasmota 24300 | C | 287 MB | 2, 543 | 4 | 8 (8) | 34 s |
| wger-project/wger 2344 | Python | 93 MB | 6, 162 | 5 | 9 (7) | 16 s |
| livewire/livewire 10293 | PHP | 53 MB | 4, 74 | 5 | 11 (11) | 16 s |

**Left out by the limits, 5 of the 18 candidates looked at:** MariaDB/server 5763 (repository 2.1 GB), and four PRs
over the size limit: microsoft/aspire 21527 (95 files, 17,620 lines), 0xJacky/nginx-ui 1688 (50 files, 23,038 lines),
moby/buildkit 6740 (56 files, 4,051 lines), jellyfin/jellyfin 15926 (31 files). Heavily reviewed PRs are often large:
about a quarter of the qualifying PRs looked at would not pass the pilot's size limit.

## 2. References kept

Converted to the ContextCRBench pilot's AACR-shaped `positive_samples.json` (`source_commit` = the PR's base,
`target_commit` = the reviewed commit with the most human threads, lines from each comment's own diff hunk with the
pilot's `ccrb.commented_line`, unchanged). Who wrote a thread follows the first round's rule (`activity.py writer`).

| | Threads |
|---|---|
| Human top-level threads in the 13 PRs | 91 |
| On the reviewed commit chosen | 79 (87%) |
| Kept as references | 74 |
| Lost: GitHub returned an empty diff hunk with the comment | 4 |
| Lost: a comment on a whole file, not a line | 1 |

The empty diff hunks are new: the ContextCRBench lookups did not meet them. GitHub's REST answer gives no hunk for
some comments; their line could be taken from the comment's other fields, but plan.md (Section 3.3) found those fields
unreliable, so they are dropped here.

## 3. Checks

The ContextCRBench pilot's own check (`scripts/dataset/contextcrbench.py check`, unchanged; `scripts/test_build_refs.py`
writes the reviewed hunks it compares against):

| Check | Result |
|---|---|
| PRs built | 13 of 13 |
| Reference lands on exactly one hunk | 74 of 74 |
| Commented line has the same text as on GitHub | 74 of 74 |
| The built hunk is the code the reviewer saw, line for line up to the comment | 73 of 74 |
| Comment text appears in a level (an answer leaking into the input) | 0 |

The one difference (wger 2344): the commented line and its text agree, but git and GitHub start that hunk at
different lines, so the line-for-line comparison fails. The builder's own audit warned on three PRs that the
callers search skipped link types its graph does not have, which is the same warning AACR's build gives.

## 4. Hunks and tokens

| | Test build (13 PRs) | ContextCRBench pilot (30 PRs) | AACR-Bench (185 PRs) |
|---|---|---|---|
| Hunks per PR | 10.1 | 14.4 | 9.8 |
| Hunks in a file with a reference, per PR | 6.2 | 3.6 | 9.8 (only those were reviewed) |
| Mean input tokens per hunk, `H01_min` / `H02_function` / `H03_file` / `H04_callees1`, all hunks | 916 / 1,332 / 2,360 / 2,785 | 787 (H01), 2,161 (H03) | 563 / 1,173 / 2,039 / 3,248 (reviewed hunks) |
| Same, hunks in a file with a reference | 974 / 1,517 / 2,547 / 3,086 | 708 / 1,368 / 2,198 / 3,066 | |

The inputs are the same size as before, so review costs per hunk carry over.

**Disk:** the builder fetches only the history it needs, so the 13 clones take 898 MB together (5 MB to 279 MB each)
against 1.9 GB that GitHub reports for the full repositories. `context_levels.jsonl` is 3.5 MB. The clones are kept
in `extension/data/datasets/own_pilot/.work/repos/` (git-ignored) and can be deleted.

## 5. What this means for the 2,000-PR estimate

- **Building is faster than estimated for repositories of this size.** Median 18 s and mean 25 s per PR, against the
  1 to 6 minutes used in `own_dataset_yield.md`. At that rate 2,000 PRs take about 14 hours, and the clone of a
  repository is reused for all its PRs (`--keep-repos`).
- **The upper end still applies to the largest repositories.** The PRs here come from repositories of 4 MB to 770 MB.
  The busy repositories that hold most of the heavily reviewed PRs include large ones (MariaDB/server is 2.1 GB; the
  ContextCRBench pilot's nodejs/node and dotnet/runtime took about 6 min each). A crawl weighted toward them sits
  between about 15 and 100 hours; a cap per repository keeps it near the low end.
- **The losses that matter come before the build:** the PR size limit (about a quarter of heavily reviewed PRs), the
  reviewed commit (87% of human threads are on the chosen one), and empty diff hunks (4 of 79). The build itself
  lost nothing.
- **Not tested here:** repositories over 2 GB, PRs over the size limit, and anything about whether the threads are
  findings (that is the hand audit's job).

## Files

- `scripts/test_build_select.py`: choice and conversion; `scripts/test_build_refs.py`: the reviewed hunks for the check.
- `extension/data/datasets/own_pilot/` (git-ignored): `positive_samples.json`, `context_levels.jsonl`,
  `work/selection.json`, `work/check_report.json`, `logs/`, `build_run1.log`, and the clones in `.work/repos/`.
