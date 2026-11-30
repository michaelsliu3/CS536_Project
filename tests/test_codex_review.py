"""scripts/demo/codex_review.py: the commands it builds must be the comparison's command for a hunk
(scripts/harness/record_codex.py run_codex), apart from what its description says differs. Nothing
here starts Codex or needs the model server."""
import argparse
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "demo"))

import codex_review  # noqa: E402
from codex_review import rc  # noqa: E402


def setup_in(folder: str, thinking: str = "off", base_url: str | None = None) -> rc.Setup:
    return rc.Setup(argparse.Namespace(profile="cloud-hunk-kept", harness_dir=folder, thinking=thinking, codex=rc.CODEX,
                                       base_url=base_url, first=None, entries=None, hunks=None, limit=None))


class Commands(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.setup = setup_in(self.folder.name)
        self.repo = Path(self.folder.name) / "checkout"
        self.repo.mkdir()

    def test_exec_is_the_comparisons_command_without_the_event_stream(self):
        last = Path(self.folder.name) / "last_message.txt"
        command = codex_review.exec_command(self.setup, self.repo, last, "always")
        # run_codex: [binary, exec, --json, --color, never, --skip-git-repo-check, --cd, repo,
        #             --output-last-message, file, *overrides, *read_block, -]
        expected = [str(self.setup.binary), "exec", "--color", "always", "--skip-git-repo-check", "--cd", str(self.repo),
                    "--output-last-message", str(last), *self.setup.overrides, *rc.read_block(self.setup, self.repo), "-"]
        self.assertEqual(command, expected)
        self.assertNotIn("--json", command)
        self.assertIn('model_reasoning_effort="none"', command)  # thinking off, as in the 1,000-hunk run

    def test_interactive_keeps_the_settings_and_takes_the_prompt_as_its_argument(self):
        command = codex_review.interactive_command(self.setup, self.repo, "the prompt")
        self.assertEqual(command[0], str(self.setup.binary))
        self.assertNotIn("exec", command)
        self.assertEqual(command[-1], "the prompt")
        for setting in (*self.setup.overrides, *rc.read_block(self.setup, self.repo)):
            self.assertIn(setting, command)

    def test_interactive_environment_keeps_the_homes_and_gets_a_real_terminal(self):
        env = self.setup.env()
        shown = codex_review.interactive_env(env)
        self.assertEqual((shown["HOME"], shown["CODEX_HOME"]), (env["HOME"], env["CODEX_HOME"]))
        self.assertNotEqual(shown["HOME"], str(Path.home()))  # never the user's own home, so never ~/.codex
        self.assertNotIn("NO_COLOR", shown)
        self.assertNotEqual(shown["TERM"], "dumb")

    def test_trusting_the_checkout_only_adds_its_table_to_the_copied_settings(self):
        self.setup.prepare_home()
        codex_review.trust_checkout(self.setup, self.repo)
        text = (self.setup.home / "config.toml").read_text(encoding="utf-8")
        settings = rc.SETTINGS.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(settings.rstrip("\n")))
        parsed = tomllib.loads(text)
        self.assertEqual(parsed["projects"], {str(self.repo): {"trust_level": "trusted"}})
        self.assertEqual({k: v for k, v in parsed.items() if k != "projects"}, tomllib.loads(settings))

    def test_another_dataset_folder_replaces_the_profiles_files_and_reviews_every_hunk(self):
        folder = Path(self.folder.name) / "demo_change"
        folder.mkdir()
        codex_review.use_dataset_folder(self.setup, folder / "context_levels.jsonl")
        root = folder.resolve()
        self.assertEqual(self.setup.contexts, root / "context_levels.jsonl")
        self.assertEqual((self.setup.root, self.setup.dataset), (root, root / "positive_samples.json"))
        self.assertEqual(self.setup.repos, root / ".work" / "harness_repos")
        self.assertFalse(self.setup.config["only_reference_files"])  # a change from outside the benchmark has no comments

    def test_the_shell_line_carries_the_whole_environment(self):
        line = codex_review.shell_line(["codex", "exec", "-"], {"HOME": "/x y", "CODEX_HOME": "/h"}, "< prompt.txt")
        self.assertEqual(line, "env -i CODEX_HOME=/h 'HOME=/x y' codex exec - < prompt.txt")


if __name__ == "__main__":
    unittest.main()
