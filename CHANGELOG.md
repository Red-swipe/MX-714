# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Nine agent skills under `.agents/skills/`: ponytail, python-project, systematic-debugging,
  test-driven-development, code-review, security-audit, performance-profiler,
  git-workflow-and-versioning, package-python-exe (see D-005).
- `docs/SCOPE.md` filled in: version 1 delivers twelve modes in a fixed build order,
  each done only when it matches the physical calculator, under the product's own
  skin; Cerberus and the installer come later (see D-008).
- `swarm` agent skill under `.agents/skills/swarm/SKILL.md`, for parallel subagent
  exploration and audits (see D-009).
- `claude_webview/` pywebview prototype committed for reference; `reference_salvage.zip`
  added to `.gitignore` and kept out of version control (see D-010).
- `engine/` calculator engine package and `mvp_server.py` imported from `E:\FORGE\casio_mvp`
  (see D-011).
- Root `app.py` (`Api` pywebview bridge), root `ui/` (`index.html`, `app.js`, `style.css`,
  `ClassWizFontSet/`), and root `requirements.txt` wiring the Mentis UI to
  `CalculatorController` (see D-012).
- Integration test suite under `tests/` (`test_controller_backend.py`, `test_bridge.py`,
  `test_ui_js.py`, `test_gui_smoke.py`) covering backend contract, bridge locking/reset/errors,
  mocked JS rendering, and real pywebview GUI execution.

### Changed

- AGENTS.md rule 6 now also requires a CHANGELOG.md entry and updates to any other
  project Markdown file a task made outdated (see D-006).
- `docs/RESEARCH.md` replaced with a full licence and feasibility analysis of the
  `casio-fx-991es-emulator-main` upload: proprietary Casio emulator, no source,
  nothing reusable (see D-007).

### Removed

- The `using-superpowers` skill, installed then withdrawn the same day.
