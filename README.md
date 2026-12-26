<p align="center"><img src="assets/banner.svg" alt="PRIVATE Desk Lite — CRIPTOGRAFIA, a Sec/AI-first company" width="100%"></p>

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA logo" width="84"></a>
</p>

<h1 align="center">PRIVATE Desk Lite</h1>

<p align="center"><strong>A seatbelt for agents that move money. Fail-closed, always.</strong><br>
A deterministic policy engine between “the agent proposes” and “a human / multisig approves” — it returns <code>allow</code>, <code>deny</code>, or <code>requires_human_approval</code>, with reasons, and nothing else.</p>

<p align="center"><a href="https://github.com/criptografia-app/private-desk-lite/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/criptografia-app/private-desk-lite/actions/workflows/ci.yml/badge.svg"></a> <img alt="status: beta, pre-revenue" src="https://img.shields.io/badge/status-beta%20%C2%B7%20pre--revenue-e09040?style=flat-square&labelColor=04060a"> <img alt="policy: fail-closed" src="https://img.shields.io/badge/policy-fail--closed-F7C948?style=flat-square&labelColor=04060a"> <img alt="custody: none — no signing, no keys" src="https://img.shields.io/badge/custody-none%20%C2%B7%20no%20signing%20%C2%B7%20no%20keys-19f59a?style=flat-square&labelColor=04060a"> <img alt="python 3.10+, standard library only, zero dependencies" src="https://img.shields.io/badge/python-3.10%2B%20%C2%B7%20stdlib%20only-3776AB?style=flat-square&labelColor=04060a"> <img alt="tests: 13 passing" src="https://img.shields.io/badge/tests-13%20passing-19f59a?style=flat-square&labelColor=04060a"> <img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-c8a448?style=flat-square&labelColor=04060a"></p>

<p align="center">
  <a href="https://criptografia.app"><strong>criptografia.app</strong></a> ·
  <a href="mailto:marco@criptografia.app">marco@criptografia.app</a> ·
  <a href="https://github.com/criptografia-app">github.com/criptografia-app</a> ·
  <a href="#quickstart-30-seconds">Quickstart</a> ·
  <a href="#policy-format">Policy format</a> ·
  <a href="#faq">FAQ</a>
</p>

---

> ## 🔒 No custody. No keys. No signing. Front and center, by design.
>
> This tool **never** touches a private key, seed phrase, or keystore, and it
> **never sends a transaction**. If a proposal even *contains* a field like
> `private_key`, `seed`, `mnemonic`, `secret_key`, or `password`, it is
> refused outright (`sensitive_material_refused`) and the value is never
> echoed back. Your keys stay in your multisig / signer, where they belong.
> PRIVATE Desk Lite only answers one question: *does this proposed
> transaction obey the policy you wrote down?*

## Why this exists — the stakes

An AI agent with a wallet and a prompt is not a control system. Prompts get
injected, contexts get poisoned, models hallucinate recipients, and a single
bad proposal that reaches a signer can drain a treasury in one block —
irreversibly. The failure mode is asymmetric: a wrongly *denied* payment
costs a retry; a wrongly *allowed* one costs the money.

So the checkpoint between “agent proposes” and “human/multisig approves”
must be **deterministic, boring, and fail-closed**: allowlisted recipients
and assets, per-transaction and daily caps, a human-approval threshold, and
a mandatory simulation gate. Anything missing, malformed, or unconfigured
is a **denial**, never an implicit allow. That is the whole product idea —
and it is the open, lite demonstration of **PRIVATE**, CRIPTOGRAFIA's lead
product (in development; we are pre-revenue and claim no clients or
traction for it — see [Honest status](#honest-status)).

| If the proposal… | PRIVATE Desk Lite… |
|---|---|
| pays an allowlisted recipient, under every limit, simulated | ✅ `allow` |
| is clean but at/above your human-approval threshold | 🧑 `requires_human_approval` |
| pays an unknown recipient or a non-allowlisted asset | ⛔ `deny` — `recipient_not_allowlisted` / `asset_not_allowlisted` |
| skips simulation | ⛔ `deny` — `simulation_required` |
| would breach the per-tx or daily cap | ⛔ `deny` — `per_tx_limit_exceeded` / `daily_limit_exceeded` |
| omits fields, has a malformed amount, or hits an asset with no configured limit | ⛔ `deny` — fail-closed, never a guess |
| contains key/seed material | ⛔ `deny` — `sensitive_material_refused`, value never echoed |

## Features

| Feature | What it means in practice |
|---|---|
| **Three decisions, with reasons** | `allow` / `deny` / `requires_human_approval`, each with machine-readable reason codes and a per-check audit list |
| **Fail-closed everywhere** | Missing field, malformed amount, unknown daily spend, unconfigured limit, junk policy → deny. No silent defaults on money |
| **Allowlists** | Recipients (case-insensitive, so EVM checksummed addresses match) and assets (upper-cased) |
| **Per-tx + daily caps** | Per-asset limits as decimal strings — `Decimal` math, no float rounding on money |
| **Human-approval threshold** | At/above the threshold a human must sign off; no threshold configured = *every* tx needs a human |
| **Simulation gate** | `simulation_done` must be literally `true`; the gate is on unless the policy literally sets `require_simulation: false` |
| **Key refusal** | 9 forbidden field names (`private_key`, `seed_phrase`, `mnemonic`, …) refuse the proposal before any other check |
| **CLI + library** | `python -m private_desk_lite` with script-friendly exit codes, or `from private_desk_lite import Policy, evaluate` |
| **Zero dependencies** | Python 3.10+ standard library only. ~400 lines you can read in one sitting — that is a feature in a security tool |

```mermaid
flowchart LR
    A["🤖 Agent<br/>proposes a tx"] --> B{"PRIVATE Desk Lite<br/>policy engine"}
    B -->|"allow"| C["✅ Proceed to<br/>signer / multisig"]
    B -->|"requires_human_approval"| D["🧑 Human reviews<br/>reasons + checks"]
    B -->|"deny"| E["⛔ Blocked<br/>reason codes logged"]
    D -->|"approves"| C
    D -->|"rejects"| E
    style A fill:#04060a,stroke:#F7C948,color:#f5efe0
    style B fill:#0e0c07,stroke:#F7C948,color:#f5efe0
    style C fill:#04060a,stroke:#19f59a,color:#f5efe0
    style D fill:#0e0c07,stroke:#c8a448,color:#f5efe0
    style E fill:#04060a,stroke:#e09040,color:#f5efe0
```

Note what is *not* in the diagram: there is no arrow from this tool to a
chain, a signer, or a key. Execution stays with your existing multisig.

## Quickstart (< 30 seconds)

Requires Python 3.10+. No dependencies, nothing to install to try it:

```bash
git clone https://github.com/criptografia-app/private-desk-lite
cd private-desk-lite
python3 examples/run_demo.py
```

Real output from the bundled demo fixtures (5 proposals, 3 outcomes):

```text
demo-allow-small-usdc: allow (-)
demo-needs-human-large-usdc: requires_human_approval (human_approval_required)
demo-deny-unknown-recipient: deny (recipient_not_allowlisted)
demo-deny-no-simulation: deny (simulation_required)
demo-deny-daily-limit: deny (daily_limit_exceeded)
```

Evaluate a single proposal — full JSON decision with every check:

```bash
python3 -m private_desk_lite \
  --policy examples/policy.json \
  --proposal examples/proposal-allow.json
echo "exit=$?"   # 0 allow · 2 needs human · 1 deny/error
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

Batch mode evaluates a JSON list (`--proposals examples/proposals.json`);
exit code is `1` if any proposal is denied, `2` if none is denied but at
least one needs a human, `0` only if all are allowed — so it drops straight
into CI or an agent harness as a gate.

Or embed it:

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
print(decision.status)     # "allow"
print(decision.to_dict())  # JSON-serialisable decision + checks
```

## Policy format

From [`examples/policy.json`](examples/policy.json) — a demo policy (the
`0x…dEaD` recipient is a placeholder; replace with your own allowlist):

```json
{
  "allowed_assets": ["USDC", "ETH"],
  "allowed_recipients": ["0x000000000000000000000000000000000000dEaD", "treasury-ops-wallet"],
  "per_tx_limits": {"ETH": "0.25", "USDC": "500"},
  "daily_limits": {"ETH": "1", "USDC": "1500"},
  "human_approval_thresholds": {"ETH": "0.1", "USDC": "250"},
  "require_simulation": true
}
```

| Field | Type | Fail-closed behaviour |
|---|---|---|
| `allowed_recipients` | list of strings | Matched case-insensitively; missing/not a list = nobody is allowlisted |
| `allowed_assets` | list of strings | Matched upper-cased; missing/not a list = no asset is allowlisted |
| `per_tx_limits` | `{asset: "amount"}` | Allowlisted asset with **no configured limit is denied** (`per_tx_limit_not_configured`); invalid/negative entries are dropped, which also denies |
| `daily_limits` | `{asset: "amount"}` | Same: unconfigured = denied (`daily_limit_not_configured`) |
| `human_approval_thresholds` | `{asset: "amount"}` | No threshold for an asset = **every** tx needs a human; amount ≥ threshold needs a human |
| `require_simulation` | boolean | On unless literally `false` — `"false"`, `0`, or absence all keep the gate on |

A proposal is a JSON object: `id`, `asset`, `amount` (decimal string),
`recipient`, `daily_spent_so_far`, `simulation_done`. Two rules worth
internalising:

- **`daily_spent_so_far` must be stated by the caller.** Unknown spend is
  denied (`daily_spent_unknown`), never assumed to be zero — your ledger
  owns that number, this engine just refuses to guess it.
- **Amounts are decimal strings**, parsed with `Decimal`. Booleans, `NaN`,
  infinities, and non-positive amounts are denied (`invalid_amount`).

Reason codes you can branch on: `sensitive_material_refused`,
`malformed_proposal`, `asset_not_allowlisted`,
`recipient_not_allowlisted`, `invalid_amount`, `per_tx_limit_exceeded`,
`per_tx_limit_not_configured`, `daily_limit_exceeded`,
`daily_limit_not_configured`, `daily_spent_unknown`,
`simulation_required`, `human_approval_required`.

## Tests

```bash
python3 -m unittest discover -s tests -v   # 13 tests, stdlib only
```

The suite covers allow/human/deny paths, case-insensitive recipients,
fail-closed missing fields and unconfigured limits, secret-material refusal
without echoing, malformed policies allowing nothing, and CLI exit codes.

## Roadmap

- [x] Fail-closed policy engine: allowlists, per-tx/daily caps, human threshold, simulation gate, key refusal
- [x] CLI (single + batch, exit codes) and embeddable library, zero dependencies
- [ ] Time-window rules (per-hour caps, business-hours-only) and velocity checks
- [ ] Multi-approver quorums per threshold tier (e.g. 2-of-3 above a higher bar)
- [ ] Signed decision receipts / append-only audit log export
- [ ] Policy linting: warn on unreachable thresholds and contradictory limits
- [ ] The full **PRIVATE** desk — agent policies, approvals, audit trail — as CRIPTOGRAFIA's lead product

Roadmap items are intentions, not commitments or ship dates. This lite SDK
stays small and auditable on purpose.

## Research alignment — Anthropic `crypto-notes`

In December 2026 Anthropic published
[`crypto-notes`](https://github.com/anthropics/crypto-notes), a public set of
cryptography research notes (rough, unpolished, CC0/MIT). We track it because
it works on exactly the problems CRIPTOGRAFIA builds for: post-quantum
signatures, threshold signing, and what happens to custody when the
cryptography changes underneath it.

**Honest framing:** the constructions below are *research we align our
roadmap with* — they are **not implemented in this tool today**, and nothing
here is an endorsement by Anthropic. Where a note maps to something this
tool already does, we say so; where it is future work, we say that too.

This lite policy engine is the open demonstration of **PRIVATE**,
CRIPTOGRAFIA's agentic crypto private bank: nine AI desks operating on the
client's own Safe multisig, fail-closed. Today the approval layer is a
classical multisig plus this deterministic policy check. The research that
shapes where PRIVATE goes next:

- [000001 — Threshold ML-DSA](https://github.com/anthropics/crypto-notes/blob/main/notes/000001-threshold-ml-dsa/README.md) — threshold
  signatures that output an ordinary FIPS 204 ML-DSA signature, so a group
  can sign post-quantum without any party holding the whole key. This is
  the long-term replacement for classical multisig approval in PRIVATE:
  desks propose, a threshold of signers approves, verifiers see one
  standard signature. **Roadmap, not implemented.**
- [000005 — PQ VOPRF](https://github.com/anthropics/crypto-notes/blob/main/notes/000005-pq-voprf/README.md) — post-quantum verifiable oblivious
  pseudorandom functions: query a service without revealing what you
  queried. For a private bank, that is the shape of privacy-preserving
  lookups (sanctions/allowlist checks, price or risk queries) that do not
  leak the client's intent. **Roadmap, not implemented.**
- [000008 — Threshold MPC-in-the-head](https://github.com/anthropics/crypto-notes/blob/main/notes/000008-threshold-mpc-in-the-head/README.md)
  and [000096 — Shamir secret sharing, leakage-resilient](https://github.com/anthropics/crypto-notes/blob/main/notes/000096-shamir-prime-field-leakage-resilient/README.md)
  — how approval quorums and secret shares behave when parts leak. Our
  current multi-approver quorum roadmap item is classical; these notes are
  the reference for doing it post-quantum and leakage-aware.

What is true today: fail-closed policy decisions (`allow` / `deny` /
`requires_human_approval`), no keys, no signing, no custody. The notes
above are why the policy layer is built to sit *in front of* whatever
signer — classical multisig now, threshold ML-DSA later — without changing
the policy contract.

## FAQ

**Does it hold funds or sign transactions?**
No — no custody, no keys, no signing, no broadcasting. It returns a
decision; your multisig/signer executes (or not).

**What if my agent just doesn't call it?**
Then you have no gate. Wire it where the agent *cannot* bypass it: in the
harness/tool layer that builds proposals, or as a required check before a
proposal reaches signers. A policy engine only works if it's on the path.

**Why deny instead of warn?**
Because warnings get clicked through, and treasury losses are irreversible.
Fail-closed means the safe outcome is the default outcome; loosening is an
explicit policy edit, reviewed like code.

**Can I use it for non-crypto agent actions?**
The model (allowlist + caps + human threshold) generalises, but this code
speaks assets/amounts/recipients. Fork it under MIT and adapt — or talk to
us about the diagnosis below.

**Is this audited / production-grade?**
No. It's a beta demo from a pre-revenue company — readable, tested, and
honest about its scope, but not a substitute for a multisig, a security
audit, or your own risk controls. No certifications are claimed.

**Why is `daily_spent_so_far` my problem?**
Deliberately: a stateless engine can't be tricked about history it doesn't
keep. Your system of record states the spend; the engine refuses unknown
spend instead of assuming zero.

## Pricing / work with CRIPTOGRAFIA

This SDK is free and MIT-licensed. The paid work is the judgment around it:

> **PRIVATE — our lead product: fail-closed policy and approvals for agent
> treasuries. Pre-revenue, in development, building with early users.**
> Interested in a pilot? [marco@criptografia.app](mailto:marco@criptografia.app)

**CRIPTOGRAFIA is a Sec/AI-first company** — security for AI agents and
post-quantum migration. Cryptography is our wedge, inside the security budget.

|  |  |
|---|---|
| 🌐 Site | [criptografia.app](https://criptografia.app) |
| ✉️ Email | [marco@criptografia.app](mailto:marco@criptografia.app) |
| 🔎 Diagnosis | PQC / agent-security diagnosis from **US$400** — inventory, policy review, prioritised roadmap, working session |

## The Sec/AI-first family

| Repo | What it does |
|---|---|
| [pqc-scan](https://github.com/criptografia-app/pqc-scan) | PQC inventory GitHub Action |
| [agent-guardrails](https://github.com/criptografia-app/agent-guardrails) | agent / MCP config scan |
| [mcp-audit](https://github.com/criptografia-app/mcp-audit) | MCP blast-radius audit |
| [agent-pentest](https://github.com/criptografia-app/agent-pentest) | authorized agent pentest |
| [token-usage](https://github.com/criptografia-app/token-usage) | LLM cost + budget gate |
| [prompt-injection-suite](https://github.com/criptografia-app/prompt-injection-suite) | prompt-injection test suite |
| [private-desk-lite](https://github.com/criptografia-app/private-desk-lite) | fail-closed agent-treasury policy engine | ← **you are here** |
| [pqc-roadmap](https://github.com/criptografia-app/pqc-roadmap) | PQC migration roadmap from a crypto inventory / CBOM |
| [secops-panel](https://github.com/criptografia-app/secops-panel) | SecOps dashboard demo |
| [genesis-card-kit](https://github.com/criptografia-app/genesis-card-kit) | cold-storage onboarding kit |

## Honest status

Beta, pre-revenue, building in public. No clients or traction claimed, no
certifications claimed. A decision from this tool is a policy check, not a
guarantee of safety and not a compliance certificate. If it denies something
you expected to pass, the reason codes tell you exactly which rule fired —
that's the point.

## License

MIT — see [LICENSE](LICENSE).

<p align="center">
  <a href="https://criptografia.app"><img src="https://raw.githubusercontent.com/criptografia-app/www.criptografia.app/main/assets/img/logo-turing.png" alt="CRIPTOGRAFIA" width="44"></a><br>
  <sub><strong>CRIPTOGRAFIA</strong> · Sec/AI-first · security that can't lose your sats</sub>
</p>
