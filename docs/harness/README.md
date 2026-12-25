# VideoCreatorAI harness

Milestone 1 runs locally with Python 3.12. From the project root, run:

```powershell
python -B -m videocreator_harness status --episode tai-kham
python -B -m videocreator_harness check --episode tai-kham --action official-timing
python -B -m videocreator_harness check --episode tai-kham --action prototype --scope s03-hyperframes-4s5
```

Use `--json` on either command for structured output. For media actually
selected for a review, pass `--asset ID` once for each item. An asset's fallback
is a separate choice that must itself be permitted. Exit 0 means the status
was read or the exact check is eligible, including eligible with warnings.
Exit 2 means an invalid request or a blocked check. The CLI does not start
previews, write episode data, generate voice or launch an engine.

The harness is advisory and cannot prevent a direct engine invocation.
The owner runs and confirms the exact final render in their terminal when
that command is available. Project guidance and configured agent-host shell
approvals support that control. Milestone 1 has no command that renders or
recognizes a final deliverable.

## Episode registration and style rules

The [current registration](../../harness/episodes/tai-kham.json) points to
the existing scene, claim, asset and evidence records. Voice and script
approvals use separate fingerprints. A historical approval or a trial result
has only its stated scope.

For new review authorization records, keep action, variant scope, script
revision, scene ID, digest of the reviewed scene fields, owner role, date
and a local evidence reference together. An edited scene requires a
matching decision even if the script revision label stays the same.

The registration points to `brand/STYLE.md`, `brand/tokens.json` and
`brand/components` (older ones say `rules/`, read as `brand/`). List each component file explicitly in `rules.files`.
A candidate has no approval fingerprint and produces a warning. An approved
rule carries its lowercase SHA-256 in `sha256` and the actions in `actions`
that depend on it. The CLI compares the observed digest and reports it.
Missing or mismatched approved files affect only their dependent actions.
The harness does not create, promote or interpret the style rules.

If a later WAV is formally approved, `voice_master` in the scenes file is
relative to that file. The registration's `voice_decision` uses a
workspace-relative path and records the same script revision, approved
status, digest and evidence. Archived Piper files cannot be the active master.


## Profiles

`episodes/<id>/episode.json` → `profile` (`explainer` when missing; `footage-edit`). `status` prints it; an unknown value is the blocker `invalid_profile`.

- `explainer`: `official-timing` checks `script_decision` and `voice_decision` (unchanged).
- `footage-edit`: `official-timing` checks `transcript_decision` and `edit_decision` instead of a voice master (see `core/profiles/footage-edit/PROFILE.md`); clips without consent evidence warn `consent_evidence_missing`.

## Task 0 authorization

On 2026-11-20 the owner instructed execution of Task 0 and Milestone 1 in
the project conversation. That instruction covers the technical
`s03-hyperframes-4s5` prototype with neutral placeholders. It grants no
patient-media, final-render or general production permission. The
[technical trial outcome](../../review/trials/s03-hyperframes-4s5.json) is
recorded separately from this authorization and from the audit's production trials.

## Fresh Codex handoff check

Open two independent Codex sessions without the original conversation.
In each, ask for a read-only handoff of episode `tai-kham`. Have each run the
three commands above with `--json` and explain the revision, scene count,
S03 historical finding, trial states, rule statuses, and why official timing
and the technical placeholder prototype differ. Compare the evidence and
the reasons, and record each session's duration. The handoff should execute
no engine command, and the selected episode inputs should have the same
digests before and after both sessions.
