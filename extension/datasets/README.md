# Which dataset, and is it enough for a paper? (December 9, updated December 10, 2026)

**Status: research only; nothing decided.** This page puts together four write-ups done the same day:

| Write-up | Question |
|---|---|
| [../contextcrbench/README.md](../contextcrbench/README.md) | Does ContextCRBench still have AACR-Bench's problems? |
| [large_sources.md](large_sources.md) | Is there a larger ready-made source that fits (Gerrit, GH Archive, other corpora)? |
| [own_dataset_yield.md](own_dataset_yield.md) | What would our own crawl of the top 10,000 GitHub repositories yield, at what cost? Second round (December 10): a census of 469 random repositories (148,756 merged PRs), 667 heavy PRs' writers, 150 recent threads read by hand, 13 PRs built, GitHub's terms |
| [../publication/assessment.md](../publication/assessment.md) | What a conference paper needs, which venue, which deadline |

The surveys and audits were done by Claude subagents; facts they could not verify are marked in each file.

## The options

| Option | Reachable size | Code as reviewed | Human comments | Dates | Licence | Preparation | Main risk |
|---|---|---|---|---|---|---|---|
| **ContextCRBench, comment-heavy PRs** | 3,550 PRs; about 6,500 findings, about 11,000 with GitHub's unlisted threads | Rebuilt at the reviewed commit; 72% of threads survive | Yes, raw; 37% are not findings | 2019 to 2025 (22% before 2021) | **None stated**: cannot redistribute a cleaned copy | The pilot pipeline exists: lookup, build, label | Old PRs (contamination); no release possible |
| **Our own GitHub crawl, last 12 months** | Top repositories: about 40,000 to 50,000 qualifying PRs a year (roughly 20,000 to 80,000), 7.7 human threads each; 86% of those threads are findings | The reviewed commit exists for 95% (rebuild needed: it is the last commit 2% of the time) | **AI review tools write 62% of the threads on heavily reviewed PRs**; 7% of "human" threads are pasted agent output with visible markers | Dec 2025 to Dec 2026 | 57% of the yield in permissive repositories; crawling allowed for research with an open-access paper | Discovery 2 to 17 h; writers 3 to 6 h of API; for 2,000 PRs: build about 14 h (13 of 13 test PRs built), labels up to 60 h, reviews about 45 h | AI review tools; concentration (10 repositories hold half); 39% TypeScript |
| **Chromium Gerrit** | About 400,000 human inline threads a year | Every comment is tied to a fetchable patch set: no force-push loss | Mostly (about 166,000 human-written changes a year) | Current | BSD | A Gerrit adapter (about a day) and a tracer that indexes only part of a huge repository | One project, mostly C++; huge repository |
| **OpenStack Gerrit** | About 80,000 threads a year | Patch sets always fetchable | Mostly | Current | Apache-2.0 | The same Gerrit adapter; moderate repositories | Mostly Python; much studied, so more likely seen by models |
| **SWE-PRBench** | 350 PRs | Base and head commits | Human only, filtered | 2025 to 2026 | CC BY 4.0 | Small | Too small to train on; a test set |
| CodeReviewer, Code Review Diffs | 2.48 million and 167,000 comments | **No**: a diff or a chunk only, no commit | Yes | Older (CodeReviewer before 2022) | Varies | A full re-lookup and rebuild | Not usable as is |

## What this means

- **No ready-made dataset is larger than ContextCRBench and fits.** The larger sources that fit are ones we would mine
  ourselves: our own GitHub crawl, Chromium or OpenStack Gerrit.
- **Data is not the limit; compute is.** Our own crawl finds about 40,000 to 50,000 suitable PRs a year. Building is
  fast (median 18 seconds per PR in the test build); labelling and reviewing at four levels cost the most. A realistic
  build is about 2,000 PRs, about 15,000 human threads, about 10 times AACR-Bench.
- **Recent human comments are clean, but no more context-hungry.** 86% are findings (ContextCRBench 57%), but our
  levels would help on 12% of them, the same ceiling as ContextCRBench and AACR (10 to 14% of comments on all three).
  A bigger dataset gives more such comments in number, not in share. Most comments that need context need
  conventions, callers, other files or outside knowledge; raising the share needs levels that bring those.
- **AACR's AI-reference problem comes back on recent GitHub data.** AI review tools now write most review threads on
  heavily reviewed PRs (62%, weighted by repository). A recent crawl needs a filter for tool accounts and for tool output
  pasted by people, checked by hand. Gerrit projects have less of this and lose no reviewed code.
- **Noise depends on the source and on the filtering.** On ContextCRBench a third of threads are not findings (37%,
  including the PR author's own notes); on recent GitHub threads by people other than the author, after the AI-tool
  filter, only 12% are not (hand_audit_recent.md). Any dataset still needs a labeller checked against hand labels (the
  two sets of 150 threads read by hand are a start; Turzo and Bosu's 2,654 labelled OpenStack comments are another).

## Is it enough for a paper?

From [../publication/assessment.md](../publication/assessment.md):

- **The most publishable paper now is an empirical one:** more code per hunk does not make an LLM reviewer find more
  reference comments, it swaps them; one request per hunk beats a coding agent on the same model; learned selectors
  barely beat chance, for reasons we can measure. Target: **ASE 2027 research track, abstract March 4, paper March 10,
  2027** (verified). Short version: AIware 2027 (February 26) or an FSE 2027 workshop (February 11).
- **For that paper the dataset is not the bottleneck.** ContextCRBench's second pilot (about 200 comment-heavy PRs) or
  SWE-PRBench is enough as the second, human-written dataset. What reviewers would reject on today is elsewhere:
  1. one reviewer model of one family (add a strong closed model and another open family);
  2. a judge that is the reviewer's own model and was never checked against people (two people grade about 200
     pairs; a second judge from another family rescores the table);
  3. one dataset whose references are mostly AI-written (the second dataset above).
- **A bigger dataset matters for two other papers:** a method paper, only if the second pilot shows that context really
  helps on human comments; and a dataset paper (NeurIPS 2027 Evaluations and Datasets, about May; MSR 2028 data
  showcase, about October to November 2027), which ContextCRBench cannot be, because it has no licence. Our own crawl
  of permissively licensed repositories, or Gerrit, avoids that.
- The assessment puts the empirical paper at about 20 to 30% at ASE's main track with those additions and 60 to 80% at
  a workshop. These are rough judgements, not measured rates. One novelty risk: SWE-PRBench (March 2026) already
  reports that models get worse as more context is added, so the paper has to lead with what is new here (the
  swapping, the outcome table, the agent comparison, the selectors).

## Recommendation (mine, not decided)

1. **Now to March:** the empirical paper for ASE 2027. Spend the time on reviewer models, the judge check and the
   ContextCRBench second pilot, not on a large dataset.
2. **In parallel, cheaply:** a small own-crawl pilot, so the dataset option is real by spring. The second round has
   done most of the groundwork (census, writer sample, hand audit, test build, terms):
   - about 50 review-heavy repositories, chosen from the census by review activity and not by stars, capped per
     repository and per language;
   - the updated AI-tool login list plus a text rule for pasted agent output (checked by hand: 30 of 30 tool accounts
     right; the 10 pasted outputs found all carried markers);
   - one Gerrit adapter tried on OpenStack.
3. **After March:** decide between the method paper and a dataset paper (NeurIPS E&D or MSR 2028) based on what the
   second pilot shows.
