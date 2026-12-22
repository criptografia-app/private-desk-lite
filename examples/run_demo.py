"""Run the bundled demo fixtures and print one line per decision.

    python examples/run_demo.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from private_desk_lite import Policy, evaluate  # noqa: E402

HERE = Path(__file__).resolve().parent


def main() -> int:
    policy = Policy.from_dict(
        json.loads((HERE / "policy.json").read_text(encoding="utf-8"))
    )
    proposals = json.loads(
        (HERE / "proposals.json").read_text(encoding="utf-8")
    )
    for proposal in proposals:
        decision = evaluate(policy, proposal)
        reasons = ",".join(decision.reasons) or "-"
        print(f"{decision.proposal_id}: {decision.status} ({reasons})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
