# Task 0 and Milestone 1 verification

## Task 0 — S03 technical prototype

HyperFrames 0.9.61 rendered a silent 4.500-second, 1080×1920 prototype at
30 fps with 135 frames and three neutral placeholders. The existing
approved S03 v4/v5 files matched their original hashes. The [trial record](../../review/trials/s03-hyperframes-4s5.json)
links the encode, contact sheet and repeated-seek evidence. All four
technical criteria passed. The safe-zone and first-frame warnings remain
recorded for later review. This result applies only to the technical spike.

The default shell sandbox prevented headless Chrome from starting. The
local check, render and seek verification completed after approved
escalation. No patient media, voice or final render was used.

## M1 — Read-only checker and handoff

Run `python -m unittest discover -s tests -v` from the project root.
The final suite passed **24 tests**. The episode parser and CLI tests
started red. A fresh code review identified scope and evidence cases,
which were fixed and covered in the final suite.

Two independent `codex exec --ephemeral --sandbox read-only` sessions
started with no prior conversation. Each read the handoff guide and ran
the three documented CLI checks with JSON output. The first sandboxed
app-server launch was denied. The accepted results below come from the
approved retry on unchanged files.

| Codex session ID | Wall time | Status, timing, prototype child exits |
|---|---:|---|
| `01a1f758-e6c6-71d1-93b6-91dba9aef1dd` | 49.03 s | 0, 2, 0 |
| `01a1f758-e6d1-7b31-b5c0-565f70a089f1` | 40.7 s | 0, 2, 0 |

Both reported `VS-09-r1`, nine scenes, S03 v4/v5 historical approval and
the v5 count-up observation. Both reported four unrun audit trials and the
separate technical spike as passing. `STYLE.md` and `tokens.json` are
missing candidates with no approval fingerprint. The official timing
check was blocked by `voice_master_missing`. The exact placeholder
prototype scope remained eligible with warnings. No engine command ran
during the handoff. The source records, registration, trial record, CLI
source and handoff guidance matched their before/after hashes.

M1 ran in place because the local Git repository had no initial commit.
No files were staged or committed. M2 remains deferred because the
tokens/components v0.1 condition is open.
