---
name: swarm
description: "Fan out N parallel workers, drain them, and return one report. Use for @swarm, /swarm, 'swarm this', or parallel coverage, races, gauntlets, and exploration."
---

# Swarm

This skill uses OpenCode's native `subagent` tool. OpenCode subagents are child sessions that always run in the background and share the local workspace; the parent is notified as each child goes idle.

## Start

Track one entry per phase before launching anything (use the session's todo list if available):

1. Frame
2. Fan out
3. Aggregate
4. Report

## Phase A: Frame

1. State the done predicate and the artifact or report the swarm must return.
2. Choose the shape. Partition into slices, race N workers on identical briefs, or mix both. For a race or mixed shape, declare `first pass`, `rank all`, or `best-of` before spawning.
3. Pick the worker model.
   - Default for DeepSeek V4.1: omit `model` on every `subagent` call so each worker inherits the parent session's model. Do this for `auto` and `inherit-parent` too.
   - Override only when the user or a race arm names a model. Use OpenCode's `<providerID>/<modelID>` form, with an optional `#variant`, copied from the active model catalog. Never guess a slug or fall back to a Claude-only model name.
   - If OpenCode rejects a worker's model, relaunch that worker without `model` so it inherits the parent's DeepSeek V4.1 model, and say so in the report.
   - For a model race, name each arm's model up front. Add a `#variant` only when that model exposes one for the reasoning level the job needs.
4. Give each worker its own writable output path when it writes. Separate files or directories prevent collisions in the shared workspace; create a separate worktree first when a worker needs branch isolation. When workers verify or measure commits, each brief names the exact SHAs. A measurement brief also names the method (sample count, what one sample is, order). The worker records both in its result.

## Phase B: Fan out

Spawn all N workers together in one assistant message: emit N parallel `subagent` tool calls in the same message. Do not wait for one worker to finish before launching the next.

Each `subagent` call takes:

- `agent: "general"` for multi-step work that may edit or run commands, or `agent: "explore"` for read-only search and read slices.
- `description`: a 3-5 word label.
- `prompt`: the standalone brief.
- `model`: omitted to inherit the parent's DeepSeek V4.1 model, or the Phase A override.

If OpenCode rejects a launch with `Subagent depth limit reached`, stop and report `BLOCKED`: `experimental.subagent_depth` is too low (0 disables workers). Ask the user to raise it to at least 1, and do not edit their config yourself.

If a brief must start from a non-default branch, create or switch to that branch or worktree first and name its path and branch in the brief.

Every brief stands alone because each worker starts with fresh context. Include the goal, working directory and scope, exact slice or race arm, whether the worker is read-only or may write (and where), how to verify, and what to report. Reports use `PASS`, `ISSUES`, or `BLOCKED` with evidence. A worker that can prove a defect reports `ISSUES` and lists every issue it can prove, not only the first.

Each `subagent` call returns a `sessionID`; track them. To follow up with a running or finished worker, call `subagent` again with that `sessionID`. If a worker drops out or errors, proceed with N-1 and note it.

## Phase C: Aggregate

Read each worker's terminal idle report; OpenCode notifies the parent when a child goes idle. Drop a result that does not record the SHAs and method its brief names, and respawn that worker once with a fresh `subagent` call (continue its `sessionID` first when that session is still usable). After a second miss, record a gap. A gap does not count as a pass. For coverage, every required slice needs a result. For a race, apply the selection rule declared up front: `first pass`, `rank all`, or `best-of`. Do not paste raw worker dumps.

## Phase D: Report

Return one consolidated in-chat report with a result table, issue one-liners, gaps or dropouts, and the race rule when used.
