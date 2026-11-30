# Presentations

| File | What it is |
|---|---|
| `Roadmap update since the midpoint.pptx` | The roadmap update of November 10, 2026 (12 slides): the plan after the midpoint check-in |
| `Results since the roadmap update.pptx` | What was measured between November 10 and November 29, 2026 (17 slides, with the training of the 7B selector and its results on slides 9 and 10 and the two selector designs on slides 13 and 14) |
| `Final presentation - Learning to select context for code review.pptx` | The final talk, organised to follow the course's final submission instructions (`docs/final_project_submission_instructions.md`) and written for people who have not seen the earlier decks. 12 slides for 10 minutes: motivation, one example replayed, the problem formulation with the three research questions, the method, the experimental setup, five results, and conclusions with future work and what each team member did. Then 4 appendix slides that are not presented: what the benchmark looks like (one pull request drawn, the languages, and the 1,419 reference comments split four ways), the context levels in full, all thirteen selectors scored on the 185 pull requests, and the priced second look (the report's Figure 3). Slide 3 shows two real reviews of a one-line fix in Requests (pull request 1276, from outside the benchmark), Codex CLI next to our pipeline (`scripts/demo/codex_review.py` and `scripts/demo/review_change.py`), from runs made on November 30, 2026; the Codex run is the median of five. It builds up on four clicks as a PowerPoint animation: Codex CLI's run, then our selector, the context it adds, and the reviewer's one request. Slide 6 is the experimental setup with the severity score written out. Slide 9 has three graphs of the 7B selector's fine-tuning. Every slide has speaker notes with a time estimate (about 9 and a half minutes in all). To meet the course's slide rules, no text is smaller than 26 px on the 1920 px slide (13 pt at PowerPoint's slide size; 28 px or more outside footers and chart ticks), every plot names its axes, and the symbols of the severity score are explained on slide 6. On November 30, 2026 it took in the research-questions, setup and second-look slides, the speaker notes and the report-matched numbers of Li-Hua's `presentation_v2.pptx`; that file and `presentation_v3.pptx` were then removed and remain in git history (commits `84b3c4d` and `4fa8447`) |

`Results since the roadmap update.pptx` and `Final presentation - Learning to select context for code review.pptx`
were made on claude.ai. The first was last converted on November 29, 2026 and the second on November 30. In these files each slide is one
full-slide picture, so they present as designed but their text cannot be edited in PowerPoint. The editable
originals are the two decks on claude.ai; a deck's own Share menu exports an editable PowerPoint or PDF.

A possible split of the final talk for three speakers, not agreed yet: slides 1 to 4, 5 to 8 and 9 to 12. The course asks that
every team member speaks and that all slides are pasted into the class's shared Google Slides deck before the talk.

The numbers on the slides come from the documents under `docs/` (`aacr_confirmation_run.md`,
`selector50_run.md`, `selector185_must_fix.md`, `selector_yesno_lora_run.md`, `selector_loop_185.md`, `codex_blocks_run.md`).
