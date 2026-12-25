"""Read-only command-line entry point."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .episode import ADVISORY_EVIDENCE_CODES, load_episode
from .policy import ACTIONS, evaluate


def _parser():
    parser = argparse.ArgumentParser(description="Inspect VideoCreatorAI workflow state without running an engine.")
    commands = parser.add_subparsers(dest="command", required=True)
    status = commands.add_parser("status", help="Report the current episode and its gates.")
    check = commands.add_parser("check", help="Check eligibility for a specific action.")
    for command in (status, check):
        command.add_argument("--episode", required=True)
        command.add_argument("--json", action="store_true", help="Print structured output.")
    check.add_argument("--action", required=True, choices=ACTIONS)
    check.add_argument("--scope", help="The exact approved variant or usage scope.")
    check.add_argument("--asset", action="append", default=[], help="Select actual media by ledger ID, repeat as needed.")
    return parser


def _status(episode):
    return {
        "episode": episode.id,
        "profile": episode.profile,
        "registration": episode.registration,
        "sources": episode.sources,
        "revision": episode.edit.get("revision") or episode.data.get("script_revision"),
        "scene_count": len(episode.scenes),
        "distribution_platform": episode.data.get("distribution_platform"),
        "audience": episode.data.get("audience"),
        "voice_master": episode.data.get("voice_master"),
        "history": episode.history,
        "trials": episode.trials,
        "trial_evidence": episode.trial_evidence,
        "technical_spike": episode.technical_spike,
        "recorded_authorizations": episode.authorizations,
        "component_root": episode.component_root,
        "rules": [asdict(rule) for rule in episode.rules],
        "diagnostics": [asdict(diagnostic) for diagnostic in episode.diagnostics],
        "official_timing": asdict(evaluate(episode, "official-timing", None)),
        "final_render": asdict(evaluate(episode, "final-render", None)),
        "final_execution_available": False,
    }


def _show_diagnostics(result):
    for label in ("blockers", "warnings"):
        for item in result.get(label, ()):
            print(f"{label[:-1]} {item['code']}: {item['detail']} [{item['source']}]")


def _show_status(status):
    print(f"Episode {status['episode']} · {status['revision'] or 'unknown revision'} · {status['scene_count']} scenes")
    print(f"Platform: {status['distribution_platform'] or 'pending'} · Audience: {status['audience'] or 'pending'}")
    for entry in status["history"]:
        print(f"{entry.get('kind')}: {entry.get('detail')} [{entry.get('evidence')}]")
    for name, outcome in status["trials"].items():
        source = status["trial_evidence"].get(name, status["registration"])
        print(f"Trial {name}: {outcome} [{source}]")
    if spike := status["technical_spike"]:
        print(f"S03 technical spike: {spike['result']} [{spike['evidence']}]")
    for approval in status["recorded_authorizations"]:
        print(f"Recorded {approval.get('action')} / {approval.get('scope')}: {approval.get('status')} [{approval.get('evidence')}]")
    for rule in status["rules"]:
        digest = f" · {rule['fingerprint']}" if rule["fingerprint"] else ""
        print(f"Rule {rule['path']}: {rule['status']} · {rule['finding']}{digest}")
    print(f"Component directory: {status['component_root'] or 'unregistered'}")
    for gate in ("official_timing", "final_render"):
        print(f"{gate}: {status[gate]['eligibility']}")
        _show_diagnostics({"blockers": status[gate]["blockers"]})
    for issue in status["diagnostics"]:
        print(f"data {issue['code']}: {issue['detail']} [{issue['source']}]")


def main(argv=None):
    args = _parser().parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    episode = load_episode(Path.cwd(), args.episode)
    if args.command == "status":
        result = _status(episode)
        if not args.json:
            _show_status(result)
        exit_code = 2 if any(item.code not in ADVISORY_EVIDENCE_CODES for item in episode.diagnostics) else 0
    else:
        checked = evaluate(episode, args.action, args.scope, asset_ids=tuple(args.asset))
        result = {"episode": args.episode, "action": args.action, "scope": args.scope,
                  "asset_ids": args.asset, **asdict(checked)}
        if not args.json:
            print(f"{args.episode} / {args.action} / {args.scope or 'episode'}: {checked.eligibility}")
            if args.asset:
                print(f"Selected assets: {', '.join(args.asset)}")
            _show_diagnostics(result)
        exit_code = 2 if checked.eligibility == "blocked" else 0
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
