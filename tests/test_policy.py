"""Stdlib unittest suite: python -m unittest discover -s tests -v"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from private_desk_lite import Policy, evaluate, evaluate_batch  # noqa: E402

POLICY = Policy.from_dict(
    json.loads((ROOT / "examples" / "policy.json").read_text(encoding="utf-8"))
)


def proposal(**overrides):
    base = {
        "id": "t1",
        "asset": "USDC",
        "amount": "100",
        "recipient": "treasury-ops-wallet",
        "daily_spent_so_far": "0",
        "simulation_done": True,
    }
    base.update(overrides)
    return base


class TestEvaluate(unittest.TestCase):
    def test_allow_small(self):
        decision = evaluate(POLICY, proposal())
        self.assertEqual(decision.status, "allow")
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.reasons, ())

    def test_recipient_case_insensitive(self):
        decision = evaluate(
            POLICY,
            proposal(recipient="0x000000000000000000000000000000000000DEAD"),
        )
        self.assertEqual(decision.status, "allow")

    def test_human_approval_threshold(self):
        decision = evaluate(POLICY, proposal(amount="250"))
        self.assertEqual(decision.status, "requires_human_approval")
        self.assertFalse(decision.allowed)

    def test_deny_unknown_recipient_and_asset(self):
        decision = evaluate(
            POLICY, proposal(asset="DOGE", recipient="nobody")
        )
        self.assertEqual(decision.status, "deny")
        self.assertIn("asset_not_allowlisted", decision.reasons)
        self.assertIn("recipient_not_allowlisted", decision.reasons)

    def test_deny_per_tx_and_daily_limits(self):
        self.assertIn(
            "per_tx_limit_exceeded",
            evaluate(POLICY, proposal(amount="501")).reasons,
        )
        self.assertIn(
            "daily_limit_exceeded",
            evaluate(
                POLICY, proposal(daily_spent_so_far="1450")
            ).reasons,
        )

    def test_fail_closed_missing_fields(self):
        for bad in (
            {},
            proposal(amount=None),
            proposal(amount="-5"),
            proposal(amount="not-a-number"),
            proposal(simulation_done=False),
            {k: v for k, v in proposal().items()
             if k != "daily_spent_so_far"},
            "not-a-dict",
            None,
        ):
            self.assertEqual(evaluate(POLICY, bad).status, "deny", bad)

    def test_fail_closed_unconfigured_limits(self):
        policy = Policy.from_dict(
            {
                "allowed_recipients": ["treasury-ops-wallet"],
                "allowed_assets": ["USDC"],
                "require_simulation": False,
            }
        )
        decision = evaluate(policy, proposal())
        self.assertEqual(decision.status, "deny")
        self.assertIn("per_tx_limit_not_configured", decision.reasons)
        self.assertIn("daily_limit_not_configured", decision.reasons)

    def test_no_threshold_means_always_human(self):
        policy = Policy.from_dict(
            {
                "allowed_recipients": ["treasury-ops-wallet"],
                "allowed_assets": ["USDC"],
                "per_tx_limits": {"USDC": "500"},
                "daily_limits": {"USDC": "1500"},
                "require_simulation": True,
            }
        )
        self.assertEqual(
            evaluate(policy, proposal()).status,
            "requires_human_approval",
        )

    def test_secret_material_refused_and_not_echoed(self):
        decision = evaluate(
            POLICY, proposal(private_key="SHOULD-NEVER-APPEAR")
        )
        self.assertEqual(decision.status, "deny")
        self.assertIn("sensitive_material_refused", decision.reasons)
        self.assertNotIn(
            "SHOULD-NEVER-APPEAR", json.dumps(decision.to_dict())
        )

    def test_secret_field_variants_and_nesting_refused(self):
        for extra in (
            {"privateKey": "SHOULD-NEVER-APPEAR"},
            {"Private-Key": "SHOULD-NEVER-APPEAR"},
            {"SEED_PHRASE": "SHOULD-NEVER-APPEAR"},
            {"meta": {"mnemonic": "SHOULD-NEVER-APPEAR"}},
            {"signers": [{"name": "a", "xprv": "SHOULD-NEVER-APPEAR"}]},
        ):
            decision = evaluate(POLICY, proposal(**extra))
            self.assertEqual(decision.status, "deny", extra)
            self.assertIn("sensitive_material_refused", decision.reasons)
            self.assertNotIn("SHOULD-NEVER-APPEAR", json.dumps(decision.to_dict()))

    def test_batch_counts_earlier_proposals_against_daily_limit(self):
        # daily USDC limit 1500, per-tx 500, human threshold 250
        batch = [proposal(id=f"p{i}", amount="200") for i in range(10)]
        statuses = [d.status for d in evaluate_batch(POLICY, batch)]
        self.assertEqual(statuses.count("allow"), 7)  # 7 x 200 = 1400 <= 1500
        self.assertTrue(all(s == "deny" for s in statuses[7:]))
        # a denied proposal does not use up the allowance
        mixed = [proposal(id="big", amount="5000"), proposal(id="ok", amount="200")]
        self.assertEqual([d.status for d in evaluate_batch(POLICY, mixed)], ["deny", "allow"])

    def test_malformed_policy_allows_nothing(self):
        self.assertEqual(
            evaluate(Policy.from_dict("junk"), proposal()).status, "deny"
        )

    def test_decision_json_shape(self):
        payload = evaluate(POLICY, proposal()).to_dict()
        self.assertEqual(
            set(payload),
            {"proposal_id", "status", "allowed", "reasons", "checks"},
        )
        json.dumps(payload)  # must be JSON-serializable


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "private_desk_lite", *args],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )

    def test_cli_allow_exit_0(self):
        result = self.run_cli(
            "--policy", "examples/policy.json",
            "--proposal", "examples/proposal-allow.json",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "allow")

    def test_cli_batch_exit_1_on_any_deny(self):
        result = self.run_cli(
            "--policy", "examples/policy.json",
            "--proposals", "examples/proposals.json",
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        statuses = [d["status"] for d in json.loads(result.stdout)]
        self.assertEqual(
            statuses,
            ["allow", "requires_human_approval", "deny", "deny", "deny"],
        )


if __name__ == "__main__":
    unittest.main()
