"""Fail-closed policy checks for *proposed* agent transactions.

Beta/demo SDK by CRIPTOGRAFIA. This module only evaluates a proposal
against a policy and returns a decision. It never signs anything, never
handles private keys / seed phrases, and provides no custody.

Design rule: fail closed. Missing, malformed, or unconfigured input is a
denial, never an implicit allow.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

# Field names that must never appear anywhere in a proposal, at any depth.
# Names are compared after normalisation (lower case, no "_", "-", " " or
# "."), so privateKey, private-key and PRIVATE_KEY all match. If one appears,
# the proposal is refused outright and the value is never echoed back.
SENSITIVE_FIELDS = frozenset(
    {
        "privatekey",
        "privkey",
        "seed",
        "seedphrase",
        "mnemonic",
        "mnemonicphrase",
        "secret",
        "secretkey",
        "keystore",
        "password",
        "passphrase",
        "xprv",
        "wif",
        "signingkey",
    }
)


def _normalise_key(key: Any) -> str:
    return "".join(ch for ch in str(key).lower() if ch.isalnum())


def _sensitive_paths(value: Any, path: str = "", depth: int = 0) -> list[str]:
    """Return the dotted paths (names only, never values) of sensitive keys."""
    found: list[str] = []
    if depth > 32:  # pathological nesting: treat as sensitive, fail closed
        return [path or "<root>"]
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else str(key)
            if _normalise_key(key) in SENSITIVE_FIELDS:
                found.append(child_path)
            found.extend(_sensitive_paths(child, child_path, depth + 1))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(_sensitive_paths(child, f"{path}[{index}]", depth + 1))
    return found


def _to_decimal(value: Any) -> Decimal | None:
    """Parse a finite Decimal from int/float/str, else return None."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None


def _decimal_map(raw: Any) -> dict[str, Decimal]:
    """Parse an {asset: amount} mapping; invalid entries are dropped.

    Dropping (rather than guessing) is the fail-closed choice: an asset
    with no valid configured limit will be denied at evaluation time.
    """
    result: dict[str, Decimal] = {}
    if isinstance(raw, dict):
        for asset, amount in raw.items():
            parsed = _to_decimal(amount)
            if parsed is not None and parsed >= 0:
                result[str(asset).strip().upper()] = parsed
    return result


@dataclass(frozen=True)
class Policy:
    """A multisig/agent-desk policy. Build via :meth:`from_dict`."""

    allowed_recipients: frozenset[str] = frozenset()
    allowed_assets: frozenset[str] = frozenset()
    per_tx_limits: dict[str, Decimal] = field(default_factory=dict)
    daily_limits: dict[str, Decimal] = field(default_factory=dict)
    human_approval_thresholds: dict[str, Decimal] = field(default_factory=dict)
    require_simulation: bool = True

    @classmethod
    def from_dict(cls, raw: Any) -> "Policy":
        if not isinstance(raw, dict):
            # An unusable policy allows nothing.
            return cls()
        recipients = raw.get("allowed_recipients")
        assets = raw.get("allowed_assets")
        return cls(
            allowed_recipients=frozenset(
                str(r).strip().lower()
                for r in recipients
                if isinstance(r, str) and r.strip()
            )
            if isinstance(recipients, list)
            else frozenset(),
            allowed_assets=frozenset(
                str(a).strip().upper()
                for a in assets
                if isinstance(a, str) and a.strip()
            )
            if isinstance(assets, list)
            else frozenset(),
            per_tx_limits=_decimal_map(raw.get("per_tx_limits")),
            daily_limits=_decimal_map(raw.get("daily_limits")),
            human_approval_thresholds=_decimal_map(
                raw.get("human_approval_thresholds")
            ),
            # Simulation is required unless the policy explicitly opts out
            # with a literal JSON false.
            require_simulation=raw.get("require_simulation") is not False,
        )


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "detail": self.detail}


@dataclass(frozen=True)
class Decision:
    """status: "allow" | "deny" | "requires_human_approval"."""

    status: str
    reasons: tuple[str, ...]
    checks: tuple[Check, ...]
    proposal_id: str | None = None

    @property
    def allowed(self) -> bool:
        return self.status == "allow"

    def to_dict(self) -> dict[str, Any]:
        return {
            "proposal_id": self.proposal_id,
            "status": self.status,
            "allowed": self.allowed,
            "reasons": list(self.reasons),
            "checks": [check.to_dict() for check in self.checks],
        }


def evaluate(policy: Policy, proposal: Any) -> Decision:
    """Evaluate one proposal dict against ``policy``. Fail closed."""
    checks: list[Check] = []
    reasons: list[str] = []

    def record(name: str, passed: bool, detail: str, reason: str) -> bool:
        checks.append(Check(name, passed, detail))
        if not passed:
            reasons.append(reason)
        return passed

    if not isinstance(proposal, dict):
        return Decision(
            "deny",
            ("malformed_proposal",),
            (Check("proposal_shape", False, "proposal must be a JSON object"),),
        )

    proposal_id = proposal.get("id")
    proposal_id = proposal_id if isinstance(proposal_id, str) else None

    # 0. Refuse secret material outright; never echo its value.
    leaked = sorted(_sensitive_paths(proposal))
    if leaked:
        return Decision(
            "deny",
            ("sensitive_material_refused",),
            (
                Check(
                    "no_secret_material",
                    False,
                    "proposal contained forbidden field(s): "
                    + ", ".join(leaked)
                    + "; this tool never handles keys or seeds",
                ),
            ),
            proposal_id,
        )
    record(
        "no_secret_material", True, "no key/seed fields present", ""
    )

    # 1. Asset allowlist.
    raw_asset = proposal.get("asset")
    asset = raw_asset.strip().upper() if isinstance(raw_asset, str) else ""
    asset_ok = record(
        "asset_allowlist",
        bool(asset) and asset in policy.allowed_assets,
        f"asset {asset or '<missing>'!r} "
        + ("is allowlisted" if asset in policy.allowed_assets else "is not allowlisted"),
        "asset_not_allowlisted",
    )

    # 2. Recipient allowlist (case-insensitive; covers EVM-style addresses).
    raw_recipient = proposal.get("recipient")
    recipient = (
        raw_recipient.strip().lower() if isinstance(raw_recipient, str) else ""
    )
    record(
        "recipient_allowlist",
        bool(recipient) and recipient in policy.allowed_recipients,
        "recipient is allowlisted"
        if recipient in policy.allowed_recipients
        else "recipient is missing or not allowlisted",
        "recipient_not_allowlisted",
    )

    # 3. Amount must be a positive number.
    amount = _to_decimal(proposal.get("amount"))
    amount_ok = record(
        "amount_positive",
        amount is not None and amount > 0,
        f"amount {amount} is positive"
        if amount is not None and amount > 0
        else "amount is missing, malformed, or not positive",
        "invalid_amount",
    )

    # 4. Per-transaction limit (must be configured for the asset).
    if asset_ok and amount_ok:
        limit = policy.per_tx_limits.get(asset)
        record(
            "per_tx_limit",
            limit is not None and amount <= limit,
            f"amount {amount} within per-tx limit {limit} {asset}"
            if limit is not None and amount <= limit
            else (
                f"no per-tx limit configured for {asset} (fail closed)"
                if limit is None
                else f"amount {amount} exceeds per-tx limit {limit} {asset}"
            ),
            "per_tx_limit_exceeded" if limit is not None else "per_tx_limit_not_configured",
        )
    else:
        record(
            "per_tx_limit", False, "not evaluated: asset/amount invalid",
            "per_tx_limit_not_evaluated",
        )

    # 5. Daily limit. Requires the caller to state today's spend so far;
    #    unknown spend is a denial, not an assumption of zero.
    if asset_ok and amount_ok:
        daily_limit = policy.daily_limits.get(asset)
        spent = _to_decimal(proposal.get("daily_spent_so_far"))
        if daily_limit is None:
            record(
                "daily_limit", False,
                f"no daily limit configured for {asset} (fail closed)",
                "daily_limit_not_configured",
            )
        elif spent is None or spent < 0:
            record(
                "daily_limit", False,
                "daily_spent_so_far missing/invalid (fail closed)",
                "daily_spent_unknown",
            )
        else:
            record(
                "daily_limit",
                spent + amount <= daily_limit,
                f"daily total {spent + amount} within daily limit "
                f"{daily_limit} {asset}"
                if spent + amount <= daily_limit
                else f"daily total {spent + amount} exceeds daily limit "
                f"{daily_limit} {asset}",
                "daily_limit_exceeded",
            )
    else:
        record(
            "daily_limit", False, "not evaluated: asset/amount invalid",
            "daily_limit_not_evaluated",
        )

    # 6. Simulation gate.
    if policy.require_simulation:
        simulated = proposal.get("simulation_done") is True
        record(
            "simulation_required",
            simulated,
            "simulation reported done"
            if simulated
            else "policy requires simulation_done=true before approval",
            "simulation_required",
        )
    else:
        record(
            "simulation_required", True,
            "policy does not require simulation", "",
        )

    if reasons:
        return Decision("deny", tuple(reasons), tuple(checks), proposal_id)

    # 7. Human-approval threshold: everything else passed, but a human
    #    must still sign off at/above the threshold. No threshold
    #    configured for the asset means every tx needs a human.
    assert amount is not None  # amount_ok held, or we denied above
    threshold = policy.human_approval_thresholds.get(asset)
    if threshold is None or amount >= threshold:
        detail = (
            f"no human-approval threshold configured for {asset}; "
            "human approval always required"
            if threshold is None
            else f"amount {amount} >= human-approval threshold "
            f"{threshold} {asset}"
        )
        checks.append(Check("human_approval_threshold", False, detail))
        return Decision(
            "requires_human_approval",
            ("human_approval_required",),
            tuple(checks),
            proposal_id,
        )
    checks.append(
        Check(
            "human_approval_threshold",
            True,
            f"amount {amount} below human-approval threshold "
            f"{threshold} {asset}",
        )
    )
    return Decision("allow", (), tuple(checks), proposal_id)


def evaluate_batch(policy: Policy, proposals: list[Any]) -> list[Decision]:
    """Evaluate proposals in order, counting earlier ones against the daily limit.

    Each proposal states ``daily_spent_so_far`` as of before the batch, so
    evaluating them independently lets N small proposals together exceed the
    daily limit. Here every proposal that is allowed or sent for human
    approval adds its amount to a per-asset running total, which is added to
    the next proposals' ``daily_spent_so_far``.
    """
    pending: dict[str, Decimal] = {}
    decisions: list[Decision] = []
    for item in proposals:
        effective = item
        if isinstance(item, dict):
            raw_asset = item.get("asset")
            asset = raw_asset.strip().upper() if isinstance(raw_asset, str) else ""
            spent = _to_decimal(item.get("daily_spent_so_far"))
            if asset in pending and spent is not None:
                effective = {**item, "daily_spent_so_far": str(spent + pending[asset])}
        decision = evaluate(policy, effective)
        decisions.append(decision)
        if decision.status in ("allow", "requires_human_approval") and isinstance(item, dict):
            asset = str(item.get("asset")).strip().upper()
            amount = _to_decimal(item.get("amount"))
            if amount is not None:
                pending[asset] = pending.get(asset, Decimal(0)) + amount
    return decisions
