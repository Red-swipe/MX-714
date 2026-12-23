# Decisions

## D-001 — Fresh repository

- **Date:** 2026-12-10
- **Decision:** Start MX-714 as a fresh repository with no prior history.
- **Status:** Accepted

## D-002 — Python + pywebview

- **Date:** 2026-12-10
- **Decision:** Build MX-714 with Python and pywebview.
- **Status:** Accepted

## D-003 — Engine comes from casio_mvp

- **Date:** 2026-12-10
- **Decision:** The calculator engine comes from `E:\FORGE\casio_mvp`.
- **Status:** Accepted

## D-004 — Build order

- **Date:** 2026-12-10
- **Decision:** Build in this order: calculator, testing, Cerberus, testing, installer, testing.
- **Status:** Accepted

## D-005 — Agent skills installed into `.agents/skills/`

- **Date:** 2026-12-11
- **Decision:** Install nine skills, one folder each, copied unmodified from these exact commits:

| Skill folder | Source | Commit |
|---|---|---|
| `ponytail` | https://github.com/DietrichGebert/ponytail | `2f9ecb8af28c4a9382bf2004710a1b1078dc1ffb` |
| `python-project` | https://github.com/hugobatista/agent-skills | `a8bfb37b3984a328944a77ce20d7e1c54c578d89` |
| `systematic-debugging` | https://github.com/obra/superpowers/tree/main/skills/systematic-debugging | `22f0b463e7a5e579904dd6211a520321035526f7` |
| `test-driven-development` | https://github.com/obra/superpowers/tree/main/skills/test-driven-development | `22f0b463e7a5e579904dd6211a520321035526f7` |
| `code-review` | https://github.com/JPeetz/agent-skills | `415711e29094de9d413bf49090f903dd5d3dbef9` |
| `security-audit` | https://github.com/cloudflare/security-audit-skill | `b76cf16b6b6b9d386f37ca15dbc8b4d292c9a7f6` |
| `performance-profiler` | https://github.com/JayRHa/agent-skills | `f9a456bf34c297bd23fb234f410ec9b239ebed14` |
| `git-workflow-and-versioning` | https://github.com/addyosmani/agent-skills | `57d90c8b288b6d87787e6451f24af6e095ef4488` |
| `package-python-exe` | https://github.com/AhmedMedani01/package-python-exe | `392e1a43e6b6e2d8cdd264012b946eeea8d46e20` |

- **Notes:**
  - Only skill folders were copied. Upstream hooks, plugins, installers and npm packages were not installed or run.
  - `package-python-exe` has no `LICENSE` file upstream; its MIT text was copied verbatim from the repo README.
  - `using-superpowers` was installed, then removed on 2026-12-11. The multi-skill Superpowers repo is therefore represented only by `systematic-debugging` and `test-driven-development`.
  - `python-project` (Python Engineering) references two skills that are **not installed**: `python-ci` and `python-devcontainer`. Its CI and devcontainer guidance is therefore unavailable.
  - Other skill files reference skills that are not installed (report only, files left unedited): `systematic-debugging` → `superpowers:verification-before-completion`; `git-workflow-and-versioning` → `code-review-and-quality`, `api-and-interface-design`, `deprecation-and-migration`, `shipping-and-launch`; `test-driven-development/writing-good-tests.md` → `superpowers:writing-skills`; `code-review` → an optional GitHub skill.
  - Concerns: `security-audit` ships Node scripts that fetch advisory data from `api.osv.dev`; `systematic-debugging` and `performance-profiler` ship scripts that execute commands; `ponytail` and test-driven development disagree on whether trivial changes need tests.
- **Status:** Accepted

## D-006 — Task close-out also updates CHANGELOG.md and stale docs

- **Date:** 2026-12-11
- **Decision:** Replace AGENTS.md rule 6. After each task the agent updates `docs/MEMORY.md`, records any decision in `docs/DECISIONS.md`, adds notable changes to `CHANGELOG.md`, and updates any other existing Markdown file the task made outdated. The agent lists the files it updated, then commits and pushes.
- **Rationale:** D-005 was committed without a CHANGELOG entry, and nothing forced a check for other Markdown left stale by a change. The rule now covers both.
- **Status:** Accepted

## D-007 — Nothing is reused from the casio emulator upload

- **Date:** 2026-12-11
- **Decision:** Adopt the finding recorded in `docs/RESEARCH.md`. The `casio-fx-991es-emulator-main` upload is a Casio commercial emulator, not open source, so MX 714 reuses nothing from it: no code, no fonts (`es03.ttf`, `es04.ttf`, `CASIOClassWizCW01.ttf`), no images, no ROM data, no faceplate artwork. The zip and extracted folder stay out of this repo and away from the coding agents.
- **Still open:** whether `Wenti-D/ClasswizDisplayFont` (OFL 1.1) can ship. The replica-versus-own-skin question is settled by D-008 (own skin).
- **Status:** Accepted

## D-008 — Version 1 scope

- **Date:** 2026-12-11
- **Decision:** Version 1 of MX 714 is a Python and pywebview scientific calculator that behaves like the fx 991EX, for me and a few testers, private testing only and not for sale. Twelve modes are required and built in this order: Calculate, Complex, Base N, Matrix, Vector, Statistics, Distribution, Spreadsheet, Table, Equation/Func, Inequality, Ratio. A mode is done when every tested key sequence gives the same result and screen content as the physical calculator, and it must pass before the next mode starts. The product carries its own name, branding and artwork, kept separate from the logic, with no Casio logo, names, fonts or assets. Cerberus and the installer come later.
- **Recorded in:** `docs/SCOPE.md`.
- **Status:** Accepted

## D-009 — Add `swarm` agent skill

- **Date:** 2026-12-23
- **Decision:** Keep and commit the `swarm` skill at `.agents/skills/swarm/SKILL.md` as a tenth project skill for parallel subagent exploration and audits.
- **Notes:** The skill uses OpenCode's native subagent tool. No upstream source, commit, or LICENSE file is recorded in the repository; provenance should be added if it becomes available.
- **Status:** Accepted

## D-010 — Commit `claude_webview` prototype and exclude salvage archive

- **Date:** 2026-12-23
- **Decision:** Commit the `claude_webview/` pywebview prototype for reference and further development. Keep `reference_salvage.zip` untracked and add it to `.gitignore`; the proprietary Casio reference archive stays outside version control per D-007.
- **Notes:** `claude_webview/app.py` imports `mvp_server.CalculatorController` from `E:\FORGE\casio_mvp`, so the prototype is not yet self-contained in this repository. The prototype includes `ui/ClassWizFontSet`; the font shipping decision from D-007 remains open.
- **Status:** Accepted

## D-011 — Import `engine/` and `mvp_server.py` from casio_mvp

- **Date:** 2026-12-23
- **Decision:** Commit the `engine/` package (27 Python files) and `mvp_server.py` as the initial calculator engine and controller snapshot imported from `E:\FORGE\casio_mvp`; the `casio_mvp` checkout remains read-only reference.
- **Notes:** The committed Python files are byte-identical to the corresponding files in `E:\FORGE\casio_mvp`. `mvp_server.py` still references browser assets not yet present in this repository, and integration with `claude_webview` and packaging remain pending.
- **Status:** Accepted

## D-012 — Root pywebview bridge and root `ui/` integration

- **Date:** 2026-12-23
- **Decision:** Establish the application entry point at root `app.py` with root `ui/` and root `requirements.txt`, copied from the `claude_webview/` prototype while leaving `claude_webview/` untouched as reference. Wire the Mentis UI directly to `mvp_server.CalculatorController` through a pywebview `js_api` bridge (`get_state`, `press`); do not run the legacy HTTP server. The `Api` bridge owns one fresh controller, wraps every controller call in its own `threading.Lock`, deep-copies returned state, validates dict payloads, and converts exceptions into a complete diagnostic error state (`ok: false`, `state: "ERROR"`, visible error text plus `bridgeError` details).
- **Adaptations (no engine edits):**
  - Root `ui/index.html` changes the menu button to `data-key="menu"` (keeping `data-shift="SETUP"`), because the controller blocks the `SETUP` action guard on `press_key({"key":"setup"})`.
  - `action="RESET"` (Shift+9) is intercepted by the bridge: it calls `reset_calculator("all")` and clears shift, alpha, insert mode, undo stack, menu cursor, base and expression viewport so returned state matches a fresh reset, including `selectedMode`.
  - Root `ui/app.js` waits for `pywebviewready`, fetches initial state, serializes presses through a promise queue with a request-sequence render guard, builds payload action labels from returned controller shift/alpha state, and renders bridge/init failures visibly on the LCD. LCD visuals and fonts stay as in the prototype.
- **Limitations:** no forward delete exists in the controller (DEL backspaces; Shift+DEL toggles insert mode; Alpha+DEL undoes); many shift/alpha legends remain unsupported by controller tokens and are not invented in the bridge. The OFL `ClassWizFontSet` shipping question from D-007/D-010 stays open; existing font assets are preserved unchanged.
- **Recorded in:** `docs/MEMORY.md` Phase A checkpoint.
- **Status:** Accepted
