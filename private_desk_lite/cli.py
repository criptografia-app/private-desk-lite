"""CLI: evaluate proposal JSON file(s) against a policy JSON file.

Usage:
    python -m private_desk_lite --policy examples/policy.json \
        --proposal examples/proposal-allow.json
    python -m private_desk_lite --policy examples/policy.json \
        --proposals examples/proposals.json

Exit codes: 0 = allow (all, in batch mode), 2 = at least one proposal
requires human approval and none denied, 1 = at least one denial or a
usage/IO error. Decisions are printed as JSON; nothing is signed or sent.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .policy import Policy, evaluate, evaluate_batch


def _load_json(path: str) -> object:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="private-desk-lite",
        description="Fail-closed policy check for a proposed agent "
        "transaction (beta/demo; no signing, no keys, no custody).",
    )
    parser.add_argument("--policy", required=True, help="policy JSON file")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--proposal", help="single proposal JSON object file")
    group.add_argument("--proposals", help="JSON file with a list of proposals")
    args = parser.parse_args(argv)

    try:
        policy = Policy.from_dict(_load_json(args.policy))
        raw = _load_json(args.proposal or args.proposals)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot load input JSON: {exc}", file=sys.stderr)
        return 1

    if args.proposals:
        if not isinstance(raw, list):
            print("error: --proposals file must contain a JSON list",
                  file=sys.stderr)
            return 1
        decisions = evaluate_batch(policy, raw)
        print(json.dumps([d.to_dict() for d in decisions], indent=2))
    else:
        decisions = [evaluate(policy, raw)]
        print(json.dumps(decisions[0].to_dict(), indent=2))

    if any(d.status == "deny" for d in decisions):
        return 1
    if any(d.status == "requires_human_approval" for d in decisions):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
