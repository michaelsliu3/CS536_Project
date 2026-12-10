# Large sources of review data: what exists, what fits, what it costs (December 9, 2026)

**Status: research only.** Nothing was downloaded, built or reviewed. Facts come from papers, dataset cards and
documentation (linked below), from a read-only probe of public Gerrit servers (`scripts/gerrit_probe.py`, results in
`results/gerrit_probe.json`), and from one read of GitHub's public events feed (`results/gh_events_check.json`).
Anything not checked against a primary source is marked **(not verified)**. Small samples are stated with their size.

## Summary

- **No ready-made dataset is larger than ContextCRBench and also fits.** The big corpora either drop the code at review
  time (CodeReviewer: 2.5 million commented hunks, but only the old file and the diff), cover one language (HistoryCR,
  Tufano et al.), or are small (CROP, FineCR, SWE-PRBench).
- **The largest fitting sources are ones we would mine ourselves:**
  1. **GitHub, from the top repositories, recent PRs** (the user's "top 10,000 repositories" idea). Proven at scale by
     CodeReviewer, which took the top 10,000 repositories per language and kept 1,161 with permissive licences:
     7.9 million PRs, 2.5 million commented hunks. Every review comment carries the commit it was made on and the
     diff hunk as the reviewer saw it. Main risks: AI review bots now write much of GitHub's review stream (15 of 25
     review comments in one read of the live feed), force-pushes lose 13 to 19% of reviewed commits, and raw threads
     are 37% non-findings (ContextCRBench reading).
  2. **Chromium's Gerrit:** about 166,000 merged changes a year written by people (3,200 in one week of June 2025),
     2.4 inline human review threads per change, 6 of 30 sampled changes with four or more. Every comment is tied to a
     patch set, so the reviewed code is always fetchable and nothing is lost to force-pushes. Main risk: the
     repository is huge, and our builder indexes the whole repository per change.
  3. **OpenStack's Gerrit (OpenDev):** about 26,000 merged changes a year, 3.1 human threads per change (sample of
     25), mostly Python, Apache-2.0. Same patch-set advantage, moderate repository sizes. Main risk: one language,
     long-studied (more likely seen by the reviewer model).
- **Preprocessing cost is dominated by building and labelling, not by finding data.** Discovery is cheap (BigQuery
  over GH Archive, or Gerrit's REST API). Building the context levels takes about 0.5 to 6 minutes per PR on the
  laptop, and labelling "is this a finding" needs a model call per thread (Section 5).

## 1. What we need

The yardstick of `extension/contextcrbench/results/alternatives.md`: review comments written by people at line or hunk
level; the code as the reviewer saw it; several comments per change; several languages; a licence that allows research
use; recent changes; ideally a label of what context a comment needs. From the ContextCRBench work: 37% of raw GitHub
threads are not findings, 10 to 15% are the author's own notes, 13 to 19% of reviewed commits are lost to
force-pushes, and a dataset may list only part of a review.

## 2. Comparison

| Source | Size | Languages | Years | Code at review time | Written by people | Licence | Preprocessing for us | Fit |
|---|---|---|---|---|---|---|---|---|
| **GitHub, own crawl** (top repositories) | Unbounded; CodeReviewer's crawl of 1,161 repos: 7.9M PRs, 2.48M commented hunks (pre-2022) | Any | Any, incl. 2025-2026 | Yes: each comment has `original_commit_id` and the hunk as reviewed; 13-19% of commits lost to force-push | Raw; bots must be removed; 37% non-findings | Repository licences differ; keep permissive ones (CodeReviewer did) | Discovery cheap; per PR 3-10 REST calls, a build, a label per thread | **Best, if bots and non-findings are filtered** |
| **Chromium Gerrit** | ~466k merged changes/year, ~166k by people (one week measured: 3,200 of 8,957) | C++ mostly; also JS/TS, Go, Python | 2013 to now | Yes: every comment names its patch set (`refs/changes/…`) | 2.4 human threads per human change (n=30); automation owns 64% of changes | BSD-style | Gerrit adapter for the builder; whole-repository indexing too big | **Large and clean; needs a scoped builder** |
| **OpenStack Gerrit (OpenDev)** | ~26k merged changes/year (26,753 in 2024, 25,537 in 2025) | Python mostly | 2011 to now | Yes, patch sets | 3.1 human threads per change (n=25), 0.7 by the owner | Apache-2.0 | Gerrit adapter; repositories moderate | **Good, one language** |
| Android (AOSP) Gerrit | ~51k merged changes/year (976 in one week) | Java, C++, Kotlin | 2008 to now | Yes, patch sets | 0.5 human threads per change (n=25) | Apache-2.0 | As above | Thin: few inline comments |
| LibreOffice Gerrit | ~15k merged changes/year | C++ | 2012 to now | Yes, patch sets | 0.04 per change (n=25) | MPL | As above | Too few inline comments |
| GerritHub | ~4,700 merged changes/year (90 in one week) | Mixed | | Yes, patch sets | 1.6 per change (n=25) | Per project | As above | Small |
| Qt Gerrit, Wikimedia Gerrit | (not probed: Qt answered 403, Wikimedia 429 with a robot policy) | C++ (Qt); PHP, JS (Wikimedia) | | Yes, patch sets | (not verified) | | Needs permission or a slower crawl | Possible, ask first |
| **CodeReviewer** (Microsoft, 2022) | 2.48M commented hunks in pre-training; ~138k for comment generation | 9 | Before 2022 | No: old file and diff hunk only; repo, PR and commit ids not in the documented format **(not verified)** | Human, filtered; author's own comments removed | Data from permissive repositories; dataset licence **(not verified)** | Would need re-crawling to get the code | Not usable as released |
| **Code Review Diffs** (Hugging Face, 2026) | 167k triplets from 725 repos, plus 51k negatives | 37 | **(not verified)** | A ~50-line chunk at the review commit; repo, PR number and file path kept, no commit SHA | Human only; kept only if the code changed after the comment | "other" | Re-lookup by PR and comment text, then rebuild | **Useful complement:** "changed after review" is a strong validity filter |
| HistoryCR (IEEE DataPort) | Java subset: 238k review comments, 42 repos | Java (+1 more, not named) | **(not verified)** | **(not verified)** | **(not verified)** | **(not verified)** | | Java only |
| Tufano et al. 2021-2022 | ~168k instances | Java | Before 2022 | Method-level code only | Human | **(not verified)** | | Not usable (no repository) |
| CROP (MSR 2018) | 50,959 reviews, 144,906 revisions, 11 systems | Java, C++ | Before 2018 | Yes: full snapshots per revision | Human | **(not verified)** | Small, old | Old |
| Chromium Conversations (Rietveld) | 2.86M comments, 2008-2016 | C++ | 2008-2016 | Patch set ids and line numbers | Human | **(not verified)** | Rietveld is gone; would map to old revisions | Old |
| ContextCRBench (reference) | 58,340 threads, 27,651 PRs | 10 | 2019-2025 | No; rebuild loses ~28% | Human, raw; 37% non-findings | Not stated | Built and measured (`extension/contextcrbench/`) | Baseline |

## 3. Gerrit in more detail

**Why Gerrit fits better than GitHub on one point:** a Gerrit comment is attached to a patch set, and every patch set
stays fetchable as `refs/changes/<last two digits>/<change>/<patch set>`. The code the reviewer saw is always there, so
the 13 to 19% force-push loss of GitHub does not happen. Comments also carry the exact line and file of that patch set.

**What the probe found** (read-only REST calls, June 2025 window, seeded samples of 25 to 30 changes; bots and CI
accounts removed by name and the `SERVICE_USER` tag; the change owner's own comments counted apart):

| Server | Merged changes per year | Human inline threads per change | Changes with 4+ human threads | Owner's own threads per change |
|---|---|---|---|---|
| OpenStack | 26,753 (2024), 25,537 (2025) | 3.12 | 3 of 25 | 0.72 |
| Chromium, changes by people | ~166,000 (3,200 in a week) | 2.43 | 6 of 30 | 0.43 |
| Android | ~51,000 (976 in a week) | 0.56 | 1 of 25 | 0.04 |
| GerritHub | ~4,700 | 1.64 | 3 of 25 | 0.52 |
| LibreOffice | 15,681 (2024), 14,913 (2025) | 0.04 | 0 of 25 | 0.08 |

Rough totals of human inline threads a year: Chromium about 400,000; OpenStack about 80,000; Android about 28,000.
These rest on samples of 25 to 30 changes and are order-of-magnitude figures.

**Notes:**
- googlesource servers (Chromium, Android) refuse start offsets past page 100, so a year has to be walked in
  short windows; OpenStack allowed counting by offset.
- Qt's server refused anonymous REST (403) and Wikimedia asked for its robot policy (429); both need a slower,
  polite crawl or permission.
- Chromium: 64% of merged changes in the measured week were owned by automation (autorollers, copybots, CI); they
  must be dropped. Its main repository is very large; our tracer indexes the whole repository per change, which would
  not work there without restricting it to the touched directories.

**Existing Gerrit datasets** are older and smaller than a fresh crawl: CROP (11 systems, 50,959 reviews, with code
snapshots, 2018), Yang et al. MSR 2016 (OpenStack, Qt, AOSP, LibreOffice, Eclipse), Hamasaki et al. 2013, the
OpenStack and Qt studies (for example 432,585 comments from Nova, Neutron, Qt Base and Qt Creator in a 2023 security
study), the Turzo and Bosu usefulness labels (2,654 OpenStack Nova comments labelled useful or not), and Chromium
Conversations (Rietveld, 2.86 million comments 2008-2016). The usefulness labels are worth reusing to check a
"finding" labeller.

## 4. GitHub at scale

**GH Archive / BigQuery.** One read of GitHub's public events feed (298 events, December 9, 2026) shows what a
`PullRequestReviewCommentEvent` carries today: the comment's `body`, `path`, `diff_hunk`, `commit_id`,
`original_commit_id`, `position`, `original_position`, `in_reply_to_id`, `pull_request_review_id`, `created_at` and
`user` (with `type`), and only the PR's `id`, `number`, `base` and `head`.

- **Since October 7, 2025 GitHub trims these payloads** ([changelog](https://github.blog/changelog/2025-08-08-upcoming-changes-to-github-events-api-payloads/)):
  `author_association` is gone from review-comment events, and so are `line`, `side` and `start_line` (confirmed in
  the feed). The diff hunk and the commit ids remain, so a comment can still be placed; whether it was the PR's author
  needs a REST call per PR.
- **Older years** carry the full objects (older GH Archive rows, **not verified** here field by field).
- **Volume:** tens of millions of review-comment events a year **(not verified; estimate)**. A `COUNT(*)` dry run on
  BigQuery would settle it.
- **Cost:** BigQuery on-demand is $6.25 per TiB scanned after 1 TiB free each month (Google's pricing page, localized
  copies). A day of GH Archive is reported at 3 to 15 GB, so a year is roughly 1 to 5 TiB: tens of dollars per year of
  data scanned **(estimate)**.
- **What it does not give:** the code, whether the comment was resolved, edits and deletions after the event, and
  (since October 2025) who is the PR's author. A mining study also reported missing comments, so it should be used to
  find PRs, with REST for the details.
- **Bots:** in the 25 review comments of that one read, 15 came from bot accounts (CodeRabbit, Codex, others) and one
  more looked automated. Recent GitHub review data is now largely AI-written, which is AACR-Bench's problem again, so
  bot accounts and AI-review signatures must be filtered, and PRs whose human comments answer a bot need care.

**GitHub REST limits** ([docs](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)):
5,000 requests an hour per user token (15,000 for an Enterprise Cloud app), at most 100 concurrent requests and 900
points a minute per endpoint. The ContextCRBench lookup used 3 to 10 calls per PR, so one token handles 500 to 1,500
PRs an hour.

**Commits lost to force-pushes.** GitHub documents that such commits become orphaned; reports differ on how long they
stay fetchable by SHA (**not verified**). Software Heritage's raw snapshots include GitHub's `refs/pull/*/head` refs
(its graph export drops them), so some lost PR heads may be recoverable there **(not verified)**.

**Other large GitHub crawls:** GHTorrent's last dumps date from 2019 to 2021 and it is not maintained **(not
verified)**; Software Heritage archives code, not review comments; a 2026 Mendeley dataset lists 4 million PRs and
6.3 million comments over 3,472 repositories (whether they are inline review comments is **not verified**).

## 5. Plans for the three best options

All three reuse `scripts/dataset/build_dataset.py`, which reads an AACR-shaped `positive_samples.json` with a source
(base) and a target (reviewed) commit per entry, and the labelling and review scripts. Rates come from the
ContextCRBench pilot (30 PRs built in 28 minutes, median 26 seconds per PR, slowest about 6 minutes; labels about 4 a
minute with thinking on; about 1,400 reviews an hour).

### Plan A: our own GitHub dataset from the top repositories, 2024-2026 PRs

1. **Repositories:** the top repositories by stars per language with a permissive licence and steady review activity
   (CodeReviewer's rule: top 10,000 per language, keep permissive licences; about 1,000 to 1,500 remain).
2. **Find PRs** with BigQuery over GH Archive: review-comment events grouped by repository, PR and
   `original_commit_id`, bots removed (user type, `[bot]` logins, known AI reviewers), keep PRs with four or more
   human threads on one commit. One query per year of data, roughly 1 to 5 TiB scanned.
3. **Look up each PR** with REST, as the ContextCRBench lookup does (PR author, all comments, the reviewed commit still
   there): 3 to 10 calls per PR.
4. **Build** with the unchanged builder; **label** each thread (finding or not, kind, context, severity); review and
   judge.

| For 2,000 PRs (about 12,000 threads) | Cost |
|---|---|
| Discovery | One BigQuery query per year (tens of dollars at most) |
| REST lookups | 6,000 to 20,000 calls: 1.5 to 4 hours with one token |
| Build | 2,000 × 0.5 to 6 min: 15 to 100 hours of laptop time; parallel on several machines |
| Labels | 12,000 threads: about 50 hours with thinking on, or a fast first pass without thinking then thinking on the rest |
| Reviews at four levels, judging | about 45,000 reviews: about 35 hours, plus about 10 for judging |

### Plan B: OpenStack Gerrit (and GerritHub)

1. **Find changes** with Gerrit REST: merged changes per year, then each change's comments; keep changes with four or
   more human threads on one patch set. About 2 calls per change, 52,000 calls for a year of OpenStack; no published
   hard limit, so throttle to a few a second (**not verified**).
2. **Adapter** (about a day of coding, a new module): write `positive_samples.json` with `target_commit` = the patch
   set's revision, `source_commit` = its parent, and the change's commit message as the PR text; fetch with
   `git fetch origin refs/changes/NN/CHANGE/PS`. The builder today expects a GitHub PR URL, so the adapter supplies
   the URL field and the PR text itself.
3. Build, label, review, judge as in Plan A. No force-push loss; author notes removed by the owner's account id.

Yield: about 3,000 changes a year with four or more human threads **(estimate from 3 of 25)**, mostly Python.

### Plan C: Chromium Gerrit, changes written by people

As Plan B, with two extra steps: drop the 64% of changes owned by automation, and restrict the tracer to the
directories a change touches (a new builder option), because indexing the whole repository per change is out of reach.
Yield: about 33,000 changes a year with four or more human threads **(estimate from 6 of 30)**, mostly C++.

## 6. Risks shared by every option

- **Non-findings:** 37% of raw GitHub threads by reading; no reason to expect Gerrit to differ much. A labeller is
  needed whatever the source, and it should be checked against hand labels (ours, or Turzo and Bosu's 2,654).
- **AI reviewers:** from 2024 on, bot reviews are common on GitHub and humans reply to them. Filtering by account
  type misses bots posted through personal accounts (3 of 150 ContextCRBench threads were clang-tidy output).
- **Contamination:** the newest data (2025-2026) is least likely to be in the reviewer's training data, but it is
  also where AI reviews are densest.
- **Licences:** review comments are users' content under GitHub's or the Gerrit host's terms; code licences differ by
  repository. Keep permissive repositories and release only ids and scripts, as CodeReviewer did with licences.
- **The method's own limits** (one judge model, about 1.5 findings per hunk at every level) do not depend on the source.

## Sources

- [CROP, MSR 2018](https://discovery.ucl.ac.uk/10046214/1/msr18ds.pdf), [CROP site](https://crop-repo.github.io)
- [Tufano et al. 2022, arXiv 2201.06850](https://arxiv.org/abs/2201.06850v1), [Zenodo 4841310](https://zenodo.org/record/4841310)
- [CodeReviewer, arXiv 2203.09095](https://ar5iv.labs.arxiv.org/html/2203.09095), [README](https://raw.githubusercontent.com/microsoft/CodeBERT/master/CodeReviewer/README.md), [Zenodo 6900648](https://zenodo.org/record/6900648)
- [Code Review Diffs, Hugging Face](https://huggingface.co/datasets/ronantakizawa/github-codereview/blob/main/README.md)
- [HistoryCR, IEEE DataPort](https://ieee-dataport.org/documents/historycr-0)
- [Chromium Conversations, ConvoKit](https://convokit.cornell.edu/documentation/chromium.html), [Zenodo 2590548](https://zenodo.org/records/2590548)
- [Usefulness of code review comments (Turzo and Bosu), arXiv 2307.00692](https://arxiv.org/pdf/2307.00692)
- [Security defects in OpenStack and Qt reviews, arXiv 2307.02326](https://arxiv.org/pdf/2307.02326)
- [Yang et al., MSR 2016 slides](https://www.slideshare.net/slideshow/msr16yang/62037917)
- [GitHub Events API payload changes, 2025](https://github.blog/changelog/2025-08-08-upcoming-changes-to-github-events-api-payloads/)
- [GitHub REST rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)
- [BigQuery pricing](https://cloud.google.com/bigquery/pricing)
- [Mining GitHub data in 2022](https://levelup.gitconnected.com/how-to-mine-github-data-in-2022-e9c70b3f61d3)
- [Software Heritage graph export filter (forge ticket T2459)](https://forge.softwareheritage.org/T2459), [Software Heritage recovery TIL](https://til.simonwillison.net/github/software-archive-recovery)
- [GitHub: commit exists on GitHub but not in a clone](https://help.github.com/articles/commit-exists-on-github-but-not-in-my-local-clone)
- [Mendeley PR dataset (2026)](https://data.mendeley.com/datasets/xxf9nh6y9s/2)
- Gerrit servers probed: review.opendev.org, chromium-review.googlesource.com, android-review.googlesource.com,
  gerrit.libreoffice.org, review.gerrithub.io (codereview.qt-project.org and gerrit.wikimedia.org refused)
