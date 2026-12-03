# VideoCreatorAI Harness Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans or superpowers:subagent-driven-development after the owner confirms execution. The implementation scope is Milestone 1 (Tasks 1–2). Task 0 is a separate technical spike. Tasks 3–5 are deferred.

**Current goal:** Add a read-only local CLI that recovers episode state across chats, reports style-rule status and explains action eligibility. Owner-confirmed final execution and output verification remain deferred.

**Architecture:** Milestone 1 reads current project data through a deterministic policy checker. Task 0 supplies independent evidence from a short HyperFrames prototype. The deferred milestone adds final input staging, terminal confirmation and output verification when its reopening conditions are met.

**Tech stack:** Python 3.12 standard library and `unittest` on Windows/PowerShell for M1. Task 0 uses the locally installed HyperFrames and `ffprobe`. The local render adapter and fake-adapter tests belong to M2.

**Spec:** [Approved technical design](../../../design_draft.md) · [Concept brief](../../../concepts_brief.md)

## Global Constraints

- Use the existing scenes, claims and asset files as authorities for their content. Keep patient media and archive files out of test fixtures and CLI responses.
- Treat script selection, scoped approvals, trial observations and successful final output as distinct facts. Keep previous decisions and deliverables.
- Permit warnings and allowed substitutions in preview/prototype. Require a selected approved WAV for official timing. For final render, require approved effective inputs fixed for one attempt, separate owner confirmation and matching provenance.
- Check rights and privacy for actual use, including fallback assets. HyperFrames qualifies first. Remotion enters consideration only after a documented qualifying failure. The adapter used for M2 must never imply this episode has permission to use it.
- The harness reads rule references, approval status and applicable fingerprints. Rule content lives in `rules/` and is never embedded in harness code.
- For registered rules, fingerprint and apply content-based blockers only to `approved` entries within the affected action's scope. A `candidate` has no approval fingerprint. Missing, changed or unreadable candidate entries can warn without blocking inspect, preview or prototype. Rights, privacy and action authorization are checked independently.
- Work in place unless the workspace changes into a Git checkout and isolation is requested. Keep production media, voice and existing review artifacts untouched.

## Optional Local Git Setup — Owner Approval Required

Propose `git init` for local history of harness source, project text and structured data. Ask the owner before creating the repository or its `.gitignore`. If approved, use explicit allowlists for the files to stage. Exclude WAV, MP4, patient imagery, generated previews, dependencies and caches. Exclude patient asset directories even if an image uses an unexpected extension. Check `git status --short --untracked-files=all`, inspect what the ignore rules cover, and review the explicit staging list before the first commit. Until approved, record milestones through changed-file lists and test evidence.

## File Map

Paths are relative to the project root. The dotted entry point will be `python -m videocreator_harness`.

| File | Responsibility |
|---|---|
| `videocreator_harness/__init__.py` and `__main__.py` | Package marker and CLI commands, argument parsing, human/JSON output and exit codes. |
| `videocreator_harness/episode.py` | Load and validate episode references and CSV/JSON records. Compute fingerprints for the values relevant to a decision. |
| `videocreator_harness/policy.py` | Evaluate action prerequisites and produce actionable diagnostics. |
| `harness/episodes/tai-kham.json` | Read-only registration for the existing fixture. Declare the episode ID, source/evidence pointers and optional references to `rules/STYLE.md`, `rules/tokens.json` and entries under `rules/components/`. |
| `tests/test_episode.py`, `tests/test_policy.py`, `tests/test_cli.py` | M1 standard-library tests, with temporary synthetic files for mutations. |
| `AGENTS.md`, `docs/harness/README.md` | Codex entry instructions, manual handoff verification and the bounds of the owner workflow. Preserve any existing project instructions. Add Claude Code entry instructions when that host is integrated. |
| `review/trials/s03-hyperframes-4s5.json`, `review/prototypes/s03-hyperframes-4s5/` | Planned Task 0 evidence and separate neutral prototype source/output. |

The M2 files and tests are named under the deferred tasks. Task 1 can register missing rule paths without creating a style or component library.

## Review Focus

- Same filenames, different bytes. Test a replaced approved WAV, an approved component and a changed candidate component.
- Conflicting or unreadable records. Guarantee that the affected permission cannot be inferred from a fixture or historical note.
- Missing review input versus rights failure. A permitted fallback can continue. Uncleared media actually selected for use stays blocked.
- Rules with mixed approval states. A directory entry cannot confer approval on a child file. A failed approved-file check affects only the actions that depend on it.
- Technical trial evidence. The historical v5 output, a successful encode without checklist evidence and an approved current prototype are distinct records.

## Task 0 — Separate HyperFrames S03 Technical Spike

**Scope:** A real **4.5-second** HyperFrames render using the version already installed. Use three neutral placeholders in place of patient materials. No production tests, voice, final output, dependency upgrades or changes to S03 v4/v5. Run this separately from the M1 implementation and its two-chat handoff. M1 can proceed while Task 0 is pending or unsuccessful. Confirm the one-off spike run before executing it.

- [x] Build a new, isolated prototype with a 4.5-second composition using the local engine. Use actual text with Vietnamese diacritics and the multiplication glyph. Beat order is title, panel, three placeholders entering in order, then the number highlight. The first readable numeric state is **13 × 12 mm**, with the digits and unit held together.
- [x] Validate the prototype using the installed CLI and capture the same scene frames after forward, backward and repeated seeks. In one engine/browser environment, compare decoded frame pixels at the chosen times. Check the loaded font/weight and inspect the glyphs and each beat around its entry and hold. Inspect the numeric beat from its first visible frame through the hold. There must be no intermediate number.
- [x] Render only the new prototype, to a distinct prototype path, and check its duration and frame rate with `ffprobe`. Verify the encoded result against the same four criteria. Keep the approved hero and v5 motion files as historical references.
- [x] Write `review/trials/s03-hyperframes-4s5.json` with episode, variant, HyperFrames version, duration, output path, run date, evidence paths and one result for each criterion: `vietnamese-font`, `repeatable-seek`, `four-beats`, and `fixed-measurement`. Record `pass`, `fail`, or `blocked` with an explanation. The overall result is `pass` only when an actual encode exists and all four checks pass. A failed launch or missing evidence does not count as a completed checklist pass.

## Milestone 1 — Read-only handoff

### Task 1 — Load the case and validate its evidence

**Files:** Create `episode.py`, the package marker, the episode registration and `tests/test_episode.py`.

**Interface:** `load_episode(root: Path, episode_id: str) -> Episode`. `Episode` carries stable episode ID, active source references, indexed scenes/claims/assets, scoped decisions, historical observations and rule references. Each diagnostic names its source file and row, field or ID. A rule file reference has a path, `candidate` or `approved` status, and approval scope where applicable. An approved reference also carries its expected fingerprint. Report the observed SHA-256 for readable approved files. Use deterministic SHA-256 of the relevant structured fields when comparing a scoped decision.

Register `rules/STYLE.md` and `rules/tokens.json` separately. Use `rules/components/` as a location, with an explicit status on each registered component file. Unregistered files do not inherit approval from a directory. Initial references may be `candidate` while files are absent. No auto-promotion, rewriting or embedding of rule content.

- [x] Add tests `test_loads_nine_scenes_and_historical_s03`, `test_reports_duplicate_and_broken_references`, `test_rejects_unknown_record_version`, `test_preserves_active_and_archived_distinction` and `test_only_approved_rule_entries_are_fingerprinted`. Assert active script `VS-09-r1`, S03 scoped to v4/v5 history, and no selected WAV. Assert archived Piper cannot satisfy current timing. Test one approved component next to a missing candidate without creating or upgrading any rule files.
- [x] Run `python -m unittest discover -s tests -p test_episode.py -v` and confirm failure before implementation.
- [x] Implement deterministic read-only parsing with case evidence pointers. Accept UTF-8 with or without BOM. Validate unique IDs, scene joins, asset-parent and fallback references. A missing or unsupported source produces a diagnostic and cannot provide approval.
- [x] Rerun the task tests. Record the changed files and passing result.

### Task 2 — Check requested actions and prove chat handoff

**Files:** Create `policy.py`, `__main__.py`, `tests/test_policy.py`, `tests/test_cli.py`, `AGENTS.md` and `docs/harness/README.md`.

**Interface:** `evaluate(episode: Episode, action: str, scope: str | None) -> CheckResult`. Result contains deterministic `eligibility`, `warnings`, `blockers` and `evidence`. Expose `status --episode tai-kham` and `check --episode tai-kham --action ...` with optional `--json`. Action identifiers are `inspect`, `preview`, `prototype`, `official-timing`, `qa-artifact` and `final-render`. Exit 0 for a valid status or eligible check, 2 for a blocked or invalid request. Runtime failure uses 1 once execution exists.

- [x] Add tests for official timing blocked without WAV, authorized silent preview with allowed fallback, uncleared actual asset blocked despite an available fallback, and invalidation when approved fields or WAV bytes change. Missing or changed candidate rules warn without closing inspect, preview or prototype. A missing or changed approved rule blocks only dependent actions. Add tests for historical evidence never passing current gates and a pending or incomplete HyperFrames trial never opening Remotion consideration. Assert stable warning/blocker IDs, source pointers and JSON output.
- [x] Run `python -m unittest discover -s tests -p 'test_*.py' -v` and confirm the new cases fail before implementation.
- [x] Implement scoped action rules. Distinguish missing input warnings in preview/prototype from missing authorization or asset restrictions. Preserve separate case evidence for review, medical/legal and final. The M1 final check reports prerequisites and reports execution as unavailable. The README describes the harness as advisory. It cannot prevent direct engine calls. The owner confirms the final render in their terminal when that path is available. Project instructions and configured host approvals support that workflow.
- [x] Rerun tests. Validate that `status` on the real fixture reports the nine scenes, S03 history and missing platform, audience and master WAV. Report the four trial states from current evidence, with any separate spike outcome shown at its own scope. Verify source files remain unchanged after reading.
- [x] Run the documented read-only handoff in two fresh Codex chats without the source chat transcript. Compare the same inputs, rule statuses, approved fingerprints, authorization state and reasons. Keep read-only proof and the measured handoff time. The handoff runs no engine and starts no production trial.

[Execution and handoff evidence](../../harness/M1-VERIFICATION.md)

## Milestone 2 — Deferred

**Tasks 3–5 are outside the current execution scope.** Reopen only after both conditions are evidenced:

1. A real HyperFrames S03 4.5-second prototype with neutral placeholders has passed all Task 0 checklist items and its trial record links the output and evidence.
2. `tokens.json` and the local component set have reached **v0.1**, with their rule references and version recorded.

Reopening the plan gives no final render permission. The final action still requires its own approvals and owner confirmation. The work below is retained for the reopening review.

### Task 3 — Assemble and validate the final package

**Files:** Create `final_inputs.py` and `tests/test_final_inputs.py`. Extend `episode.py` and `policy.py` for final package and approval binding.

**Interface:** `stage_final_inputs(package: FinalPackage, attempt_dir: Path) -> Manifest` and `verify_manifest(manifest: Manifest, staged_root: Path) -> tuple[Diagnostic, ...]`. `FinalPackage` declares reviewed inputs and the actual local entry, resources, local component dependencies, output profile, use scope, destination and engine identity. A manifest maps paths to exact bytes with SHA-256, lists relevant decision IDs, and gives the canonical digest for confirmation.

- [ ] Test accepted synthetic bundle, replacement under the same name, missing and unlisted dependencies, duplicate case-insensitive relative paths, URLs, path traversal, symlinks/junctions and an adapter reporting incomplete dependency resolution. Verify that a changed required input blocks final while the same absence is only a warning in an authorized preview with a permitted substitute.
- [ ] Run `python -m unittest discover -s tests -p test_final_inputs.py -v` and confirm failure.
- [ ] Implement streaming hashes and copying to an attempt-specific staging directory. Verify staged bytes against approved scope. The supported adapter must demonstrate that it consumes the staged inputs and reject unresolved resource loading. An arbitrary script with unproven resource closure remains unsupported for final export.
- [ ] Rerun tests and record scope coverage.

### Task 4 — Confirm, execute and verify using a fake adapter

**Files:** Create `render.py` and `tests/test_render.py`. Extend `__main__.py`, `test_cli.py` and the README.

**Interfaces:** `render_final(request: FinalRequest, adapter: RenderAdapter, terminal: Terminal) -> RenderResult` and `verify_output(episode: Episode, output: Path) -> VerificationResult`. The adapter validates closure, runs from staged inputs and checks the output. The terminal interface exposes interactivity and one explicit confirmation. CLI adds `render-final` and `verify`. For `verify`, exact historical validity is reported separately from eligibility as the current deliverable.

- [ ] Write failing tests for refusal without an interactive affirmative answer, input or destination changed while prompting, concurrent invocation, engine failure after writing bytes, no output after successful exit, technical validation failure, interruption before success commit, output replacement and external output. Assert no launch on cancellation or rejection. Assert a previous verified output survives each failed retry. Assert a fresh attempt needs a fresh confirmation.
- [ ] Run `python -m unittest discover -s tests -p test_render.py -v` and confirm failure.
- [ ] Implement the per-episode cooperative lock and unique attempt paths. Recheck current decisions, staged digests and destination after the prompt. Record the attempt before launch. Record verified success only after engine success, technical checks, and hash. Publish the attempt-specific file and success record before advancing the current pointer. Replace records and the pointer atomically on the same volume. Incomplete attempts stay unresolved and cannot become current. A sample record must never appear as a production authorization.
- [ ] Run the full suite. Using neutral fixture data only, verify that inspection distinguishes untracked, incomplete, failed, historical and current verified outputs. If `status` does not hash on that invocation, report a recorded candidate awaiting verification.

### Task 5 — Connect the supported HyperFrames path

**Files:** Create `hyperframes.py` and `tests/test_hyperframes.py`. Connect the adapter in `__main__.py` and document its supported package shape in the README.

**Interface:** `HyperFramesAdapter` implements the Task 4 adapter contract. Input is the staged local manifest and a pinned toolchain. Launch uses an explicit executable and argument list, with an attempt-local output path. Output check uses structured `ffprobe` data and the selected delivery spec.

- [ ] Add failing tests with mocked subprocesses for the exact staged working directory and input paths, executable/toolchain mismatch, escaping or remote access in supported package form, invalid/empty output, and codec/frame/duration/voice-track mismatch against the selected profile.
- [ ] Run `python -m unittest discover -s tests -p test_hyperframes.py -v` and confirm failure.
- [ ] Implement the narrow local adapter against the installed version's verified interface. Reuse an existing local installation. Avoid installer commands and automatic downloads. Refuse unsupported assets, components, runtime resolution or package types when they cannot be fixed as required. Probe output separately from recording a recognized deliverable.
- [ ] Run the full suite with the fake engine and mocked subprocesses. Check version/availability and actual command help without launching render. Any real neutral encode is a separate check requiring explicit permission and terminal confirmation. Until that check runs, report real-engine rendering as unverified. The current case remains blocked for any final render while its gates are open.

## Current Execution Exit — Milestone 1

Run `python -m unittest discover -s tests -v` and inspect the terminal results. Link the two-chat handoff evidence for M1. Check that only in-scope harness files, instructions and tests changed during M1. Confirm that removing the new entry points leaves existing episode data readable. Stop after Task 2. Record Task 0 separately if it has run. Leave Tasks 3–5 deferred, and start no production trials.

## Layered workspace migration

- Read layer roots from `harness/config.json` with `core_root: core`, `brand_root: brand` and `episodes_root: episodes`. The standalone context reader's `load_episode` resolves the episode ID under the configured `episodes_root` and reads `episode.json`.
- Run `python -B -m harness.context --episode tai-kham` from the workspace root. It reports core rules, brand instructions and candidate files, then episode instructions. Each entry shows version and SHA-256. A core or brand version mismatch with the episode pin emits a warning. Hashes describe the files read.
- The existing M1 loader and CLI keep their current interface and read the previous paths through the local compatibility links. A later implementation can route the M1 loader through the same config and layered registration, following the legacy-data pointer where needed. Retire the links only once that handoff is verified, in a separately authorized change.
- Compare context output in two fresh read-only Codex sessions. Record the migration and checksum evidence in `MIGRATION.md`. This layout migration leaves the Task 3–5 prerequisites and scope in place.
