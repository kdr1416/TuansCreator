# VideoCreatorAI harness working hypothesis

**Author** kdr1416  
**Status** Initial analysis for clarification. Goldfish review is pending.

## First issue to resolve

The project owner selected a CLI command with an interactive confirmation in their terminal as the action that grants render permission. A name or role written in a project file records an asserted decision. If the agent can write that file, the record alone cannot establish who authorized rendering.

The proposed CLI flow is to validate the selected episode and exact output revision, display the output and approval scope, and wait for the owner to confirm in the terminal. Cancelling or supplying no confirmation leaves the request closed. For the normal render path, prefer confirmation inside the same owner-run command that starts the render, so an earlier answer cannot silently authorize a different output.

## Agreed control boundary for v1

The owner chose three layers.

1. Project instructions in `AGENTS.md` and later `CLAUDE.md` direct agents to send all final renders through the harness CLI.
2. The user relies on the agent host's configured shell approval controls to intervene when an agent tries to invoke an engine directly. This includes Codex shell approvals and the planned Claude Code `deny` and `ask` rules. Coverage depends on the active host and configuration.
3. The harness checks output provenance. `status` and `verify` distinguish a file found on disk from a valid deliverable. Recognition requires a successful harness execution record, a matching `scope: render` decision for the exact approved inputs, and an output hash that matches the file on disk. A file with missing or mismatched evidence stays unverified, and the report explains why.

Hard enforcement at the operating-system or sandbox layer is outside v1. Revisit that boundary if an unattended runner is introduced. Terminal interaction and local provenance are workflow controls. Their ability to authenticate a human or resist forged records is limited when an agent controls the same account, terminal, or files.

## Working hypothesis

Start with a local handoff tool for VideoCreatorAI. It reads the existing episode files, reports which version is active, identifies the evidence behind each decision, and explains which specific action can proceed. Prove that behavior across two Codex chats on VS-09-r1. The same episode files should be usable by Claude Code when that integration is added.

The first test is a return to the existing episode after changing chats. The report should identify the nine-part script, the approved S03 baseline, the pending trials, and missing prerequisites. The existing S03 count-up finding belongs to the historical baseline. It should never appear as a result for a future prototype. [Feature brief](FEATURE-BRIEF.md) · [Episode audit](../../review/KIEM-TOAN-WORKFLOW.md) · [Episode scenes](../../review/scenes.json)

## Other weaknesses to test

| Scenario | What the design must explain |
|---|---|
| The bytes change under the same revision label | Identify what was actually reviewed. Define which downstream decisions become stale and how the earlier decision remains visible. A single fingerprint for the whole episode is simple but can reopen unrelated approvals. |
| An action has different prerequisites from its stage | A missing approved WAV blocks an official timeline. It should not by itself block inspection of the script or an explicitly authorized silent prototype. Report eligibility for the requested action, with separate reasons when several conditions fail. |
| Two records describe the same gate differently | Name the source with authority for the current decision. Show ambiguous or missing records as unresolved. Importing historical notes should preserve their original scope. |
| A human test is represented by a file or flag | Make clear what was verified mechanically and what was observed by a reviewer. A file existing on disk does not establish legibility on a phone or medical approval. |
| An engine command runs outside the harness | The file remains unverified unless its provenance matches a valid execution. Verify that a manually created, copied, or replaced output is handled correctly and that the report tells the owner what is missing. |
| A render fails between writing a video and recording its success | An interrupted or failed execution cannot produce a valid deliverable. Decide how to distinguish failed or incomplete work from an output written entirely outside the harness. |
| Both the agent and owner can edit local evidence | Explain what v1 detects under normal use and what deliberate record forgery could bypass. Keep the product's claims aligned with that boundary. |

## Minimum outcome worth building

A new Codex chat can recover the right context for VS-09-r1 and explain why a concrete request can or cannot proceed. An owner can inspect the basis of that answer and explicitly confirm rendering in a terminal. A change to an approved input makes the relevant decision stale for the new output. A file without matching provenance does not count as a valid deliverable.
