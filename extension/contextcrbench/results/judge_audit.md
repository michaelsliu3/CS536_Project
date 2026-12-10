# Hand audit of the judge: ContextCRBench pilot against AACR-Bench (December 9, 2026)

**Question.** The judge (Qwen3.8-27B, thinking off, AACR-Bench's own file-level prompt) decides whether a review
finding raises the same concern as a reference comment. On AACR-Bench the references are long and polished; on the
ContextCRBench pilot they are short, raw human comments, many of them questions. Does the judge make more mistakes on
the second kind, and could its mistakes explain the pilot's +5.6-point context gain or AACR's flat result?

**Answer in short.** The judge's error rates are about the same on both datasets: about 9 in 10 of its "covered"
calls are right, and it misses a reference that a read finding does raise in 1 to 3 of 100 "not covered" calls
(up to about 10 if every borderline case is counted as a miss). Correcting the pilot's coverage with the audit keeps
the context gain positive (+4.9 to +10.5 points, against +5.5 from the judge), so judge errors do not explain it
away; at 54 references it stays far from significant. On AACR the sampled errors are not tied to the level, so
they shift every level's recall down by about 5 points alike and leave the flat result flat.

## 1. What the judge does

For each finding of a review, the judge sees the finding and every reference comment on the same file (numbered,
with their line ranges) and is asked which references express "the same concern or suggestion", ignoring wording
and exact line numbers. A finding on a file with no reference is never judged. A reference is covered at a level
when any finding of that level's reviews (of any hunk in the reference's file) is matched to it.

## 2. What was audited

| | ContextCRBench pilot | AACR-Bench (run `qwen3.8-27b_aacr-hunk_kept4`, all 185 PRs) |
|---|---|---|
| Unit | one reference with one distinct set of judged findings; levels with identical reviews share a unit | same |
| Units judged covered | all 60 | 60, seeded sample (seed 536), 30 written by people and 30 by AI tools |
| Units judged not covered, with judged findings | all 145 | 145, seeded sample, 73 and 72 |
| Findings read per covered unit | every matched finding (72) | every matched finding (89) |
| Findings read per not-covered unit | the 2 closest to the reference (262) | the closest (145) |

"Closest" ranks findings by shared words and code names with the reference and by lines within 3 of it
(`scripts/judge_audit_atoms.py`). A miss whose closest findings were not read escapes the audit, so the miss rates
are lower bounds. For a like-for-like comparison the pilot is also scored with its single closest finding; that
gives the same 4 misses (and 11 instead of 15 borderline cases).

Each (reference, finding) pair was read and marked **c** (the judge's call is right), **w** (wrong) or **u**
(unclear: related concern, different fix or place, or a reference too terse to say). Texts were read cut to about
300 to 420 characters, with the full text for borderline cases. Verdicts and a reason for each unit are in
`judge_audit.jsonl`; the per-pair verdicts in `extension/data/contextcrbench/judge_verdicts_*.txt`.

A covered unit is right if at least one matched finding truly raises the reference's concern, wrong if every
matched finding was read as a different concern, unclear otherwise. A not-covered unit is a miss if a read finding
truly raises the concern, unclear if one is borderline, right otherwise.

## 3. Error rates

| | Pilot (54 human references) | AACR sample |
|---|---|---|
| Covered: right / unclear / wrong | 43 / 11 / 6 | 44 / 11 / 5 |
| Precision, unclear left out | **87.8%** [75.8, 94.3] | **89.8%** [78.2, 95.6] |
| Precision, unclear counted as wrong | 71.7% [59.2, 81.5] | 73.3% [61.0, 82.9] |
| Not covered: right / unclear / miss | 126 / 15 / 4 | 131 / 12 / 2 |
| Miss rate, unclear counted as right | **2.8%** [1.1, 6.9] | **1.4%** [0.4, 4.9] |
| Miss rate, unclear counted as miss | 13.1% [8.6, 19.6] | 9.7% [5.8, 15.6] |

95% Wilson intervals in brackets. The two datasets cannot be told apart on either rate.

On AACR, precision is higher for references written by people (22 right, 1 wrong: 95.7% [79.0, 99.2]) than for those
written by AI tools (22 right, 4 wrong: 84.6% [66.5, 93.9]); the misses are 1 and 1. The pilot's references are all
written by people.

## 4. Effect on recall and on the context gain

**Pilot, recounted.** Every pilot unit is in the audit, so recall can be recounted per level (54 references):

| Recall (%) | No context | Function | File | Callees | Wider minus no context |
|---|---|---|---|---|---|
| Judge | 24.1 | 25.9 | 31.5 | 31.5 | +5.5 |
| Audit, unclear counted in the judge's favour | 24.1 | 27.8 | 25.9 | 33.3 | +4.9 |
| Audit, unclear counted against the judge | 22.2 | 35.2 | 27.8 | 35.2 | +10.5 |
| Audit, unclear covered dropped, unclear misses not added | 14.8 | 25.9 | 22.2 | 27.8 | +10.5 |

The file level loses most: 5 of its 17 covered references were wrong calls, partly made up by 2 misses (the
jQuery references below), so it falls from 17 to 14. The function and callees levels each gain one reference, and
no context holds the most borderline calls (5 of its 13). In every version the gain stays positive; it does not
come from judge errors. (The judge's +5.5 here is the earlier +5.6 computed from rounded percentages.) With 54
references one reference moves recall by 1.9 points, so the earlier interval (−3.3 to +14.7) still applies.

**AACR, estimated.** Applying the sample's rates to every level alike lowers each level's recall by about 4.7 points
(52.3 / 53.1 / 52.3 / 53.2 become 47.6 / 48.3 / 47.6 / 48.4) and leaves the differences between levels as they were.
Split by level, the sample shows no level-dependent error that could hide a gain: precision 92.9% [68.5, 98.7] on
units that include no context and 89.2% [75.3, 95.7] on units at wider levels; misses 2 of 33 and 0 of 112. If
anything, the no-context level is slightly under-credited, which would push AACR's small gain towards zero, not hide a
larger one. These level splits rest on few units and are indicative only.

## 5. How the judge goes wrong

1. **Terse references match on topic.** "Ternary expression might be neater for these (?)" (dotnet/runtime 32150)
   was matched to a finding that the x86 logic is inverted. "As above." was matched to a finding that fits, which
   the judge could not know from the reference's text alone.
2. **Opposite conclusions match.** jQuery 3956: the reference says the change "is incorrect", the matched finding
   says it "is correct and necessary". Elasticsearch 127697 (AACR): the reference asks for a fast path for identical
   metadata, the matched finding says a fast path is redundant. Both pairs discuss the same lines.
3. **Same code, different concern.** Home Assistant 42264: "We can remove this method. It's already present in the
   parent" was matched to a finding that only says the method's docstring is misleading. systemd 22414: "add
   `assert(match >= 0);`" was matched to a finding about passing the whole query object. TypeScript-Go 1446 (AACR):
   "the directory is created but never used" was matched to "the directory is not cleaned up".
4. **Misses when the finding gives the reference's verdict in other words.** jQuery 3956: "This change is incorrect;
   a function that mimics another type must still be invoked" against "changing `assert.expect(1)` to `0` is
   suspicious … the expectation should remain 1": not matched, at three of four levels. Elasticsearch 126376 (AACR):
   "rename `ca-keyusage` to `keyusage`" against a finding that says the option should be `keyusage`: not matched,
   though another finding with the same point was matched to the same reference at other levels.
5. **A reference that accepts the issue.** Netty 9759: the reference says the cache-size check is not thread-safe
   "but it seems fine to me" and asks for a doc update. The judge matched findings that flag the race as a bug
   (counted unclear) and, at the file level, a finding about a memory leak (wrong).
6. **AACR only: the same advice at another line.** A parentheses-for-precedence reference at one line was matched to
   the same advice at other lines (counted unclear); the prompt tells the judge to ignore line numbers.

## 6. Limits of this audit

- One grader (a language model reading as a careful human would), no second rater, so no agreement figure.
- Leniency: "same concern, different fix" was usually counted right; "related but not the same" unclear. The
  unclear share (11 of 60 covered units on both datasets) is the main uncertainty, which is why both bounds are given.
- Misses are lower bounds: only the 1 or 2 closest findings of each not-covered unit were read.
- The AACR sample is 205 of 5,180 units; its per-level and per-author splits are small.
- Pilot references the reviewer could never cover (praise such as "Cool!", pointers such as "please see #1607",
  questions to a colleague) were correctly not matched; they lower recall on both levels alike and are a dataset
  matter, not a judge error.

Reproduce: `judge_audit_pairs.py`, `judge_audit_atoms.py --top 2` (AACR read with `judge_audit_print_top1.py`, its verdicts saved with `judge_audit_write_top1.py`), the verdict files, then `judge_audit_report.py`
(all in `extension/contextcrbench/scripts/`).
