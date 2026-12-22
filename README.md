<p align="center"><img src="assets/banner.svg" alt="PRIVATE Desk Lite — CRIPTOGRAFIA, a Sec/AI-first company" width="100%"></p>

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA logo" width="84"></a>
</p>

<h1 align="center">PRIVATE Desk Lite</h1>

<p align="center"><strong>A seatbelt for agents that move money. Fail-closed, always.</strong><br>
Deterministic policy engine between “the agent proposes” and “a human / multisig approves”. No signing. No keys. No custody.</p>

<p align="center"><img alt="status: beta · pre-revenue" src="https://img.shields.io/badge/status-beta%20%C2%B7%20pre-revenue-e09040?style=flat-square&labelColor=04060a"> <img alt="policy: fail-closed" src="https://img.shields.io/badge/policy-fail-closed-F7C948?style=flat-square&labelColor=04060a"> <img alt="custody: none" src="https://img.shields.io/badge/custody-none-19f59a?style=flat-square&labelColor=04060a"> <img alt="python: 3.10+ stdlib" src="https://img.shields.io/badge/python-3.10%2B%20stdlib-3776AB?style=flat-square&labelColor=04060a"> <img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-c8a448?style=flat-square&labelColor=04060a"></p>

<p align="center">
  <a href="https://criptografia.app"><strong>criptografia.app</strong></a> ·
  <a href="mailto:marco@criptografia.app">marco@criptografia.app</a> ·
  <a href="https://github.com/criptografia-app">github.com/criptografia-app</a>
</p>

---

## Why this exists

|  |  |
|---|---|
| **Allow / deny / human** | three decisions, with reasons |
| **Allowlists & limits** | recipients, assets, per-tx + daily caps |
| **Simulation gate** | no simulation, no allow |
| **Key refusal** | proposals containing keys are refused outright |

```mermaid
flowchart LR
    A["Agent proposal"] --> B["Policy engine"] --> C["Allow · Deny · Human"] --> D["Multisig / human"] --> E["Execution"]
    style A fill:#04060a,stroke:#F7C948,color:#f5efe0
    style C fill:#0e0c07,stroke:#F7C948,color:#f5efe0
    style E fill:#04060a,stroke:#19f59a,color:#f5efe0
```


**Beta / demo — pre-revenue.** A tiny, dependency-free policy engine that
checks a *proposed* agent transaction against your rules before any human
or multisig ever sees it. Part of [CRIPTOGRAFIA](https://criptografia.app);
**PRIVATE** is our lead product, and this lite SDK demonstrates its
policy-engine idea in the open.

> **No signing. No keys. No custody.** This tool never touches private
> keys or seed phrases — a proposal containing one is refused outright —
> and it never sends a transaction. It only returns a decision:
> `allow`, `deny`, or `requires_human_approval`, with reasons.

## The problem

AI agents that can move money need a seatbelt that is not the agent
itself. A prompt is not a control. PRIVATE Desk Lite is a deterministic,
fail-closed checkpoint between "the agent proposes" and "a human/multisig
approves": allowlisted recipients and assets, per-transaction and daily
limits, a human-approval threshold, and a mandatory simulation gate.
Anything missing, malformed, or unconfigured is a **denial**, never an
implicit allow.

## Quickstart

Requires Python 3.10+. No dependencies (standard library only).

```bash
python examples/run_demo.py
```

```text
demo-allow-small-usdc: allow (-)
demo-needs-human-large-usdc: requires_human_approval (human_approval_required)
demo-deny-unknown-recipient: deny (recipient_not_allowlisted)
demo-deny-no-simulation: deny (simulation_required)
demo-deny-daily-limit: deny (daily_limit_exceeded)
```

Evaluate one proposal (exit codes: `0` allow, `2` needs human approval,
`1` deny/error):

```bash
python -m private_desk_lite \
  --policy examples/policy.json \
  --proposal examples/proposal-allow.json
```

```json
{
  "proposal_id": "demo-allow-small-usdc",
  "status": "allow",
  "allowed": true,
  "reasons": [],
  "checks": [
    {"name": "no_secret_material", "passed": true, "detail": "no key/seed fields present"},
    {"name": "asset_allowlist", "passed": true, "detail": "asset 'USDC' is allowlisted"},
    {"name": "recipient_allowlist", "passed": true, "detail": "recipient is allowlisted"},
    {"name": "amount_positive", "passed": true, "detail": "amount 100 is positive"},
    {"name": "per_tx_limit", "passed": true, "detail": "amount 100 within per-tx limit 500 USDC"},
    {"name": "daily_limit", "passed": true, "detail": "daily total 300 within daily limit 1500 USDC"},
    {"name": "simulation_required", "passed": true, "detail": "simulation reported done"},
    {"name": "human_approval_threshold", "passed": true, "detail": "amount 100 below human-approval threshold 250 USDC"}
  ]
}
```

Or use it as a library:

```python
from private_desk_lite import Policy, evaluate

policy = Policy.from_dict({
    "allowed_recipients": ["treasury-ops-wallet"],
    "allowed_assets": ["USDC"],
    "per_tx_limits": {"USDC": "500"},
    "daily_limits": {"USDC": "1500"},
    "human_approval_thresholds": {"USDC": "250"},
    "require_simulation": True,
})
decision = evaluate(policy, {
    "id": "tx-1", "asset": "USDC", "amount": "100",
    "recipient": "treasury-ops-wallet",
    "daily_spent_so_far": "200", "simulation_done": True,
})
print(decision.status)          # "allow"
print(decision.to_dict())       # JSON-serialisable decision + checks
```

## Policy format

See [`examples/policy.json`](examples/policy.json). Limits and thresholds
are per-asset maps of decimal strings (no float rounding on money).
Fail-closed rules worth knowing:

- An allowlisted asset with **no configured limit** is denied.
- `daily_spent_so_far` must be stated by the caller; unknown spend is
  denied, not assumed to be zero.
- No human-approval threshold configured for an asset means **every**
  transaction needs a human.
- `require_simulation` is on unless the policy literally sets it to
  `false`.
- Proposals containing `private_key`, `seed`, `mnemonic`, etc. are
  refused and the value is never echoed.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Status and the full product

This is a **beta demo from a pre-revenue company** — no clients or
traction are claimed for it, and it is not a substitute for a multisig,
a security audit, or your own risk controls. The full **PRIVATE** desk
(agent policies, approvals, audit trail) is CRIPTOGRAFIA's lead product
in development. Interested in a pilot or a security diagnosis for your
agent setup? See [criptografia.app](https://criptografia.app) or write
to **marco@criptografia.app**.

---

## Work with CRIPTOGRAFIA

> **PRIVATE — our lead product, nine AI desks on your Safe multisig, fail-closed. Pre-revenue, building with early users.**

**CRIPTOGRAFIA is a Sec/AI-first company** — security for AI agents and
post-quantum migration. Cryptography is our wedge, inside the security budget.

|  |  |
|---|---|
| 🌐 Site | [criptografia.app](https://criptografia.app) |
| ✉️ Email | [marco@criptografia.app](mailto:marco@criptografia.app) |
| 🔎 Diagnosis | PQC / agent-security diagnosis from **US$400** |

## The Sec/AI-first family

| Repo | What it does |
|---|---|
| [pqc-scan](https://github.com/criptografia-app/pqc-scan) | PQC inventory Action |
| [agent-guardrails](https://github.com/criptografia-app/agent-guardrails) | agent/MCP config scan |
| [mcp-audit](https://github.com/criptografia-app/mcp-audit) | MCP blast-radius audit |
| [agent-pentest](https://github.com/criptografia-app/agent-pentest) | authorized agent pentest |
| [token-usage](https://github.com/criptografia-app/token-usage) | LLM cost + budget gate |
| [prompt-injection-suite](https://github.com/criptografia-app/prompt-injection-suite) | injection test suite |
| [private-desk-lite](https://github.com/criptografia-app/private-desk-lite) | fail-closed policy engine | ← **you are here**
| [pqc-roadmap](https://github.com/criptografia-app/pqc-roadmap) | PQC migration roadmap |
| [secops-panel](https://github.com/criptografia-app/secops-panel) | SecOps dashboard demo |
| [genesis-card-kit](https://github.com/criptografia-app/genesis-card-kit) | cold-storage onboarding |

## Honest status

Beta, pre-revenue, building in public. No clients or traction claimed, no
certifications claimed. Findings are leads for human review — not a guarantee
of safety and not a compliance certificate.

## License

MIT — see [LICENSE](LICENSE).

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA" width="44"></a><br>
  <sub><strong>CRIPTOGRAFIA</strong> · Sec/AI-first · security that can't lose your sats</sub>
</p>
