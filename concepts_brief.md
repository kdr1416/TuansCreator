# VideoCreatorAI local workflow harness

**Author** kdr1416  
**Status** Six-lens Goldfish review complete. The owner accepted the three blockers and two v1 milestones, and set the input policy for preview, prototype and final render. Details below marked as proposals remain for formal design.

## Overview

VideoCreatorAI needs to recover an episode's working state across chats, identify the exact materials and decisions in force, and explain whether a requested action can proceed. The first host is Codex. Claude Code will later read the same episode records. The feature serves this video workflow on a local workstation.

The owner chose three controls for final rendering. Project instructions route agents through the harness CLI. Configured host shell approvals let the owner intervene when an agent attempts to invoke an engine directly. After execution, the harness uses records to distinguish a deliverable from a video merely found on disk. The owner initiates the final render command and confirms in an interactive terminal. OS-level or sandbox-level enforcement is outside v1.

[Owner-confirmed working hypothesis](docs/harness/EGM-WORKING-HYPOTHESIS.md) · [Feature brief](docs/harness/FEATURE-BRIEF.md)

## Analysis

The findings below combine six independent Goldfish reviews. The reviewers covered architecture and risk, existing files and diagnostics, scope and reuse, CLI comprehension, migration and failure recovery, and document structure.

### 1. Blocker — Final render confirmation must cover the inputs the renderer actually reads

A revision label does not change when someone replaces a WAV, font, or generated asset without renaming it. The renderer can also read derived files absent from the story and scene ledgers. The S03 composition already reads a generated layout and image layers. Approving `VS-09-r1` alone therefore cannot establish that a given render used reviewed media and settings. [S03 composition](review/motion-s03/index.html) · [S03 asset preparation](review/motion-s03/prepare-assets.py)

**Owner decision on input policy.**

| Action | Input policy | Result |
|---|---|---|
| Preview or prototype | Warn about missing or mutable inputs. Allow work to continue with placeholders or fallbacks when needed. Keep the applicable authorization, asset rights and privacy checks. | Review artifact that can be iterated. Warnings about input availability or mutability alone do not block the action. |
| Final render | Require a fixed set of all effective inputs for this attempt, including the reviewed script, WAV master, assets, fonts and local component libraries used by the engine. Refuse to start if any effective input is missing or can still change during rendering. | Final delivery candidate, subject to terminal confirmation and successful output verification. |

**Proposed design direction.** Bind each decision to the smallest set of inputs relevant to its scope. For final export, record the fixed effective inputs in a manifest with the timing, engine, destination, output settings, use scope and approval references. Include composition and configuration that affect rendering. Before the prompt, display the episode, reviewed revision, applicable evidence, destination and whether it exists. On affirmative confirmation, verify that the inputs and destination still match. Report the specific dependency if the fixed input set is incomplete. Choose how to build the fixed set in the design phase.

A changed WAV reopens timing and synchronization QA. A new crop reopens the affected visual and QA checks. Unrelated history edits should not invalidate either. Keep the previous decision with its original scope.

### 2. Blocker — Establish which records and rules govern each action

The current episode audit describes QA from a runnable review and a separate export authorization. Older workflow prose and the Motion Engineering skill describe a draft MP4 and older QA criteria. A checker that merges all of this can either block review on its own prerequisite or permit a render at the wrong step. `VS-09-r1` also names the script revision, while the episode and its scene and prototype variants need separate identities. [Current audit](review/KIEM-TOAN-WORKFLOW.md) · [Workflow](WORKFLOW.md) · [Motion Engineering skill](skills/video-motion-engineering/SKILL.md)

**Proposed design direction.** Declare one authoritative source for each kind of fact. Keep scenes, claims and assets in the current JSON and CSV files. Add a small versioned record for decisions, evidence and trial results where structured data is missing. Document which adopted rules apply per action and episode. Treat archived or superseded documents as referenced evidence. Use one explicit mapping for the current files under `review/` rather than moving them or inferring approvals from prose. If required evidence is missing, stale, contradictory or unreadable, keep the affected action closed and explain why.

Evaluate requests by action. Reviewing a script, making an authorized silent prototype, building the official timeline, preparing a review artifact, rendering the final deliverable and verifying an output have different prerequisites. Use the five workflow stages for progress display. For preview and prototype, keep input warnings separate from any blocker on authorization, asset rights or privacy. The owner has selected interactive CLI confirmation for the final render. The exact permission path for a review artifact that would itself require encoding remains a design decision. The current episode can use browser or Studio review before a final export.

### 3. Blocker — A written file is not a completed render

An engine can leave a file after failure or interruption. A second attempt can interfere with the first. A prior output may be valid for its own inputs while a newer revision remains undelivered. A byte-identical copy at the recorded path produces the same hash. Local provenance verifies the relationship between the on-disk bytes and local records. It cannot establish the physical history of identical bytes, authenticate a person through a terminal prompt, or resist deliberate record forgery by someone controlling the same account and files.

**Proposed design direction.** Use one active final attempt per episode, a unique attempt ID and separate temporary output. Record the attempt and the scoped confirmation. Recognize an output after the process succeeds, technical output checks pass, the hash is computed, and the success record is committed. The decision, manifest, attempt, engine, destination and digest must agree. A cancelled, failed or uncommitted attempt must preserve the earlier verified output. Prompt again for a retry. Decide interruption and file/record publication order during formal design.

### 4. Major — Readers need explanations, not a single status flag

Keep these facts independently visible: S03 v4/v5 historical approval, the observed count-up in v5, the pending phone trial, and whether a deliverable is verified. Define outcomes for missing or conflicting inputs, stale approval, user cancellation, failed engine or failed output check, interrupted attempt, and mismatched output. A blocker should identify the action, relevant file or ID, evidence and who can resolve it. Keep metadata inspection available where possible. Routine output should refer to sensitive evidence by location, without embedding patient media.

For the HyperFrames checklist, document variant, inputs, engine, device, criterion and evidence. A trial that has not run, or a blocked trial with missing inputs, does not count as a qualifying checklist failure. Only a documented qualifying failure opens consideration of Remotion. The exact classification of launch and setup errors belongs in the design. [Four trial definitions](review/KIEM-TOAN-WORKFLOW.md#bốn-phép-thử)

## Goals vs. Non-Goals

**In scope**

- Recover the same episode state and action explanations from two fresh Codex chats.
- Check the existing ledgers and distinguish current decisions, historical evidence, trial results and administrative review.
- Support iterative preview and prototype with warnings and permitted substitutions for missing or mutable inputs.
- Support an owner-run final render flow that binds terminal confirmation and the completed output record to the reviewed inputs.
- Make the episode data and rule interface usable by a later Claude Code integration. Verify the host's own approval behavior when that integration is added.

**Out of scope**

- A general framework for unrelated projects, a dashboard service, a database server or distributed tracing.
- Scheduling and autonomous production, hard OS or sandbox enforcement, and guarantees against a person or agent that can forge both local files and local records.
- Deducing legal or medical approval, authorizing patient asset use, or promoting old trial results as current. The harness checks the presence, scope and applicability of the recorded evidence.

## Alternatives Weighed

| Alternative | Trade-off | Proposed choice for v1 |
|---|---|---|
| Guidance and a handoff document only | Lowest implementation cost. Manual checking can miss broken references and stale decisions. | Reuse guidance and existing files. Add a deterministic local checker. |
| Build execution and handoff together | Gives an end-to-end demo earlier. Entangles data migration with engine behavior and permission errors. | Deliver a read-only handoff milestone first. Add interactive execution and provenance as the second v1 milestone. |
| Whole-episode fingerprint vs. scoped fingerprints | A single hash is simple but reopens unrelated approvals. Scope mapping needs explicit rules. | Use small explicit dependency sets for decisions and the complete effective-input set for final export. |
| Require fixed inputs for every run vs. final render only | Requiring a fixed set during iteration creates friction while scenes, media and components are still taking shape. | The owner chose warnings and substitutions for preview/prototype and a mandatory fixed set for final render. |
| Save a grant for later vs. confirm in the command that renders | A saved grant reduces repetitive prompts but can be replayed against changed inputs if the binding is wrong. | Same-command confirmation with a fresh prompt for a retry. The owner has selected interactive CLI confirmation. |
| Mirror all episode fields into new state vs. reference existing ledgers | A mirror can simplify reads but creates multiple editable records for the same fact. | Extend the existing file-backed workflow with only the missing records. |

## Key Decisions & Staging for Next Steps

**Milestone 1 — Read-only handoff on the existing episode.** Use the follow-up episode and script `VS-09-r1` in two fresh chats. Both must find nine scenes, the S03 historical scope, the historical count-up finding, pending new trials and missing platform, audience, approved master WAV and final reviews. Inspecting the script stays available. Making an official timeline stays blocked. With an explicitly authorized silent prototype and a permitted placeholder, the handoff reports missing or mutable inputs as warnings and reports the action as eligible if its other conditions are met. The Piper archive cannot satisfy the master WAV requirement. Missing, duplicate or conflicting evidence should identify the affected action without changing the source files. [Scenes](review/scenes.json) · [Claims](review/claims.csv) · [Assets](review/assets.csv) · [Piper archive](review/archive/piper/README.md)

**Milestone 2 — Render and verification with neutral test data.** Show that a missing or mutable dependency produces a warning for an authorized preview or prototype with a permitted substitution, and blocks final render while the required effective input remains unfixed. Use controlled engine outcomes to exercise cancellation, noninteractive invocation, same-name input changes, output written before failure, interruption before success is recorded, simultaneous requests and file replacement. Include a successful recorded final attempt with fixed inputs. Verify that `status` and `verify` distinguish old valid output, current verified output and untracked or incomplete output. The existing episode remains the handoff fixture while its production prerequisites are open.

Keep the two milestones local. Measure the current fresh-chat handoff effort before claiming time saved. Design should cover hash cost for large media, storage for temporary inputs and outputs, and a rollback path that leaves the existing episode files readable. Implementation effort and schedule remain open pending the exact dependency inventory and execution design.

**Owner decisions already made.** VideoCreatorAI only. Codex first and Claude Code later. Two v1 milestones. Owner terminal confirmation for final export. Three control layers and no hard OS/sandbox enforcement in v1. Preview and prototype warn on missing or mutable inputs and permit placeholders or fallbacks. Final render requires the full fixed effective input set.

**For formal design.** Define the authority map, exact dependencies and invalidation rules, how to build and verify the fixed final input set, the permission path for review artifacts, and how a completed final run becomes the current deliverable.
