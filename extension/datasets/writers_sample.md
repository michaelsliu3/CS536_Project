# Who writes the review threads on heavily reviewed PRs (December 10, 2026)

**Status: measured on a seeded sample drawn from the census, read-only GitHub REST API. Nothing downloaded, nothing
built.** The first-round estimate (`own_dataset_yield.md`) read 116 PRs from 60 repositories and scaled them by a
search-based count of heavily reviewed PRs. This round draws the PRs from the census, which counts every merged PR of
each repository directly, and weights each sampled PR by how many heavily reviewed PRs its repository has.

## Summary

- **About 50,000 PRs a year qualify** [29,000, 77,000], with about **390,000 human threads on the chosen commit**
  [219,000, 601,000]. This is close to the first round's 45,000 [16,000, 82,000], with a narrower interval. It
  leaves out the few largest repositories (more than 20,000 merged PRs in all), which the census reads last.
  About 40,000 of the qualifying PRs pass the test build's size limit (at most 30 files and 2,000 changed lines).
- **Qualifying** means 4 or more threads written by people on one reviewed commit, and that commit still exists.
  - Of all PRs with 4+ review threads, **17%** qualify [9, 34].
  - Counting each repository's PRs alike (at most 4 per repository), **32%** qualify (123 of 379). This is the same
    as the first round's 31.9%.
  - The two differ because the repositories that produce the most heavily reviewed PRs lean heavily on AI review.
- **A qualifying PR carries about 7.7 human threads on its chosen commit** [6.5, 9.2] (7.2 counting repositories
  alike; median 5, maximum 57). AACR-Bench has 7.7 references per PR.
- **AI review tools write most of the threads on heavily reviewed PRs:**
  - **62%** of top-level threads [40, 77], against 33% by people [19, 53], 3% by the PR author and 2% by other bots;
  - counting repositories alike: AI tools 42%, people 47%;
  - 77% of heavy PRs have at least one AI-tool thread [57, 88];
  - GitHub Copilot and CodeRabbit write most of them.
- **AI tools are the main reason a heavy PR fails.** For 68% of heavy PRs (44% counting repositories alike), fewer
  than 4 threads are by people and AI tools make up the rest. Human threads spread over several commits is the second
  reason: 7.5% (12%).
- **Yield is concentrated:**
  - one repository holds 26% of the frame's heavily reviewed PRs, and 14% of the estimated qualifying PRs;
  - 10 repositories hold 66% of the qualifying PRs;
  - with a cap of 50 qualifying PRs per repository a year, the yield is about 32,000; with a cap of 100, about 41,000.
- **The reviewed commit almost always still exists** (95% [82, 100]; 98.5% counting repositories alike). It is
  almost never the PR's last commit (2%), so every PR has to be rebuilt at the reviewed commit, as the test build did.
- **The writer rule needs two fixes:**
  - Eight LLM review bots were missing from the AI-tool list: Gitar, Aikido, nexus-check, robin-agent (Open SWE),
    Corridor, Superagent, the openJiuwen collaboration bot and Codacy's AI reviewer. Their threads were counted as
    other bots, never as people, so the human counts do not change.
  - The AI names should only match bot accounts. Names such as Devin, Jules or Claude can be people's logins. In
    this sample no person was caught by that, but the rule as written could do it.

## 1. Frame and sample

| Step | What |
|---|---|
| Frame | Positions 1 to 240 of the census's seeded random order over the 6,996 non-archived repositories (stars above 6,380, our 11 languages). All 240 were read by the census when the frame was frozen: 236 saved, and 4 giants (Homebrew/homebrew-core, MetaMask/metamask-extension, BerriAI/litellm, apache/camel) left for the end of the census and left out here. |
| Window | PRs merged from December 10, 2025 to December 9, 2026. |
| Heavy PR | 4 or more review threads by any writer (the census's thread count). 9,994 heavy PRs in 112 of the 236 repositories; the median repository with any has 14; the largest have 2,626, 1,245, 601, 561 and 493. |
| Base sample | Seeded (536) per repository: at most 4 heavy PRs from each of the 112 repositories, 379 PRs. |
| Top-up | The 18 repositories with 100 or more heavy PRs get 20 sampled PRs each (288 more, 667 in all), so the weighted figures do not rest on 4 PRs of a repository that holds a quarter of the frame. |
| Per PR | `pulls/N`, every page of `pulls/N/comments`, and `commits/SHA` for the commit with the most human threads. |
| Writer | `activity.writer`: AI review tool by account name, other bot, PR author, person. It adds the AI tools listed in `writers_sample.py`, for bot accounts only. |
| Weights | Each sampled PR stands for (heavy PRs of its repository) / (sampled PRs of its repository). The "repositories alike" figures use the base sample unweighted. |
| Intervals | 95%, 2,000 resamples of repositories (the PRs of a repository move together). |
| API | REST core only: 1,709 calls (no search, no GraphQL). 3,087 core calls were left at the end. |

## 2. Results

| | Weighted by heavy PRs [95%] | Repositories alike (base, n = 379) |
|---|---|---|
| **Qualifies** (4+ human threads on one existing commit) | **17.4%** [8.7, 33.9] | **32.5%** (123) |
| Qualifies and within the size limit | 13.9% [6.9, 27.1] | 26.1% |
| **Human threads on the chosen commit, if qualifying** | **7.72** [6.49, 9.16] | **7.22** |
| Within the size limit, if qualifying | 80.1% [71.8, 88.0] | 80.5% |
| Chosen commit still exists (PRs with any human thread) | 94.6% [82.5, 100] | 98.5% |
| Chosen commit is the PR's last commit, if qualifying | 1.8% [0.2, 4.6] | 4.9% |
| PRs with at least one AI-tool thread | 77.2% [56.7, 88.4] | 50.9% |

**Who writes the top-level threads** (base: 3,380 threads; 8.9 per PR):

| Writer | Weighted [95%] | Repositories alike |
|---|---|---|
| People (not the PR author) | 33.1% [19.0, 53.5] | 47.0% |
| PR author (notes on their own PR) | 3.1% [1.3, 5.7] | 5.3% |
| **AI review tools** | **61.7%** [40.1, 77.4] | **42.2%** |
| Other bots (CodeQL, clang-tidy, Vercel, ...) | 2.1% [0.6, 4.7] | 5.5% |

AI-tool threads in the base sample (1,427 in all): Copilot 751, CodeRabbit 363, Codex 111, Cursor Bugbot 40,
nexus-check 38, Greptile 31, openJiuwen collaboration bot 20, Gitar 17, cubic 9, a Claude-based reviewer 9,
robin-agent 8, Sourcery 7, Gemini Code Assist 7, Devin 6, Qodo 5, others 5. People wrote 300 replies to AI-tool threads.

**Why heavy PRs do not qualify:**

| | Weighted | Repositories alike |
|---|---|---|
| Qualifies | 17.4% | 32.5% |
| Under 4 human threads; AI-tool threads make up the rest | **68.1%** | **43.5%** |
| 4+ human threads, but spread over several commits | 7.5% | 11.9% |
| 4+ only when the PR author's own notes are counted | 3.9% | 7.1% |
| Under 4 human threads, other | 1.9% | 4.5% |
| 4+ human threads on one commit, but the commit is gone | 1.3% | 0.5% |

A dataset that built each PR at every reviewed commit, not only the commit with the most threads, would add some of
the 7.5 to 11.9% whose human threads are spread out. On qualifying PRs, 73% of the human threads lie on the chosen
commit (888 of 1,219).

Qualifying base PRs by language: TypeScript 36, Python 20, Rust 14, Go 12, C++ 10, Java 10, Ruby 7, JavaScript 6,
C 3, PHP 3, C# 2. Of the 888 human threads on their chosen commits, 26 have an empty diff hunk and 8 are about a whole
file; the build drops these (about 4%).

## 3. Yield per year

The frame's heavy PRs are scaled to all 6,996 non-archived repositories (×29.15) and multiplied by the weighted shares
above. The interval resamples the frame's repositories for both the count and the shares.

| | Per year [95%] | First round |
|---|---|---|
| PRs with 4+ review threads (census count, giants left out) | 291,000 | 141,000 [52,000, 243,000] |
| **Qualifying PRs** | **50,500** [28,900, 77,200] | 45,000 [16,000, 82,000] |
| **Human threads on the chosen commit** | **390,000** [219,000, 601,000] | 340,000 [114,000, 664,000] |
| Qualifying and within the size limit | 40,500 | |
| Repositories with any qualifying PR (65 of 236 in the frame) | about 1,900 | |

The census counts twice as many heavy PRs as the first round estimated. It also finds that they sit in repositories
where AI tools write most threads, so a smaller share of them qualify. The two effects cancel, and the yield barely
moves.

**Concentration.** The largest repository accounts for 14% of the estimated qualifying PRs, the largest 5 for 48% and
the largest 10 for 66%. A dataset will want a per-repository cap:

| Cap on qualifying PRs per repository a year | 25 | 50 | 100 | 200 | none |
|---|---|---|---|---|---|
| Qualifying PRs a year | 22,300 | 31,700 | 40,700 | 48,200 | 50,500 |

## 4. Checking the writer rule

`scripts/writers_filter_check.py` reads the cached answers and lists every account the rule sorts.

- **Called AI tools:** all are app or bot accounts: Copilot, CodeRabbit, Codex, Cursor, Greptile, cubic, Qodo, Devin,
  Sourcery, Gemini Code Assist, and a Claude-based reviewer. No person was caught by the name list. The rule matches
  substrings such as `devin`, `jules`, `claude`, `cursor` and `kiro`, which can be people's logins, so it should apply
  them to bot accounts only.
- **Called other bots,** before the fix: the eight accounts named in the summary write LLM review prose. This was
  checked by reading one of their top-level comments each. They are now counted as AI tools (364 threads across the
  667 PRs). The accounts left as bots post CodeQL, clang-tidy or deploy notices, or say their findings are
  deterministic.
- **Called people:** 255 accounts, 3,151 threads. A screen for tool-like names, non-user account types or accounts
  active in 3 or more sampled repositories flagged 3 accounts (9 threads). Two are people; one is a deleted account.
- **Not checkable by account:** people who paste AI output under their own name. That is the hand audit's question.

## 5. Limits

- **The frame is 240 of 6,996 positions (3.4%).** The intervals come mostly from a handful of repositories that hold
  most heavy PRs. A larger frame from the finished census narrows them; the scripts rerun on a new `K_TARGET`, and
  cached answers are not asked again.
- **The giants are left out.** There are 4 of 240 in the frame, so about 117 in all. Some are bot-driven (Homebrew),
  but MetaMask, litellm and camel are reviewed by people, so the yield is a lower bound in that respect.
- **The writer is judged by account only.** AI text posted by a person counts as a person's.
- **"Commit exists"** means the REST commits endpoint returns it. The test build fetched all 13 such commits.
- The heavy-PR count is the census's thread count when the census read the repository. Threads added later are missed.

## 6. Files

| File | What |
|---|---|
| `scripts/writers_sample.py` | `fetch` freezes the frame (`K_TARGET`, default 240), draws the sample and reads it; `analyze` writes the tables. |
| `scripts/writers_filter_check.py` | The writer-rule check (cached answers only; console lists accounts, the saved file counts only). |
| `results/writers_sample.json` | All figures above. |
| `results/writers_filter_check.json` | Account counts by writer class (tool and app accounts named, people not). |
| `../data/datasets/writers/sample.json` | Per-PR records (no usernames), the frame and heavy-PR counts. Local only. |
| `../data/datasets/writers/human_threads.jsonl` | All 3,151 human top-level threads of the 667 PRs with path, lines, commit, diff hunk, body and replies; replies carry a role (person, PR author, AI tool, bot), not a name; @-mentions masked. Local only. |

Reproduce (core API only; about 1,700 calls without the cache):

```bash
K_TARGET=240 .venv/bin/python extension/datasets/scripts/writers_sample.py fetch
.venv/bin/python extension/datasets/scripts/writers_sample.py analyze
.venv/bin/python extension/datasets/scripts/writers_filter_check.py
```
