# Extension: work after the course project

The CS536 final project is finished (report in `paper/final/`, talk in `presentations/`). Everything done after it
lives in this folder, so the course deliverables and the folders they were built from stay as they were handed in.

Rules for this folder:

- New code, notes and results go here. Existing folders (`data/`, `results/`, `docs/`, `scripts/`, `src/`,
  `research_notes/`, `paper/`, `presentations/`) are read, never written.
- Large derived data goes in `extension/data/`, which git ignores. Small results (JSON, CSV, figures) and the
  write-ups are tracked.
- Scripts may import the project's code from `src/` and `scripts/` but do not change it. A change that needs new
  behaviour gets a new module here.

| Folder | What it holds |
|---|---|
| `contextcrbench/` | Whether ContextCRBench is a better dataset than AACR-Bench for the context selector (started December 9, 2026) |
| `datasets/` | Larger sources, our own GitHub crawl, and the options side by side (December 9, 2026); start at `datasets/README.md` |
| `publication/` | Whether and where this can be published (December 9, 2026) |
| `data/` | Derived data, git-ignored |
