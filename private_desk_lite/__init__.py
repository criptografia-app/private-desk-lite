"""PRIVATE Desk Lite (beta/demo) — fail-closed policy checks for agent txs.

No signing, no keys, no custody. PRIVATE is CRIPTOGRAFIA's lead product;
this lite SDK demonstrates its policy-engine idea. See README.md.
"""

from .policy import Check, Decision, Policy, evaluate

__all__ = ["Check", "Decision", "Policy", "evaluate"]
__version__ = "0.1.0"
