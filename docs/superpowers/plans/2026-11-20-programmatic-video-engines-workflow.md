# Programmatic Video Engines & Workflow Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the 4-phase programmatic video tooling and component stack (`tools.align_voice`, `brand/components/` Kit `v0.1 candidate` + 4 Opt-in Adapters + `tools.lint_scene` + `tools.check_seek` + Antigravity/Codex/Claude sync, 6-scene generalization verification, and semi-manual `tools.harvest_press`) without breaking Milestone 1 harness tests.

**Architecture:** Isolate Python dependencies inside project-local `D:\VideoCreatorAI\.venv` (with Faster Whisper models cached in `D:\VideoCreatorAI\.cache\whisper-models`) and JS runtime packages locally inside `D:\VideoCreatorAI\node_modules` (or pinned vendor copies). Enforce the 3-tier **Mandatory / Default / Free** contract via `brand/components/edopi-motion-kit.js` (`v0.1 candidate`), static scene linting (`tools.lint_scene`), and dynamic forward/backward/random seek hashing (`tools.check_seek`), while keeping `core/skills/` and `.agents/rules/*.md` physically synced under 12,000 chars per file.

**Tech Stack:** Python 3.12 (`unittest`, `faster-whisper`, `Pillow`, optional `playwright`), Node.js / Browser DOM + SVG + CSS 3D + `gsap`, Opt-in `paper`, `pixi.js`, `three`, `p5`, HyperFrames CLI, `ffmpeg`/`ffprobe`.

**Spec:** [docs/superpowers/specs/2026-11-20-programmatic-video-engines-workflow-design.md](../specs/2026-11-20-programmatic-video-engines-workflow-design.md)

## Global Constraints

- Follow exact 4-phase execution order: Phase 1 (`tools.align_voice`) → Phase 2 (Kit core `v0.1` + 4 Opt-in Adapters + `tools.lint_scene` + `tools.check_seek` + Agent sync) → Phase 3 (6-scene generalization verification) → Phase 4 (`tools.harvest_press`).
- `brand/components/edopi-motion-kit.js` and its adapters remain `v0.1 (candidate)` until all 4 promotion gates in Spec §6.1 pass; do not freeze API prematurely.
- Python packages live in `D:\VideoCreatorAI\.venv`; Faster Whisper downloads use `download_root="D:/VideoCreatorAI/.cache/whisper-models"`; JS runtimes live inside project workspace. Do not clean or move user's C-drive caches.
- All 24 existing M1 tests (`python -B -m unittest discover -s tests -v`) must remain passing after every task.
- Every instruction, rule, skill, and pointer file in `core/`, `brand/`, `episodes/`, `.agents/rules/`, `.agents/skills/`, `.claude/skills/`, `.codex/skills/` must be `< 12,000` characters, physically copied (no symlinks/junctions), and pass `python -B style-lab/bakeoff/sync_instructions.py`.
- Medical hard rules: no count-up on medical metrics, hold `>= 1.0s` (`>= 30` frames @ 30fps) at end of scene, no AI upscale/sharpen, small ultrasound crops `<= 1.5x`, mandatory `ILLUSTRATION / SCHEMATIC` badge on drawn diagrams, mandatory `claimId` on `clinicalMetric`, and `requiresHumanConfirmation: true` on medical metric voice cues.
- Determinism phrasing and verification: deterministic on the same machine, version, and configuration, verified via `tools.check_seek` (forward, backward, seeded-random frame hash equality).

## Review Focus

1. **Silent / malformed WAV or missing `faster-whisper` model offline:** `tools.align_voice` must not crash with unhandled tracebacks; it must validate WAV headers, preserve source WAV SHA-256 unchanged, and report clear diagnostics when `faster-whisper` is unavailable or produces zero words.
2. **Third-party library false positives in `tools.lint_scene`:** A valid scene containing `node_modules/` or `vendor/` files with `requestAnimationFrame` / `Math.random` must NOT trigger `DETERMINISTIC_ADAPTER_ONLY` because linting is strictly scoped to scene-owned files.
3. **Opt-in Adapter lazy loading leak:** Loading a core SVG/CSS scene must NOT load `paper`, `pixi`, `three`, or `p5` runtime scripts; conversely, calling `ctx.usePaper/usePixi/useThree/useP5` must cleanly bind to the deterministic `seek(frame)` loop and pass `tools.check_seek`.
4. **Medical claim mismatch or count-up bypass:** Passing a `clinicalMetric` with missing `claimId`, an unknown `claimId`, or a value (`"15 × 12 mm"`) contradicting `claims.csv` (`"13 × 12 mm"`) must be `BLOCKED` by `CLAIM_ID_TRACE`.
5. **Privacy / EXIF leak or missing Playwright in `tools.harvest_press`:** Images containing EXIF/GPS tags must have 100% metadata stripped before hashing and saving under `<asset_id>.<ext>`; original filenames/URLs must only appear in `restricted-origin-manifest.json`, `rights_status` must default to `uncleared`, and missing Playwright must degrade gracefully to `PLAYWRIGHT_UNAVAILABLE` without crashing.

---

## File Structure Map

- `tools/__init__.py` — Package marker for project CLI tools.
- `tools/align_voice.py` — Phase 1 CLI: Faster Whisper alignment (`with_initial_prompt` / `without_initial_prompt` / `both`), `confidence` + `promptDriftMs`, mandatory `requiresHumanConfirmation` on medical metrics, `--benchmark` MedAE/MaxAE evaluator.
- `tests/fixtures/align_voice/ground_truth_3wavs.json` — Ground-truth benchmark schema & 3-WAV fixture metadata for `tools.align_voice`.
- `tests/test_align_voice.py` — Unit & benchmark tests for `tools.align_voice`.
- `brand/components/edopi-tokens.css` — Phase 2 `v0.1 (candidate)` WCAG colors, Barlow font faces, 9:16 safe-zone & caption tokens.
- `brand/components/edopi-motion-kit.js` — Phase 2 `v0.1 (candidate)` core runtime (`EDOPI.createScene`, `EDOPI.math`, `ctx.camera`, `EDOPI.blocks.{clinicalMetric,pressCard,evidenceMedia,schematicStage,captionBar}`, lazy adapter loader).
- `brand/components/adapters/{paper-adapter.js,pixi-adapter.js,three-adapter.js,p5-adapter.js}` — Phase 2 `v0.1 (candidate)` 4 Opt-in Deterministic Engine Adapters.
- `tools/lint_scene.py` — Phase 2 static linter (7 rules covering Mandatory + Default tiers only; scoped strictly to scene files).
- `tests/fixtures/lint_scene/` — 5 good/bad scene fixtures (`good_core_scene`, `good_adapter_scene`, `bad_missing_claim_trace`, `bad_count_up_and_raw_raf`, `bad_vendor_false_positive_check`).
- `tests/test_lint_scene.py` — Unit tests pinning all 7 lint rules and vendor-exclusion boundary.
- `tools/check_seek.py` — Phase 2 dynamic seek determinism verifier (forward, backward, seeded-random render + SHA-256 comparison).
- `tests/test_check_seek.py` — Verification tests for `check_seek` on core kit + all 4 Opt-in Adapters.
- `.agents/rules/medical-release.md` & `.agents/rules/workflow.md` — Thin pointer files (`trigger: always_on` + `@../../core/rules/*.md`) for Antigravity IDE.
- `core/skills/video-art-direction/SKILL.md` & `core/skills/video-motion-engineering/SKILL.md` — Updated for 3-tier Kit `v0.1`, `align_voice`, `lint_scene`, `check_seek`, and `harvest_press` (`< 12,000` chars).
- `style-lab/bakeoff/sync_instructions.py` — Updated to validate `.agents/rules/*.md` pointers, document `.agents/skills/`, and conditionally verify `.gemini/skills/`.
- `episodes/tai-kham/review/kit-v01-trials/` — Phase 3 generalization test suite (`>= 6` scene archetypes + fresh-chat & Antigravity IDE trial records + blind phone ranking sheet).
- `tools/harvest_press.py` — Phase 4 semi-manual press asset harvester (Playwright probe, `asset_id` naming, EXIF strip, `restricted-origin-manifest.json`, `rights_status: uncleared`).
- `tests/test_harvest_press.py` — Unit tests for EXIF stripping, `asset_id` renaming, manifest isolation, `uncleared` default, and Playwright probe fallback.

---

## Phase 1: `tools.align_voice` (Audio Alignment & Ground-Truth Benchmark)

### Task 1: Project Python `.venv` & `tools.align_voice` Core Alignment + Benchmark

**Files:**
- Create: `tools/__init__.py`
- Create: `tools/align_voice.py`
- Create: `tests/fixtures/align_voice/ground_truth_3wavs.json`
- Test: `tests/test_align_voice.py`

**Interfaces:**
- Consumes: `episodes/<id>/source/scenes.json`, `episodes/<id>/source/claims.csv`, WAV files in `episodes/<id>/voice/`.
- Produces:
  - `align_wav(wav_path: Path, scene_text: str, *, prompt_mode: str = "both", model_size: str = "small", download_root: Path = Path("D:/VideoCreatorAI/.cache/whisper-models"), fps: int = 30, claims: dict | None = None) -> dict`
  - `evaluate_benchmark(ground_truth_path: Path, *, prompt_mode: str = "both") -> dict` returning `{"with_initial_prompt": {"medae_ms": float, "maxae_ms": float}, "without_initial_prompt": {"medae_ms": float, "maxae_ms": float}, "per_file": [...]}`
  - CLI: `python -B -m tools.align_voice --episode <id> [--wav <path> --scene <scene_id>] [--prompt-mode with|without|both] [--benchmark <gt.json>]`
  - Output schema `cues.json`: each cue contains `voiceCueId`, `claimId`, `kind`, `matchedText`, `startMs`, `endMs`, `startFrame`, `endFrame`, `confidence`, `promptDriftMs`, `requiresHumanConfirmation`, `humanConfirmed`, `confirmedBy`.

- [ ] **Step 1: Set up project-local `.venv` on D drive and verify `faster-whisper` + `Pillow` import**

Run:
```powershell
python -m venv D:\VideoCreatorAI\.venv
D:\VideoCreatorAI\.venv\Scripts\python.exe -m pip install --upgrade pip faster-whisper pillow
D:\VideoCreatorAI\.venv\Scripts\python.exe -c "import faster_whisper, PIL; print('OK')"
```
Expected: `OK` and `.venv` created strictly inside `D:\VideoCreatorAI\.venv` (ensure `.venv/` and `.cache/` are in `.gitignore`).

- [ ] **Step 2: Write failing tests in `tests/test_align_voice.py`**

Tests to include:
- `test_medical_metric_cue_always_requires_human_confirmation`: even when `confidence == 0.99` and `promptDriftMs == 0`, a cue matching a numeric/medical claim (`"13 × 12 mm"`, `claimId="C05"`) has `requiresHumanConfirmation is True` and `humanConfirmed is False`.
- `test_low_confidence_or_high_prompt_drift_sets_warning`: `confidence < 0.80` or `promptDriftMs > 120` sets `reviewStatus == "low_confidence_warning"`.
- `test_frame_conversion_and_hold_padding`: verifies `frame = round(ms * fps / 1000)` and `durationFrames >= endFrame + round(1.0 * fps)`.
- `test_source_wav_sha256_unchanged_and_invalid_wav_returns_error`: verifies source WAV hash is untouched and corrupt/empty WAV raises clean `ValueError` / exit code 2.
- `test_benchmark_computes_medae_and_maxae_for_both_prompt_modes`: mocks/feeds 3 ground-truth WAV entries and asserts exact `medae_ms` and `maxae_ms` calculations for both `with_initial_prompt` and `without_initial_prompt`.

- [ ] **Step 3: Run tests to verify they fail**

Run: `D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m unittest tests.test_align_voice -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'tools'`).

- [ ] **Step 4: Implement `tools/__init__.py` and `tools/align_voice.py`**

Implement:
- WAV header validation + `sha256` fingerprinting using `videocreator_harness.episode.file_fingerprint`.
- `Faster Whisper` runner with `WhisperModel(model_size, device="cpu", compute_type="int8", download_root=str(download_root))` executing `language="vi"`, `word_timestamps=True`, supporting `with_initial_prompt`, `without_initial_prompt`, and `both` (computing `promptDriftMs = abs(start_with - start_without)`).
- Vietnamese semantic phrase grouper mapping word timestamps to script punctuation, `[pause ...ms]` markers, and `claims.csv` numeric/classification terms; assigns `voiceCueId`, `claimId`, `confidence`, `requiresHumanConfirmation` (forced `True` for all medical metrics/classifications).
- `--benchmark` mode computing `medae_ms` and `maxae_ms` against a 3-WAV hand-labeled JSON fixture.

- [ ] **Step 5: Create `tests/fixtures/align_voice/ground_truth_3wavs.json` and run full unit + M1 test suite**

Prepare the 3-WAV benchmark fixture (using 3 existing local Vietnamese WAV samples or owner-supplied WAVs in `episodes/tai-kham/voice/` with hand-marked `startMs`/`endMs` boundaries) and run:
```powershell
D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```
Expected: All `test_align_voice` tests + all 24 M1 tests PASS.

- [ ] **Step 6: Run real 3-WAV `--benchmark` verification and record MedAE/MaxAE report**

Run:
```powershell
D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m tools.align_voice --benchmark tests/fixtures/align_voice/ground_truth_3wavs.json --prompt-mode both
```
Expected: Prints `MedAE` (target `<= 80 ms`) and `MaxAE` (target `<= 200 ms`) for both `with_initial_prompt` and `without_initial_prompt`, plus saves benchmark evidence JSON.

- [ ] **Step 7: Commit Phase 1**

```powershell
git add .gitignore tools/__init__.py tools/align_voice.py tests/test_align_voice.py tests/fixtures/align_voice/ground_truth_3wavs.json
git commit -m "feat(audio): add tools.align_voice with Faster Whisper dual-prompt benchmark and medical cue confirmation"
```

---

## Phase 2: Kit Lõi `v0.1 (candidate)` + 4 Opt-in Adapters + `tools.lint_scene` + `tools.check_seek` + Agent Sync

### Task 2: `brand/components/` Kit Lõi `v0.1 (candidate)` & 4 Opt-in Adapters

**Files:**
- Create: `brand/components/edopi-tokens.css`
- Create: `brand/components/edopi-motion-kit.js`
- Create: `brand/components/adapters/paper-adapter.js`
- Create: `brand/components/adapters/pixi-adapter.js`
- Create: `brand/components/adapters/three-adapter.js`
- Create: `brand/components/adapters/p5-adapter.js`
- Create: `package.json` (project-local JS dependencies pinned: `gsap`, `paper`, `pixi.js`, `three`, `p5`)
- Modify: `brand/brand.json` (register `v0.1` `candidate` component files)

**Interfaces:**
- Produces global `window.EDOPI` API (`version: "0.1-candidate"`):
  - `EDOPI.createScene({ compositionId, fps, durationFrames, cues, onFrame })` → registers paused `window.__timelines[compositionId]` and `window.__edopiSeek(frame)` for HyperFrames & `check_seek`.
  - `EDOPI.math.{clamp01, smoothOut, gentleInOut, atFrame, stagger}`
  - `ctx.camera.panTo({ x, y, scale, progress })`, `ctx.drawStroke(selector, progress)`, `ctx.radarPulse(selector, frame, period)`
  - `EDOPI.blocks.clinicalMetric({ claimId, voiceCueId, label, value, unit, sublabel, source })` (throws if `claimId` missing; clip-path reveal only, no count-up; emits `data-claim-id`, `data-voice-cue-id`, `data-metric-value`).
  - `EDOPI.blocks.pressCard({ claimId, assetId, voiceCueId, url, outlet, headline, excerpt, highlightPhrase })`
  - `EDOPI.blocks.evidenceMedia({ assetId, voiceCueId, src, naturalCropSize, displayBox, caption, sourceLabel, maxScale = 1.5 })`
  - `EDOPI.blocks.schematicStage({ claimId, voiceCueId, title, badge = "ILLUSTRATION / SCHEMATIC", content })`
  - `EDOPI.blocks.captionBar({ segments })` (each segment `{ voiceCueId, claimId, text, startFrame, endFrame }`)
  - Opt-in Adapters (loaded ONLY when scene explicitly imports/calls them):
    - `EDOPI.adapters.usePaper(canvasSelector, setupFn, onFrameFn)` (`view.autoUpdate = false`)
    - `EDOPI.adapters.usePixi(containerSelector, options, setupFn, onFrameFn)` (`autoStart: false`, `ticker.stop()`, explicit `renderer.render`)
    - `EDOPI.adapters.useThree(containerSelector, options, setupFn, onFrameFn)` (`preserveDrawingBuffer: true`, no rAF loop, explicit `renderer.render`)
    - `EDOPI.adapters.useP5(containerSelector, { seed }, setupFn, onFrameFn)` (`randomSeed(seed)`, `noiseSeed(seed)`, `noLoop()`)

- [ ] **Step 1: Install pinned JS libraries locally in `D:\VideoCreatorAI`**

Run:
```powershell
npm init -y
npm install --save-exact gsap paper pixi.js three p5
```
Expected: `node_modules/` created inside `D:\VideoCreatorAI` (ensure `node_modules/` is gitignored) and exact versions locked in `package.json` / `package-lock.json`.

- [ ] **Step 2: Create `brand/components/edopi-tokens.css` (`v0.1 candidate`)**

Include WCAG-verified EDOPI palette (`--bg-top: #F4FAF6`, `--bg-bottom: #E3F3EA`, `--primary: #1B8556` achieving `4.63:1` white contrast, `--primary-dark: #0F4D36`, `--accent: #F5A524`, `--text-muted: #3F5A4E`, `--surface: #FFFFFF`), `@font-face` for local `brand/fonts/barlow/Barlow-{Regular,Bold}.ttf`, 9:16 safe-zone variables, and base styles for the 5 building blocks.

- [ ] **Step 3: Implement `brand/components/edopi-motion-kit.js` (`v0.1 candidate`)**

Implement `EDOPI.createScene`, `EDOPI.math`, `ctx.camera`, `ctx.drawStroke`, `ctx.radarPulse`, and all 5 traceable `EDOPI.blocks` (`clinicalMetric` throwing immediately if `!claimId` or if count-up options are passed). Do NOT import or execute `paper`/`pixi`/`three`/`p5` in this core file.

- [ ] **Step 4: Implement all 4 Opt-in Adapters in `brand/components/adapters/`**

Create `paper-adapter.js`, `pixi-adapter.js`, `three-adapter.js`, and `p5-adapter.js`, each registering itself onto `window.EDOPI.adapters` and enforcing frame-locked rendering with zero internal `requestAnimationFrame` loops.

- [ ] **Step 5: Register `v0.1 (candidate)` components in `brand/brand.json` and verify `harness.context` & M1 tests**

Run:
```powershell
python -B -m harness.context --episode tai-kham
python -B -m unittest discover -s tests -v
```
Expected: Exit code 0; all 24 M1 tests PASS.

- [ ] **Step 6: Commit Task 2**

```powershell
git add package.json package-lock.json brand/brand.json brand/components/
git commit -m "feat(brand): add edopi-motion-kit v0.1 candidate core and 4 opt-in deterministic adapters"
```

---

### Task 3: Static Scene Linter (`tools.lint_scene`) & Good/Bad Fixture Suite

**Files:**
- Create: `tools/lint_scene.py`
- Create: `tests/fixtures/lint_scene/good_core_scene/{index.html,cues.json}`
- Create: `tests/fixtures/lint_scene/good_adapter_scene/{index.html,cues.json}`
- Create: `tests/fixtures/lint_scene/bad_missing_claim_trace/{index.html,cues.json}`
- Create: `tests/fixtures/lint_scene/bad_count_up_and_raw_raf/{index.html,cues.json}`
- Create: `tests/fixtures/lint_scene/bad_vendor_false_positive_check/{index.html,cues.json,node_modules/fake-lib/index.js}`
- Test: `tests/test_lint_scene.py`

**Interfaces:**
- Consumes: `episodes/<id>/source/{claims.csv,assets.csv,scenes.json}`, `episodes/<id>/episode.json` (for `overrides`), and scene-owned files in `--scene-dir`.
- Produces:
  - `lint_scene(scene_dir: Path, *, claims_path: Path, assets_path: Path, scenes_path: Path, episode_path: Path | None = None, scene_id: str | None = None, strict: bool = False) -> LintReport`
  - CLI: `python -B -m tools.lint_scene --episode <id> --scene <scene_id> [--scene-dir <path>] [--strict] [--json]`
  - Exit code 0 (`PASS` / `PASS_WITH_WARNINGS`), exit code 2 (`BLOCKED`).

- [ ] **Step 1: Create the 5 good/bad scene fixtures under `tests/fixtures/lint_scene/`**

Build all 5 fixtures specified in Spec §6.4.A (including `bad_vendor_false_positive_check/node_modules/fake-lib/index.js` containing `requestAnimationFrame` and `Math.random()`).

- [ ] **Step 2: Write failing tests in `tests/test_lint_scene.py`**

Tests to include:
- `test_good_core_scene_passes_with_zero_findings`
- `test_good_adapter_scene_passes`
- `test_missing_or_mismatched_claim_id_blocked_by_claim_id_trace` (checks both missing `claimId` and value `"15 × 12 mm"` vs `"13 × 12 mm"` in `claims.csv`)
- `test_count_up_and_raw_raf_blocked` (checks `NO_COUNT_UP_OR_RAW_COUNTER` and `DETERMINISTIC_ADAPTER_ONLY`)
- `test_vendor_and_node_modules_excluded_from_scan` (asserts `bad_vendor_false_positive_check` returns `PASS`)
- `test_default_tier_multi_layer_warning_cleared_by_override` (checks `MULTI_LAYER_CHOREOGRAPHY` warning vs documented `overrides`)
- `test_hold_duration_below_30_frames_blocked` (checks `HOLD_DURATION_CHECK`)

- [ ] **Step 3: Run tests to verify they fail**

Run: `D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m unittest tests.test_lint_scene -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'tools.lint_scene'`).

- [ ] **Step 4: Implement `tools/lint_scene.py`**

Implement all 7 rules (`KIT_IMPORT_REQUIRED`, `CLAIM_ID_TRACE`, `NO_COUNT_UP_OR_RAW_COUNTER`, `DETERMINISTIC_ADAPTER_ONLY`, `SCHEMATIC_BADGE_AND_SOURCE`, `HOLD_DURATION_CHECK`, `MULTI_LAYER_CHOREOGRAPHY`), strictly skipping `node_modules/`, `vendor/`, `dist/`, `.git/`, `__pycache__/`, and only auditing Mandatory (Tier 1) + Default (Tier 2) rules.

- [ ] **Step 5: Run tests to verify they pass**

Run: `D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m unittest tests.test_lint_scene -v`
Expected: PASS (all 7 tests green).

- [ ] **Step 6: Commit Task 3**

```powershell
git add tools/lint_scene.py tests/test_lint_scene.py tests/fixtures/lint_scene/
git commit -m "feat(lint): add tools.lint_scene with 7 rules, claim tracing, and good/bad fixtures"
```

---

### Task 4: Dynamic Seek Determinism Verifier (`tools.check_seek`) & Adapter Seek Tests

**Files:**
- Create: `tools/check_seek.py`
- Create: `tests/fixtures/check_seek/{core-scene,paper-scene,pixi-scene,three-scene,p5-scene}/index.html`
- Test: `tests/test_check_seek.py`

**Interfaces:**
- Consumes: Any scene directory implementing `window.__edopiSeek(frame)` (via `EDOPI.createScene`).
- Produces:
  - `check_seek(scene_dir: Path, frames: list[int], *, seed: int = 20261120, width: int = 1080, height: int = 1920) -> SeekReport`
  - CLI: `python -B -m tools.check_seek --scene-dir <path> --frames 0,25,60,95,120,149 [--seed 20261120] [--json]`
  - Report includes machine/browser version metadata, per-frame `sha256` hashes for `forward`, `backward`, and `random` passes, and `result: "pass" | "fail"`.

- [ ] **Step 1: Verify Playwright availability in `.venv` (using existing Chromium on machine, no duplicate download)**

Run:
```powershell
D:\VideoCreatorAI\.venv\Scripts\python.exe -m pip install playwright
D:\VideoCreatorAI\.venv\Scripts\python.exe -c "from playwright.sync_api import sync_playwright; p=sync_playwright().start(); b=p.chromium.launch(); print(b.version); b.close(); p.stop()"
```
Expected: Prints Chromium version cleanly using the existing Playwright browser installation.

- [ ] **Step 2: Create 5 minimal test scenes under `tests/fixtures/check_seek/`**

Create one scene for Kit Core (`SVG + CSS 3D + GSAP`) and one scene per Opt-in Adapter (`paper-scene`, `pixi-scene`, `three-scene`, `p5-scene`), plus one intentionally non-deterministic control scene (mutating state across frames) to prove `check_seek` catches real seek bugs.

- [ ] **Step 3: Write failing tests in `tests/test_check_seek.py`**

Tests to include:
- `test_core_scene_passes_forward_backward_random_seek`
- `test_paper_adapter_passes_check_seek`
- `test_pixi_adapter_passes_check_seek`
- `test_three_adapter_passes_check_seek`
- `test_p5_adapter_passes_check_seek`
- `test_stateful_nondeterministic_scene_fails_check_seek`
- `test_core_scene_does_not_load_unused_adapters` (verifies lazy opt-in: `window.paper`, `window.PIXI`, `window.THREE`, `window.p5` remain `undefined` in `core-scene`).

- [ ] **Step 4: Run tests to verify they fail**

Run: `D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m unittest tests.test_check_seek -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'tools.check_seek'`).

- [ ] **Step 5: Implement `tools/check_seek.py`**

Launch local static HTTP server serving workspace root (so relative `brand/components/` and `node_modules/` paths resolve cleanly), open Playwright Chromium at exact viewport, seek `frames` in forward, backward, and seeded-random order, screenshot each frame to PNG bytes, compute `SHA-256`, and compare all three passes per frame.

- [ ] **Step 6: Run tests to verify all 5 scenes + negative control pass**

Run: `D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m unittest tests.test_check_seek -v`
Expected: PASS (Core + all 4 Opt-in Adapters pass `check_seek`; stateful control scene fails as expected).

- [ ] **Step 7: Commit Task 4**

```powershell
git add tools/check_seek.py tests/test_check_seek.py tests/fixtures/check_seek/
git commit -m "feat(verify): add tools.check_seek and verify seek determinism for kit core and all 4 adapters"
```

---

### Task 5: Update Skills, Create Antigravity `.agents/rules/*.md` Pointers & Sync

**Files:**
- Create: `.agents/rules/medical-release.md`
- Create: `.agents/rules/workflow.md`
- Modify: `core/skills/video-art-direction/SKILL.md`
- Modify: `core/skills/video-motion-engineering/SKILL.md`
- Modify: `style-lab/bakeoff/sync_instructions.py`

**Interfaces:**
- Produces: Synchronized physical copies in `.claude/skills/`, `.codex/skills/`, `.agents/skills/`, `skills/` (and `.gemini/skills/` only if verified in use), plus thin pointer files in `.agents/rules/*.md` with `trigger: always_on` and `@../../core/rules/*.md`.

- [ ] **Step 1: Create thin pointer files in `.agents/rules/`**

Write `.agents/rules/medical-release.md` and `.agents/rules/workflow.md` with exact frontmatter `trigger: always_on` and `@../../core/rules/<name>.md`.

- [ ] **Step 2: Update `core/skills/video-art-direction/SKILL.md` and `core/skills/video-motion-engineering/SKILL.md`**

Update both skills concisely (strictly `< 12,000` chars) to reference:
- 3-tier system (**Mandatory / Default / Free**) with Kit `v0.1 (candidate)`.
- Traceability IDs (`claimId`, `assetId`, `voiceCueId`).
- Mandatory CLI sequence: `tools.align_voice` → build with `edopi-motion-kit.js` (+ opt-in adapters only when needed) → `tools.lint_scene` → `tools.check_seek`.

- [ ] **Step 3: Verify `.gemini/skills/` usage and update `style-lab/bakeoff/sync_instructions.py`**

Check whether `.gemini/skills/` is actively read on this workstation; update `sync_instructions.py` to include `.agents/rules/*.md` in the `< 12,000`-char and pointer validation checks, and document `.agents/skills/` as canonical for Antigravity IDE.

- [ ] **Step 4: Run sync and verify exit code 0 + all M1 tests**

Run:
```powershell
python -B style-lab/bakeoff/sync_instructions.py
python -B -m unittest discover -s tests -v
```
Expected: `"overall_synced": true`, `"all_files_under_12000_chars": true`, exit code 0, and all unit tests PASS.

- [ ] **Step 5: Commit Task 5**

```powershell
git add .agents/rules/ core/skills/ style-lab/bakeoff/sync_instructions.py .claude/skills/ .codex/skills/ .agents/skills/ skills/
git commit -m "chore(sync): add Antigravity rules pointers and sync updated 3-tier video skills"
```

---

## Phase 3: Generalization Verification on `>= 6` Scene Types (Candidate → Approved Gate)

### Task 6: Build & Verify `>= 6` Diverse Scene Types + Cross-Agent & Blind Phone Ranking

**Files:**
- Create: `episodes/tai-kham/review/kit-v01-trials/S01-hook/index.html` (Type 1: Hook + Press Desk)
- Create: `episodes/tai-kham/review/kit-v01-trials/S02-evidence/index.html` (Type 2: Evidence / Patient Context)
- Create: `episodes/tai-kham/review/kit-v01-trials/S03-metric/index.html` (Type 3: Medical Metric `13 × 12 mm` fixed reveal)
- Create: `episodes/tai-kham/review/kit-v01-trials/S04-classification/index.html` (Type 4: `BI-RADS 4 → 4C` progression)
- Create: `episodes/tai-kham/review/kit-v01-trials/S08-timeline/index.html` (Type 5: Post-op Timeline)
- Create: `episodes/tai-kham/review/kit-v01-trials/S07-schematic-surgery/index.html` (Type 6: Neutral Schematic replacing surgical clip — 8 margin samples)
- Create: `episodes/tai-kham/review/kit-v01-trials/PROMOTION-REPORT.md` (Records zero-API-change check, Fresh Chat result, Antigravity IDE result, and Owner blind phone ranking table)

**Interfaces:**
- Consumes: `brand/components/edopi-motion-kit.js` (`v0.1 candidate`) unchanged, `tools.lint_scene`, `tools.check_seek`.
- Produces: Evidence bundle required by Spec §6.1 to promote Kit `v0.1` from `candidate` to `approved`.

- [ ] **Step 1: Build 4 scene types (`S01-hook`, `S03-metric`, `S04-classification`, `S07-schematic-surgery`) using neutral placeholders & Kit `v0.1` without modifying Kit API**

Ensure each scene has a distinct Free-tier layout (no cloned slides) and uses traceable `claimId`, `assetId`, `voiceCueId`.

- [ ] **Step 2: Run Fresh Chat test on Type 2 (`S02-evidence`) and Antigravity IDE independent test on Type 5 (`S08-timeline`)**

Provide ONLY `brand/` and the single-scene brief (no prior conversation history) to a fresh chat session and to an independent Antigravity IDE session. Record whether either required any Kit API change.

- [ ] **Step 3: Run `tools.lint_scene` and `tools.check_seek` across all 6 scenes**

Run:
```powershell
foreach ($s in @("S01-hook","S02-evidence","S03-metric","S04-classification","S07-schematic-surgery","S08-timeline")) {
  D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m tools.lint_scene --episode tai-kham --scene-dir "episodes/tai-kham/review/kit-v01-trials/$s"
  D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m tools.check_seek --scene-dir "episodes/tai-kham/review/kit-v01-trials/$s" --frames 0,30,60,90,120,149
}
```
Expected: All 6 scenes PASS both `lint_scene` and `check_seek` with zero Kit API modifications.

- [ ] **Step 4: Prepare blind phone comparison package & log Owner ranking in `PROMOTION-REPORT.md`**

Package `S03-metric` alongside historical `motion-s03-v5.mp4` with anonymized labels (`Sample A` / `Sample B`) for Owner phone review. Only propose changing `status: candidate` → `approved` in `brand/brand.json` after Owner records blind ranking pass.

- [ ] **Step 5: Commit Phase 3 trial records**

```powershell
git add episodes/tai-kham/review/kit-v01-trials/
git commit -m "test(brand): verify kit v0.1 generalization across 6 scene types and cross-agent trials"
```

---

## Phase 4: `tools.harvest_press` (Semi-Manual Press Evidence Harvester)

### Task 7: Semi-Manual `tools.harvest_press` with Playwright Probe, EXIF Strip & Restricted Manifest

**Files:**
- Create: `tools/harvest_press.py`
- Test: `tests/test_harvest_press.py`

**Interfaces:**
- Consumes: Article URL or locally saved HTML file (`--url` or `--html-file`), `--episode <id>`, `--id-prefix A_PRESS`.
- Produces:
  - Sanitized images named `<asset_id>.<ext>` in `episodes/<id>/source/press/images/` with 100% EXIF/GPS/XMP/IPTC stripped.
  - `episodes/<id>/source/press/article-meta.json` (headline, outlet, date, excerpt for `EDOPI.blocks.pressCard`).
  - `episodes/<id>/source/press/restricted-origin-manifest.json` (maps `asset_id` → original filename & full source URL; gitignored local-only).
  - `episodes/<id>/source/press/assets-draft.csv` (suggested rows for Owner review, all defaulting to `rights_status: uncleared`, `privacy_status: pending`; never overwrites `assets.csv` automatically).
  - Probe function: `probe_playwright() -> dict` returning `{"available": bool, "status": "AVAILABLE" | "PLAYWRIGHT_UNAVAILABLE", "detail": str}`.

- [ ] **Step 1: Write failing tests in `tests/test_harvest_press.py`**

Tests to include:
- `test_strip_exif_removes_all_metadata_and_renames_by_asset_id`: creates a temporary JPEG with fake EXIF/GPS tags named `patient-nguyen-van-a.jpg`, runs harvester, asserts output file is named `A_PRESS_01.jpg`, Pillow `getexif()` is empty, and original filename does NOT appear in `assets-draft.csv` or `article-meta.json`.
- `test_original_filename_stored_only_in_restricted_manifest`: asserts `patient-nguyen-van-a.jpg` appears only in `restricted-origin-manifest.json`.
- `test_default_rights_status_is_uncleared_and_privacy_pending`: parses `assets-draft.csv` and verifies `rights_status == "uncleared"` and `privacy_status == "pending"`.
- `test_playwright_probe_graceful_fallback_when_unavailable`: mocks missing Playwright and verifies status `PLAYWRIGHT_UNAVAILABLE`, zero crash, and `article-meta.json` + static images still extracted.
- `test_does_not_overwrite_official_assets_csv`: asserts episode's existing `assets.csv` SHA-256 is unchanged after running `harvest_press`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m unittest tests.test_harvest_press -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'tools.harvest_press'`).

- [ ] **Step 3: Implement `tools/harvest_press.py`**

Implement:
- `probe_playwright()` checking real import + Chromium launch capability.
- Local HTML / URL parser extracting headline, outlet, date, excerpts, and image candidates.
- Pillow pixel-copy EXIF stripper (`Image.new` / `putdata` or re-save without `exif`/`icc_profile`/`info`) renaming outputs strictly to `<id_prefix>_NN.<ext>`, recording `naturalWidth`, `naturalHeight`, and post-strip `sha256`.
- Semi-manual interactive/manifest output (`assets-draft.csv` + `restricted-origin-manifest.json`) without mutating official `assets.csv`.

- [ ] **Step 4: Run full test suite (all new tests + all 24 M1 tests)**

Run: `D:\VideoCreatorAI\.venv\Scripts\python.exe -B -m unittest discover -s tests -v`
Expected: PASS (100% of Phase 1–4 tests and all 24 M1 tests green).

- [ ] **Step 5: Commit Phase 4**

```powershell
git add tools/harvest_press.py tests/test_harvest_press.py
git commit -m "feat(press): add semi-manual tools.harvest_press with EXIF stripping, asset_id naming, and Playwright probe"
```
