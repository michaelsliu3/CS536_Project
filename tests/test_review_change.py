"""The demo command's selector step (scripts/demo/review_change.py): its budget rule must be the
selector runs' rule. Needs the saved scores and the outcome table, so it is skipped without them."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "demo"))

import review_change  # noqa: E402

HAVE_DATA = review_change.SCORES.is_file() and review_change.OUTCOMES.is_file()


@unittest.skipUnless(HAVE_DATA, "the saved selector scores or the outcome table are not on this machine")
class SelectorChoice(unittest.TestCase):
    def test_the_budget_rule_matches_the_selector_runs(self):
        # numpy's rule on the same files (stable argsort, cumulative extra tokens): the 30% budget
        # reaches the top 445 hunks of the fine-tuned selector and the 40% budget the top 587
        hunk = "comfyanonymous__ComfyUI__6033__h0001"
        at_30 = review_change.selector_choice(hunk, "fine-tuned", 0.3)
        at_40 = review_change.selector_choice(hunk, "fine-tuned", 0.4)
        self.assertEqual((at_30["rank"], at_30["hunks"], at_30["reached"], at_30["upgrade"]), (458, 1811, 445, False))
        self.assertEqual((at_40["rank"], at_40["reached"], at_40["upgrade"]), (458, 587, True))

    def test_a_top_ranked_hunk_is_upgraded_and_the_untrained_score_is_read(self):
        top = review_change.selector_choice("opencv__opencv__26815__h0001", "fine-tuned", 0.3)
        self.assertEqual((top["rank"], top["upgrade"]), (27, True))
        untrained = review_change.selector_choice("comfyanonymous__ComfyUI__6033__h0001", "untrained", 0.3)
        self.assertEqual((untrained["rank"], untrained["reached"], untrained["upgrade"]), (1230, 479, False))

    def test_an_unknown_hunk_is_refused(self):
        with self.assertRaises(SystemExit):
            review_change.selector_choice("no_such__hunk__1__h0001", "fine-tuned", 0.3)

    def test_a_given_score_places_a_hunk_from_outside_the_benchmark(self):
        # one more than the number of saved scores above it; the budget's reach is the benchmark's own
        outside = "psf__requests__1276__h0001"
        high = review_change.selector_choice(outside, "untrained", 0.3, score=1.3596)
        self.assertEqual((high["rank"], high["hunks"], high["reached"], high["upgrade"], high["outside"]), (376, 1811, 479, True, True))
        low = review_change.selector_choice(outside, "untrained", 0.3, score=-100.0)
        self.assertEqual((low["rank"], low["upgrade"]), (1812, False))
        top = review_change.selector_choice(outside, "untrained", 0.3, score=100.0)
        self.assertEqual((top["rank"], top["upgrade"]), (1, True))
        saved = review_change.selector_choice("comfyanonymous__ComfyUI__6033__h0001", "untrained", 0.3)
        self.assertFalse(saved["outside"])
        with self.assertRaises(SystemExit):  # a benchmark hunk keeps its saved score
            review_change.selector_choice("comfyanonymous__ComfyUI__6033__h0001", "untrained", 0.3, score=1.0)


class ReferencesFile(unittest.TestCase):
    def test_a_dataset_folder_of_its_own_is_judged_against_its_own_comments(self):
        config = {"dataset": "data/somewhere/positive_samples.json"}
        with tempfile.TemporaryDirectory() as folder:
            contexts = Path(folder) / "context_levels.jsonl"
            contexts.write_text("", encoding="utf-8")
            self.assertEqual(review_change.references_file(contexts, config), review_change.dataset_path(config))  # none next to it
            own = Path(folder) / "positive_samples.json"
            own.write_text("[]", encoding="utf-8")
            self.assertEqual(review_change.references_file(contexts, config), own.resolve())
        self.assertEqual(review_change.references_file(None, config), review_change.dataset_path(config))


if __name__ == "__main__":
    unittest.main()
