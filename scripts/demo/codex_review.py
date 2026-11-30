#!/usr/bin/env python3
"""Run Codex CLI yourself on one benchmark hunk, set up as in the Codex comparison.

    .venv/bin/python scripts/demo/codex_review.py <hunk id>                 # the comparison's command, readable output
    .venv/bin/python scripts/demo/codex_review.py <hunk id> --interactive   # Codex's interactive screen
    .venv/bin/python scripts/demo/codex_review.py <hunk id> --print         # show the command and stop

The comparison (scripts/harness/record_codex.py `hunks`, docs/codex_blocks_run.md) ran one
`codex exec` per hunk. This script prepares the same things with the harness's own code, so they
cannot drift apart: the Codex version in data/tools, the settings file configs/codex_harness/config.toml
copied into a Codex home of its own, an empty HOME (your own ~/.codex is never read or written), the
read-only sandbox that blocks every folder of yours except the checkout, the repository checked out
at the pull request's commit, and the reviewer's own request for the hunk as the prompt. Thinking is
off, as in the 1,000-hunk run. It then runs Codex in your terminal and, when Codex ends, prints the
session's totals (model requests, commands, tokens).

Default: `codex exec`, the comparison's command. Two options differ, and neither reaches the model:
Codex prints its readable output where the comparison saved its JSON event stream (--json), and
colours are on.

--interactive: plain `codex` with the same settings and the same prompt as its first message. This
is the screen a person using Codex sees, and it is close to the comparison's session but not the
same. Checked against the stand-in server (scripts/harness/fake_model_server.py, which saves every
request): the interactive program sends the same base instructions, environment note and prompt as
`codex exec`, and on top of them a note about its collaboration mode and four more tools (three
that read MCP resources, one that starts another Codex task), and it makes one more small request
that asks the model for a title of the session. The terminal type is also your terminal's (the
comparison's was "dumb"), and the checkout is marked as trusted in this Codex home, which is what
Codex writes there itself when you answer its "Trust this folder?" question. Quit with Ctrl-C or
/quit when the review is on screen; the totals are printed then.

Sessions are kept under ROOT/harness_demo (ROOT is the folder of the profile's context file), apart
from the comparison's saved sessions under ROOT/harness. Needs the model server: by default at the
address in the settings file (http://localhost:8000/v1, the SSH tunnel), or --base-url.

A change that is not in the benchmark: put its pull request in a dataset folder of its own (a
positive_samples.json with one record, built with `scripts/dataset/build_dataset.py FOLDER --unit hunk`)
and pass that folder's context file with --contexts. The checkout, the prompt and the sessions then
come from that folder; everything else is as above.

    .venv/bin/python scripts/demo/codex_review.py psf__requests__1276__h0001 \\
        --contexts data/demo_requests_1276/context_levels.jsonl
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "harness"))
sys.path.insert(0, str(ROOT / "scripts" / "outcome"))

import record_codex as rc  # noqa: E402 - the comparison's own harness
from src.harness_context import codex as harness  # noqa: E402
from src.review_outcomes.prompts import load_review_prompt  # noqa: E402


def exec_command(setup: rc.Setup, repo: Path, last_message: Path, color: str) -> list[str]:
    """rc.run_codex's command for one hunk, without --json and with the chosen colour setting."""
    return [str(setup.binary), "exec", "--color", color, "--skip-git-repo-check", "--cd", str(repo),
            "--output-last-message", str(last_message), *setup.overrides, *rc.read_block(setup, repo), "-"]


def interactive_command(setup: rc.Setup, repo: Path, prompt: str) -> list[str]:
    """Plain `codex` with the same settings, sandbox and prompt."""
    return [str(setup.binary), "--cd", str(repo), *setup.overrides, *rc.read_block(setup, repo), prompt]


def trust_checkout(setup: rc.Setup, repo: Path) -> None:
    """Mark the checkout as trusted in this Codex home, so the interactive program starts the
    session without first asking "Trust this folder?". These are the lines Codex adds to its
    config.toml when that question is answered with "Trust and continue"; a `-c` setting on the
    command line does not have the same effect."""
    config = setup.home / "config.toml"
    config.write_text(config.read_text(encoding="utf-8").rstrip("\n")
                      + f'\n\n[projects.{json.dumps(str(repo))}]\ntrust_level = "trusted"\n', encoding="utf-8")


def interactive_env(env: dict) -> dict:
    """The harness's environment with a real terminal type: the interactive screen cannot draw on
    the comparison's TERM=dumb, and NO_COLOR would turn its colours off."""
    out = {k: v for k, v in env.items() if k != "NO_COLOR"}
    out["TERM"] = os.environ.get("TERM") or "xterm-256color"
    if os.environ.get("COLORTERM"):
        out["COLORTERM"] = os.environ["COLORTERM"]
    return out


def shell_line(command: list[str], env: dict, tail: str) -> str:
    """The command as one shell line with its whole environment (env -i); `tail` is added as written."""
    parts = ["env", "-i", *[f"{k}={v}" for k, v in sorted(env.items())], *command]
    return " ".join(shlex.quote(p) for p in parts) + " " + tail


def use_dataset_folder(setup: rc.Setup, contexts: Path) -> None:
    """Point the harness at another dataset folder: its context levels, its positive_samples.json and
    clones of its own. The profile reviews only files that have a reference comment; here every hunk
    of the folder can be reviewed, since a change from outside the benchmark has none."""
    setup.contexts = Path(contexts).resolve()
    setup.root = setup.contexts.parent
    setup.dataset = setup.root / "positive_samples.json"
    setup.repos = setup.root / ".work" / "harness_repos"
    setup.config = {**setup.config, "only_reference_files": False}


def newest_thread(home: Path, since: float) -> str | None:
    """The conversation Codex started since `since`: the id in its newest top-level session file."""
    thread = None
    for path in sorted((home / "sessions").rglob("rollout-*.jsonl"), key=lambda p: p.stat().st_mtime):
        if path.stat().st_mtime >= since - 5:
            with path.open(encoding="utf-8") as handle:
                meta = json.loads(handle.readline()).get("payload") or {}
            if not meta.get("parent_thread_id"):
                thread = meta.get("id") or meta.get("session_id")
    return thread


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("hunk", help="a hunk id of the profile, for example comfyanonymous__ComfyUI__6033__h0001")
    parser.add_argument("--interactive", action="store_true", help="Codex's interactive screen, not `codex exec`")
    parser.add_argument("--print", dest="show", action="store_true", help="print the command, its environment and the prompt file; run nothing")
    parser.add_argument("--profile", default="cloud-hunk-kept", help="the comparison's profile (default cloud-hunk-kept)")
    parser.add_argument("--thinking", choices=("on", "off"), default="off", help="the model's thinking (default off, as in the 1,000-hunk run)")
    parser.add_argument("--base-url", metavar="URL", help="the model server, when it is not at the address in the settings file")
    parser.add_argument("--harness-dir", metavar="DIR", help="where the Codex home and these sessions are kept (default ROOT/harness_demo)")
    parser.add_argument("--contexts", metavar="FILE", type=Path,
                        help="the context-levels file of another dataset folder, for a change that is not in the profile's benchmark")
    parser.add_argument("--color", choices=("always", "never", "auto"), default="always", help="colours of `codex exec` (default always)")
    cli = parser.parse_args(argv)

    args = argparse.Namespace(profile=cli.profile, harness_dir=cli.harness_dir, thinking=cli.thinking, codex=rc.CODEX,
                              base_url=cli.base_url, first=None, entries=None, hunks=[cli.hunk], limit=None)
    setup = rc.Setup(args)
    if not cli.harness_dir:  # keep these sessions and their Codex home apart from the comparison's
        root = cli.contexts.resolve().parent if cli.contexts else setup.root
        args.harness_dir = str(root / "harness_demo")
        setup = rc.Setup(args)
    if cli.contexts:
        use_dataset_folder(setup, cli.contexts)
    setup.config = {**setup.config, "entries": [cli.hunk]}
    settings_sha = setup.prepare_home()
    cells = [c for c in rc.request_cells(setup) if c.entry == cli.hunk]
    if len(cells) != 1:
        raise SystemExit(f"{cli.hunk} is not one of the hunks of " + (str(cli.contexts) if cli.contexts else f"the profile {cli.profile}"))
    cell = cells[0]

    from src.tracer_context.aacr import BASE_BRANCH, load_entries, prepare_checkout
    from src.tracer_context.dataset import load_records
    record = load_records(setup.contexts)[cell.pr]
    entry = {e["id"]: e["record"] for e in load_entries(setup.dataset)}[cell.pr]
    repo = Path(prepare_checkout(setup.repos, entry, record["merge_base"])["repo"])
    prompt = load_review_prompt(setup.config.get("prompt", "codex"))
    text = harness.agent_prompt("\n\n".join(m["content"] for m in prompt.messages(cell.text, cell.parts)), BASE_BRANCH)

    out = Path(args.harness_dir).resolve() / "runs" / cli.hunk / datetime.now().strftime("%Y%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    (out / "prompt.txt").write_text(text, encoding="utf-8")
    prompt_file = shlex.quote(str(out / "prompt.txt"))
    if cli.interactive:  # the prompt is Codex's last argument
        trust_checkout(setup, repo)
        command, env, stdin = interactive_command(setup, repo, text), interactive_env(setup.env()), None
        shown = shell_line(command[:-1], env, f'"$(cat {prompt_file})"')
    else:                # the prompt is read from standard input
        command, env, stdin = exec_command(setup, repo, out / "last_message.txt", cli.color), setup.env(), out / "prompt.txt"
        shown = shell_line(command, env, f"< {prompt_file}")

    version = setup.version()
    print(f"{version}, model {setup.settings['model']} at {setup.base_url()}, thinking {setup.thinking}", flush=True)
    print(f"checkout {repo} at {entry['target_commit'][:10]}; prompt {out / 'prompt.txt'} ({len(text):,} characters)", flush=True)
    print(f"\n{shown}\n", flush=True)
    if cli.show:
        return 0

    started_at, since, clock = datetime.now(timezone.utc).isoformat(timespec="seconds"), time.time(), time.monotonic()
    if stdin:
        with stdin.open("rb") as handle:
            code = subprocess.run(command, stdin=handle, env=env).returncode
    else:
        code = subprocess.run(command, env=env).returncode
    seconds = round(time.monotonic() - clock, 1)

    sessions = rc.collect_sessions(setup.home, newest_thread(setup.home, since), out, since)
    totals = harness.session_totals(sessions)
    run = {"id": cell.entry, "pr": cell.pr, "mode": "interactive" if cli.interactive else "exec", "thinking": setup.thinking,
           "read_block": rc.blocked_roots(), "exit_code": code, "seconds": seconds, "started_at": started_at, "codex": version,
           "model": setup.settings["model"], "settings_sha256": settings_sha, "repo": str(repo), "commit": entry["target_commit"],
           "merge_base": record["merge_base"], "requests": totals["requests"], "commands": len(totals["commands"]),
           "commands_outside": sum(harness.leaves_repository(c["command"], str(repo)) for c in totals["commands"]),
           "usage": totals["usage"], "session_files": len(sessions)}
    (out / "run.json").write_text(json.dumps(run, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n== {seconds} s, {run['requests']} model requests, {run['commands']} commands, "
          f"{run['usage'].get('input_tokens', 0):,} input tokens -> {out}", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
