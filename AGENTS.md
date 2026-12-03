# Powerlog development

This standalone repository owns the Windows AIDA64 power diary. Read [README](README.md), pyproject.toml and .github/workflows/ci.yml. No Workspace or sibling repository is required.

src/powerlog separates AIDA64 acquisition, sampling/controller logic, SQLite storage and Qt UI. Preserve selected-sensor accounting, trapezoidal integration, gap handling, clock rollback, midnight/DST boundaries and suspend/resume semantics. Keep SQLite connection ownership on its owning thread. Export must not interrupt sampling; preserve unsaved settings and hidden-window/tray behavior.

Real AIDA64 shared-memory acquisition is Windows-only. Linux offscreen tests/demo rendering do not establish Windows acquisition, suspend/resume or packaged application acceptance. Never read or modify real user databases for tests; use synthetic temporary data. Back up a real database only after recording has stopped.

Use Python 3.12+ through uv with the committed lockfile:

```sh
uv sync --locked --all-groups
uv run --locked ruff check src tests scripts
uv run --locked ruff format --check src tests scripts
uv run --locked pytest -q
QT_QPA_PLATFORM=offscreen uv run --locked python scripts/benchmark_refresh.py --days 365
```

On Windows, use build-windows.ps1 and the CI bundle smoke procedure to verify version metadata, startup and demo rendering. The executable requires its adjacent _internal directory. Measure repeated query/render workloads before adding indexes or caches; inspect actual SQL plans and preserve energy semantics.

Write maintained documentation in English, retaining Chinese product/control labels, source quotations and explicitly Chinese deliverables. Preserve historical ledgers. User-requested output language takes precedence. Stage named paths, review diffs and use single-line commit subjects without trailers. Push only with user authorization; report unperformed platform acceptance separately.
