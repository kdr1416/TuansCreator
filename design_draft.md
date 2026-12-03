# VideoCreatorAI local workflow harness

**Author** kdr1416  
**Status** Technical design approved by the owner on 2026-11-20  
**Date** 2026-11-19

## Overview

VideoCreatorAI needs a local tool that lets an owner or coding agent reopen an episode and answer four questions from the same evidence: which revision is active, what has been approved, what action can proceed, and what is blocking it. Codex is the first host. A later Claude Code integration will read the same episode records.

Version 1 has two milestones. The first proves a read-only handoff across two fresh Codex chats using the existing follow-up episode. The second proves interactive final-render authorization and output verification with neutral test data. [Approved concept brief](concepts_brief.md)

## The Problem

Episode state currently spans scene data, claims and asset ledgers, audit notes, archived media and decisions made in chat. A new chat can mistake a historical prototype for the current version, infer that one approved scene cleared the whole episode, or use a draft recording as the official voice master. Older workflow instructions also describe a draft MP4 and QA rules that differ from the current case audit. These differences matter when deciding whether to inspect a script, build an official timeline, prepare a review artifact or render a final deliverable. [Workflow](WORKFLOW.md) · [Current case audit](review/KIEM-TOAN-WORKFLOW.md)

Final delivery adds a second risk. A revision label can stay the same while an effective input changes, and an engine can leave a file behind after failure. The owner needs to see exactly what a terminal confirmation authorizes and later verify that the delivered file matches the recorded execution.

## Goals

1. **Resume the same episode across chats.** Two fresh Codex chats looking at the same files should report the same active script, approval scope, trial status and action blockers. For the follow-up episode, both should recover script revision `VS-09-r1` and nine scenes, distinguish S03 v4/v5 history from the four pending trials, and find that no official WAV master has been approved. The archived Piper audio remains historical. [Scenes](review/scenes.json) · [Storyboard](review/STORYBOARD-TAI-KHAM.md) · [Piper archive](review/archive/piper/README.md)
2. **Explain readiness for the requested action.** Detect invalid or conflicting references in the existing scenes, claims and asset records. Report the affected action, the evidence and the missing prerequisite. An absent voice master closes the gate for official timing while script inspection remains available. When a preview or prototype is otherwise authorized, missing or mutable inputs produce warnings and may be replaced with permitted placeholders or fallbacks. Rights, privacy and scope still apply. [Claims](review/claims.csv) · [Assets](review/assets.csv) · [Current case audit](review/KIEM-TOAN-WORKFLOW.md)
3. **Keep decisions tied to what was reviewed.** The approval target includes the relevant inputs and scope. Replacing a WAV under the same name reopens timing and sync QA for the new output. An unrelated historical edit leaves those decisions applicable. Keep earlier decisions available with their original inputs and scope.
4. **Make the final export an explicit owner action.** After the required QA and, for this case, medical and legal review, the owner starts the final-render CLI in a terminal and confirms the exact attempt. The final render requires fixed effective inputs, including the reviewed script, WAV master, assets, fonts and local component libraries. If a required input remains missing or mutable, the command refuses to start and identifies the dependency.
5. **Recognize only a verified deliverable.** The output must match a successful harness execution, the correct render authorization and the recorded output hash. A file found without matching evidence stays unverified. A cancelled, failed or interrupted attempt preserves the earlier verified output. Neutral fixtures will test both successful execution and failure without using patient media. [Approved concept brief](concepts_brief.md)

## Non-Goals

- A general-purpose framework, hosted dashboard, scheduler or autonomous production runner.
- Operating-system or sandbox enforcement against direct engine invocation. Version 1 uses project guidance, the host's configured shell approval controls and local provenance checks. Local records have the trust limits of a shared writable workspace.
- Automated medical or legal judgment. The tool checks whether the relevant human decision exists and applies to the action.
- A finished Claude Code integration as a prerequisite for demonstrating the first Codex milestone.
- Production changes to the follow-up episode, voice generation or rendering as part of this design review.

## Technical Plan

This section proposes decisions for v1. The [concept brief](concepts_brief.md) supplies the agreed requirements. The technical choices below are ready for owner review.

### Architecture

Use a local CLI with three parts. An episode reader loads the existing records and resolves references. A policy checker evaluates a requested action and reports its evidence, warnings and blockers. A final-render path prepares the fixed inputs, asks for owner confirmation, runs the selected engine and records the outcome. Only the final-render path needs an engine process. Codex and, later, Claude Code use the same reader and checker through short project instructions.

```text
Episode files + decisions + trial records
                  |
           Action policy check
         /         |           \
    status       check      final render
                                |
                     fixed inputs + owner prompt
                                |
                      engine + output checks
                                |
                     recorded result -> verify
```

### Which records govern an action

| Fact | Proposed authority |
|---|---|
| Episode identity and active pointers | A small versioned episode record with a stable episode ID. Script revision `VS-09-r1`, scene `S03`, visual v4 and motion v5 stay distinct. |
| Script, scenes, claims and asset facts | Use the current script source and `scenes.json`, `claims.csv` and `assets.csv` in place. An explicit mapping registers the existing `review/` fixture. Scene records identify what a version uses. The asset ledger supplies the rights and privacy scope. |
| Action rules | A single versioned rule set for VideoCreatorAI, with explicitly adopted episode-specific requirements. For the current episode, the updated audit supplies the case rules for review, medical/legal gates and release. Older instructions remain evidence for the revisions they describe. |
| Decisions and observations | Separate records for human approvals, human trial observations and technical checks. Each references its episode, scope, relevant inputs and evidence. Archived or superseded evidence can explain history. The starting record for the case includes only the documented scope of the script choice and S03 baseline. |
| Final render outcomes | One execution record per attempt. The record links the confirmation, fixed input manifest, expected destination, engine, outcome and output digest. |

Initialize the first milestone with an explicit read-only mapping. A historical file, an unversioned note or a file inferred by its name cannot supply a current approval. When the ledger and a scoped decision disagree, report the conflicting references and hold the action that needs them. Missing or unsupported record versions also leave affected positive permissions unresolved. Keep metadata inspection available where the relevant files can still be read. Existing episode content stays readable if the harness is removed. [Current case audit](review/KIEM-TOAN-WORKFLOW.md) · [Episode data](review/scenes.json)

### Actions, warnings and blockers

| Action | Required evidence and behavior |
|---|---|
| `status` | Read-only view of current revision, scoped approvals, trials, unresolved conditions and final-output state. Distinguish S03's historical baseline approval, its observed count-up and the unrun trials. Name all known blockers with their evidence location. |
| `check` | Read-only decision for one action and scope. Report eligible, eligible with warnings, or blocked. Identify the affected scene, claim, asset or decision and the next action that would resolve each issue. Use stable diagnostic IDs so both hosts can interpret the same result. |
| Preview or prototype | Require authorization for the requested review scope. Warn if intended inputs are missing or mutable. Continue with permitted placeholders or fallbacks when needed. Rights and privacy apply to the media actually shown. A preview with a fallback reports that substitution explicitly. An unavailable engine entry point can still fail to start the preview and should be reported as an execution issue. |
| Official timing | Require the selected script and approved WAV master for the episode and variant. The archived Piper files are historical references. Script inspection and authorized silent work can still proceed while timing is blocked. |
| QA review artifact | Prefer browser or Studio review. If a review artifact itself needs encoding, use a separate explicit review authorization bound to that artifact's purpose and intended audience. This is a proposed permission path. Such an artifact carries review scope and cannot become a final deliverable without the final gates. |
| Final render | Require complete episode gates, including technical QA and the applicable medical and legal attestations, then lock all effective inputs and ask for a new owner confirmation of the exact attempt. |
| `verify` | Compare one requested output to the successful execution record, final authorization, input manifest, destination and current output hash. Report historical validity separately from current release eligibility. |

Uncleared patient media remains blocked for use. The asset ledger may point to a fallback, which must have a permitted role and scope of its own. Review artifacts and logs should reference evidence without embedding patient material. HyperFrames is the first engine to test. A recorded qualifying checklist failure opens consideration of Remotion. A missing input, unrun trial or incomplete report keeps engine selection pending. Keep an identifiable record of the three HyperFrames criteria and the evidence for each one. [Asset ledger](review/assets.csv) · [Four trials and engine rule](review/KIEM-TOAN-WORKFLOW.md#bốn-phép-thử)

### Scope of approvals

Give each approval an action/scope, a target, its reviewed inputs, reviewer role, time and evidence. Use file digests for actual media bytes and a defined set of relevant values for structured facts. Reordering a ledger or editing an unrelated historical note should have no effect on a decision. An unreadable record, a changed rule version with no compatibility rule, or a mismatch in a required input makes that decision inapplicable to the new target. Keep the original record for history.

| Change | Recheck for the new target |
|---|---|
| Approved script or claim changes | Story/claim review for affected material and downstream presentation, timing and QA that depend on it. |
| WAV bytes change under the same filename | Voice selection, official timing, synchronization QA and final package. |
| Scene crop, visible asset, font or motion changes | Affected visual/motion scope, associated asset rights where applicable, and the relevant QA. |
| Platform, audience or use rights change | Affected legal, privacy and asset decisions and final eligibility. |
| Output destination or output settings change | The final attempt and any approvals scoped to the changed setting. |

The design uses a short explicit dependency map for the supported actions. A single episode fingerprint is simpler to compute but would send unrelated work back for review. Separate full project copies would create competing editable records.

### Final render and output provenance

**Proposed approach: stage a fixed local copy for each final attempt.** Build a manifest of the material actually used by the renderer, including composition and generated files, reviewed script, WAV master, timing, assets, fonts, component dependencies, and engine/runtime and output configuration that affect the result. Record the toolchain identity used at launch. Resolve every effective resource to a fixed local source. For final rendering, do not use the mutable source tree as the engine's input, a live URL, or a dependency path whose contents the adapter cannot fix and identify. Copy and verify the required files into a private attempt directory with local references. Refuse to start if the adapter cannot establish and enforce that input contract. This is an execution constraint on the supported final path. It does not extend to other programs on the workstation.

The supported adapter must demonstrate which paths it consumes. For dynamic dependency loading that the adapter cannot account for, report the exact limitation and hold final rendering until the composition can be packaged. The S03 starting point shows why source-file lists alone are insufficient. It reads generated layout and image layers. [S03 composition](review/motion-s03/index.html) · [Asset preparation](review/motion-s03/prepare-assets.py)

1. **Prepare.** Validate the requested final action and acquire a per-episode lock among cooperating harness runs. Allocate a unique attempt and destination. Stage the inputs and verify that their digests match the applicable approvals. Keep patient-data handling within the permitted local scope.
2. **Confirm.** In the owner-run interactive terminal, show the episode, approved revisions, relevant decision references, scope, destination, existing output state and manifest identifier. Require an affirmative confirmation for that attempt. Decline, end-of-input and noninteractive invocation close the request. Recheck the manifest, applicable decisions and destination after the prompt. A changed approval or destination requires a fresh request.
3. **Run.** Create the execution record before launching the engine. The adapter reads the staged paths and writes a temporary output for this attempt. Reject concurrent final requests for the episode. If an earlier lock survives an interruption, verify that the recorded process is no longer active before allowing explicit recovery.
4. **Verify and publish.** Require a successful engine exit, output checks and a digest. Publish an attempt-specific file and commit its success record before advancing the current-deliverable pointer. Write a new record or pointer completely before replacing its prior version. On interruption between file creation and commit, the file remains unverified. Preserve the preceding verified deliverable if any step fails.
5. **Read back.** `verify` checks the exact recorded path and hashes the file on disk. `status` warns about outputs it finds without a matching record. If a candidate's bytes have not been checked in this invocation, report a recorded candidate awaiting verification. If verification shows an exact match for an older revision, report its historical validity separately from the current state.

Rechecking digests around a render of live files costs less disk space. It can miss a dependency changed and restored during execution. Staging costs one working copy of the effective inputs plus temporary output. Stream hashes where possible and retain only the current attempt's temporary data according to the eventual retention rules. Keep execution diagnostics to the attempt, failing step, exit outcome and evidence references.

The owner prompt and local provenance provide a workflow record. A user or agent controlling the same writable files can forge records, and a byte-identical replacement at the recorded destination yields the same hash. Project guidance and the host's configured shell approvals remain the intervention point for direct invocation outside the CLI. The design adds no operating-system or sandbox enforcement.

### Milestones and acceptance

| Milestone | Acceptance scenarios |
|---|---|
| **1. Read-only handoff** | Two fresh Codex chats independently recover the same `VS-09-r1` state, nine scenes, S03 historical decisions and count-up, four pending trials and missing master WAV. Inspecting the script remains eligible. Official timing is blocked. An authorized silent review with a permitted fallback reports a warning and remains eligible. An uncleared actual asset, a duplicate ID and conflicting decision evidence each produce a specific explanation. Existing source files are unchanged. |
| **2. Interactive final render and verification** | Use neutral fixtures and controlled engine outcomes. Confirm the positive path with fixed local inputs. Exercise user cancellation, noninteractive confirmation, input replacement during confirmation, unresolved dynamic resource, destination conflict, overlapping attempts, engine failure after writing data, output validation failure, interrupted commit, an untracked output and a replaced output. Verify preservation of the prior deliverable and correct historical/current distinction. |

Acceptance uses the real episode for read-only handoff and neutral fixtures for positive and negative execution outcomes. Production for the follow-up episode still requires its own decisions and permissions.
