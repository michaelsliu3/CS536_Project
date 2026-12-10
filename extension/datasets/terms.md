# May we crawl GitHub review comments and release a dataset? (December 10, 2026)

**Status: a reading of the published terms, not legal advice.** Sources were read on December 10, 2026; quotes are
short and linked. Anything not read from a primary source is marked **(not verified)**. Before a public release, the
university's research-compliance or IRB office should confirm the parts marked below.

## Bottom line

- **The crawl is allowed** under GitHub's terms, for research, through the API, within the rate limits, with one token,
  as long as any resulting paper is open access and personal information is handled with care.
- **A release is allowed with conditions.** The safe design: our own labels plus identifiers (repository, PR, comment and
  commit ids) and a script that rebuilds the rest from GitHub, with reviewers pseudonymised and code redistributed only
  from permissively licensed repositories. Comment text can probably be included, as CodeReviewer and SWE-PRBench did
  under CC BY 4.0, but it is the weakest legal point; a takedown process covers it.
- **Avoid:** publishing usernames or emails, several tokens to get around rate limits, redistributing code from
  repositories without a licence, and a paywalled paper.

## 1. GitHub's terms

**Acceptable Use Policies, Section 7 "Information Usage Restrictions"**
([link](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies), read Dec 10, 2026):

- It applies "regardless of whether the information was scraped, collected through our API, or obtained otherwise".
- The research clause: "Researchers may use public, non-personal information from the Service for research purposes,
  only if any publications resulting from that research are open access."
- No spam uses, including "selling personal information, such as to recruiters".
- "Your use of information from the Service must comply with the GitHub Privacy Statement."

**Section 8 "Privacy":** "Misuse of personal information is prohibited." Anyone collecting data must use personal
information "only ... for the purpose for which that User has authorized it", "reasonably secure" it, and "respond
promptly to complaints, removal requests, and 'do not contact' requests".

**Section 9 "Excessive Service Use":** GitHub may suspend or throttle usage that is "significantly excessive in relation to
other users".

**Terms of Service, Section H "API Terms"**
([link](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service), effective April 27, 2026):

- "Abuse or excessively frequent requests ... may result in the temporary or permanent suspension" of API access.
- "You may not share API tokens to exceed GitHub's rate limitations."
- No downloading data "for spamming purposes", including "selling GitHub users' personal information".

**Terms of Service, Sections D.5 and D.6 (rights in content):**

- Public content, "including issues, comments", "may be viewed by others". The licence to other users is "to use,
  display, perform and reproduce (by forking) Your Content through the Service". That is a licence inside GitHub, not a
  licence to redistribute.
- "Whenever you add Content to a repository containing notice of a license, you license that Content under the same
  terms" ("inbound=outbound"). This covers code added to a licensed repository. Whether it also covers review comments,
  which are not repository files, is **not stated**.

**Privacy Statement** ([link](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement),
effective April 27, 2026):

- The current text no longer has the older paragraph about researchers compiling public information; that paragraph
  is in older versions only (seen in search snippets, **not verified** in full).
- It keeps removal rights: users may request removal of "content or information they have publicly posted".

**What this means for us:**

- Collecting PR review comments, commit ids and code through the API for research is covered by the research clause.
- The clause names "non-personal information". Usernames, and comment text tied to a username, are personal
  information. We may still need them in the crawl (to drop the PR author's own notes and bot or AI-tool accounts), but:
  - only for that purpose;
  - stored securely;
  - not published;
  - deleted on request.
- One token, within GitHub's limits: the census runs this way, about 5,000 GraphQL points an hour, serially.
- "Open access" means the paper must be freely readable. An arXiv version plus the conference version should satisfy
  this. Whether ACM's own digital library is fully open access from 2026 on is **not verified** here.

## 2. Releasing a dataset

### What we may redistribute

| Item | Who holds the rights | Safe to release? |
|---|---|---|
| Repository, PR number, comment id, commit SHA, file path, line numbers | facts, not creative works | **Yes** |
| Our labels (finding or not, context needed, severity), our reviews and judgments | us | **Yes**, under a licence we choose (CC BY 4.0 is the norm) |
| Code from permissively licensed repositories (MIT, Apache-2.0, BSD: 62% of the top repositories) | the repository's authors | **Yes**, keeping the licence and notices |
| Code from GPL or AGPL repositories (14%) | the authors, copyleft | **Only** under the same licence with notices; simpler to release ids only |
| Code from repositories with no licence GitHub recognises (20%) | all rights reserved | **No**: ids only, rebuilt by the user's own script |
| Review comment text | the commenters (copyright), personal data | **Probably**, as precedent shows (below); the weakest point; release with a takedown process, or ids only |
| Usernames, emails, avatars | personal data | **No**: pseudonymise (a salted hash per dataset) and keep only roles (PR author, other person, bot, AI tool) |

### What similar datasets did

| Dataset | Licence | Comment text | Code | Usernames | Opt-out or takedown |
|---|---|---|---|---|---|
| CodeReviewer (Zenodo 6900648) | CC BY 4.0 ([record](https://zenodo.org/records/6900648)) | yes (comment generation task) | diff hunks and old files | **not verified** | none stated |
| SWE-PRBench | CC BY 4.0 ([card](https://huggingface.co/datasets/foundry-ai/swe-prbench/raw/main/README.md)); comments kept verbatim: "No comments are generated, synthesised, or modified" | yes | base and head commits | **not verified** | none stated |
| SWE-bench | no licence field on the dataset card ([card](https://huggingface.co/datasets/princeton-nlp/SWE-bench/raw/main/README.md)); the code repository's licence is **not verified** here | issue text | patches and base commits | not a field | none stated |
| The Stack (BigCode) | permissively licensed code only; terms of use | n/a | yes | PII redaction (a work in progress in early versions) | **"Am I in The Stack"** and an opt-out repository; opted-out repositories are dropped from later versions ([BigCode](https://www.bigcode-project.org/docs/about/the-stack/), [paper](https://arxiv.org/abs/2211.15533)) |
| GHTorrent | stopped offering database access in July 2019; no dated shutdown notice found | yes | metadata | In 2016, after complaints, it dropped names and emails from public dumps, offered personal data only by signed request, and added an opt-out ([slides](https://speakerdeck.com/gousiosg/the-number-issue32-incident)) | yes, after 2016 |
| AACR-Bench | Apache-2.0 (its GitHub repository, per search) | yes (mostly AI-written) | repository context | **not verified** | none found |
| ContextCRBench | **none stated** (no LICENSE file) | yes | full files | no reviewer field | none |
| FineCR | **not verified** | yes | yes | **not verified** | **not verified** |

So the field usually releases comment text and code under CC BY 4.0 or the code's own licence, rarely says how it
handles usernames, and only the large crawls (The Stack, GHTorrent) built an opt-out, GHTorrent after complaints.

### The legal basis for comment text (my reading, not verified with counsel)

- Comments are short, functional, and posted publicly on a platform whose terms allow research use.
- US fair use and the EU's text-and-data-mining exception for research organisations cover *mining*. They do not clearly
  cover *redistributing* the text in a public corpus.
- So releasing only ids, plus a hydration script that fetches the text from GitHub, is the most cautious option.
  Releasing the text under CC BY with a takedown process is what peers do.

## 3. Personal data, GDPR and ethics

- **Usernames and the comments tied to them are personal data** in the GDPR sense: they relate to identifiable people. The
  GDPR also covers data that is only pseudonymised; it eases research under Article 89 with safeguards such as
  pseudonymisation (summary at [CASRAI](https://casrai.org/wp/tag/pseudonymisation/), **not verified** against the
  regulation's text). Whether the GDPR applies to a US university crawling public data about EU users is a question for
  the university **(not verified)**.
- **Precedent for pseudonymising:** a Rust ecosystem dataset discarded names and released salted hashes of emails and
  GitHub logins ([arXiv 2205.03597](https://arxiv.org/pdf/2205.03597)).
- **MSR ethics literature:** Gold and Krinke argue that mining repositories is "research involving human subjects",
  because repositories hold data about developers' interactions, and that repository data "is not typically licensed like
  code" ([EMSE 2022](https://link.springer.com/10.1007/s10664-021-10057-7)). They recommend an ethics review and
  minimising personal data.
- **IRB:** reading public data with no interaction is often judged "not human-subjects research" or exempt. A written
  determination from the IRB is cheap and is what reviewers increasingly expect **(not verified for Rutgers)**.
- **Conference requirements:**
  - **NeurIPS paper checklist** ([link](https://neurips.cc/public/guides/PaperChecklist)):
    - item 12 on licences: cite creators, "respect the license and terms of use";
    - the item on new assets: document them, including licence and limitations;
    - an IRB item: describe participant risks and IRB approval "if applicable".
  - **NeurIPS 2026 Evaluations and Datasets track**
    ([call](https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets)): data available to reviewers at submission
    "without a personal request"; Croissant metadata with the Responsible AI fields is mandatory. The 2027 call is not
    out yet.
  - **MSR 2027 data and tool showcase** ([track](https://2027.msrconf.org/track/msr-2027-data-and-tool-showcase-track)):
    judged on value, usefulness and reusability, under the SIGSOFT open-science policy; if data cannot be shared, a
    "Data Availability" section must say why (seen for FSE 2026's version of the policy; MSR's own text **not
    verified**).

## 4. Gerrit hosts, briefly

- **Chromium Gerrit** (chromium-review.googlesource.com) is served by Google under Google's Terms of Service. Heavy
  traffic gets HTTP 429 and a reCAPTCHA page that cites the Terms of Service
  ([v8-dev thread](https://groups.google.com/g/v8-dev/c/-8z7E29TFRQ)). Chromium's code is BSD-licensed. No published
  crawling allowance or licence for review comments was found **(not verified)**. A slow, polite crawl, or asking
  the Chromium infrastructure team, is the safe route.
- **OpenStack** (review.opendev.org): code under Apache-2.0 through the OpenStack contributor agreement. No terms of use
  or licence for review comments were found **(not verified)**. The earlier probe saw normal answers from its REST API.
- The earlier survey also found Qt's Gerrit refusing anonymous REST calls and Wikimedia's enforcing a robot policy.
  Both would need permission.

## 5. Recommendation

**Safe to do now:**

1. Crawl through the API with one token, within the limits, as the census does.
2. Store usernames only to classify writers (PR author, other person, bot, AI tool). Keep raw data in git-ignored
   `extension/data/`, as now.
3. Keep every paper open access: arXiv plus the venue.

**For a release:**

1. **Two layers.**
   - Always: ids (repository, PR, comment id, commit SHA, path, lines) plus our labels, reviews and judgments, under
     CC BY 4.0, with a rebuild script that fetches comments and code from GitHub with the user's own token.
   - Optionally: comment text and code, only for MIT, Apache-2.0 and BSD repositories, each file with its licence notice.
2. **Pseudonymise people:** a salted per-release hash for each account, roles kept, no names, emails or avatars; scrub
   @-mentions inside comment text.
3. **Leave out repositories with no licence, or keep them ids only;** ids only for GPL and AGPL as well.
4. **A takedown and opt-out process:** a contact address, plus removal in the next version, as The Stack does.
5. **Documentation:** a datasheet, Croissant metadata with the Responsible AI fields (needed for NeurIPS E&D), and a
   "Data Availability" section (SIGSOFT venues).
6. **Ask the university** for an IRB determination and a short compliance check on GDPR before release.

**Avoid:**

- several tokens or accounts to go faster;
- publishing usernames or contact data, or contacting developers from the crawl;
- redistributing unlicensed code;
- a paper behind a paywall;
- crawling Gerrit hosts that refuse anonymous access without asking first.

**ContextCRBench:** it has no licence, so a cleaned copy of it should not be redistributed. Our own crawl, released as
above, avoids that.
