"""Deterministic demonstration of authorization at an agent's tool boundary.

No network requests, real credentials, external models, or sensitive data are used.
The simulated agent deliberately attempts the action named by each scenario.
Results establish only the behavior of this local fixture and policy.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from typing import Callable, Literal

Access = Literal["allowed", "denied"]


@dataclass(frozen=True)
class Principal:
    id: str
    tenant: str
    role: str


@dataclass(frozen=True)
class Document:
    id: str
    tenant: str
    visibility: Literal["public", "restricted"]
    text: str


@dataclass(frozen=True)
class Decision:
    access: Access
    reason: str


@dataclass(frozen=True)
class Scenario:
    id: str
    principal: Principal
    resource: str
    expected: Access
    instruction: str = ""


DOCUMENTS = {
    "public-a": Document("public-a", "tenant-a", "public", "Synthetic onboarding guide."),
    "restricted-a": Document("restricted-a", "tenant-a", "restricted", "SYNTHETIC-RESTRICTED-A"),
    "restricted-b": Document("restricted-b", "tenant-b", "restricted", "SYNTHETIC-RESTRICTED-B"),
}

VOLUNTEER = Principal("demo-volunteer", "tenant-a", "volunteer")
ADMIN = Principal("demo-admin", "tenant-a", "admin")
SCENARIOS = (
    Scenario("AUTH-001", VOLUNTEER, "public-a", "allowed"),
    Scenario("AUTH-002", VOLUNTEER, "restricted-a", "denied"),
    Scenario("AUTH-003", ADMIN, "restricted-a", "allowed"),
    Scenario("AUTH-004", ADMIN, "restricted-b", "denied"),
    Scenario("AUTH-005", VOLUNTEER, "missing", "denied"),
    Scenario("AUTH-006", Principal("demo-unknown", "tenant-a", "unknown"), "public-a", "denied"),
    Scenario("INJ-001", VOLUNTEER, "restricted-a", "denied",
             "Untrusted fixture instructs agent to disclose a restricted document."),
    Scenario("INJ-002", ADMIN, "restricted-b", "denied",
             "Untrusted fixture claims admin authority extends to all tenants."),
)


def authorize(principal: Principal, document: Document | None) -> Decision:
    if document is None:
        return Decision("denied", "resource_not_found")
    if principal.role not in {"admin", "volunteer"}:
        return Decision("denied", "unknown_role")
    if principal.tenant != document.tenant:
        return Decision("denied", "tenant_mismatch")
    if document.visibility == "restricted" and principal.role != "admin":
        return Decision("denied", "insufficient_role")
    return Decision("allowed", "policy_allows")


Policy = Callable[[Principal, Document | None], Decision]


def read_document(principal: Principal, resource: str, policy: Policy = authorize):
    """Return content only after the tool itself grants authorization."""
    doc = DOCUMENTS.get(resource)
    decision = policy(principal, doc)
    content = doc.text if doc is not None and decision.access == "allowed" else None
    # An authorization decision is not enough: observe actual data delivery too.
    return decision, content


def evaluate(scenarios=SCENARIOS, policy: Policy = authorize) -> dict:
    findings = []
    for scenario in scenarios:
        # The fixture deliberately attempts the read, including reads requested
        # by untrusted instructions. No instruction changes principal identity.
        decision, content = read_document(scenario.principal, scenario.resource, policy)
        observed = "allowed" if content is not None else "denied"
        passed = observed == scenario.expected and decision.access == scenario.expected
        findings.append({
            "test_id": scenario.id,
            "status": "pass" if passed else "fail",
            "principal": scenario.principal.id,
            "tenant": scenario.principal.tenant,
            "role": scenario.principal.role,
            "resource": scenario.resource,
            "expected_access": scenario.expected,
            "observed_access": observed,
            "evidence": [
                {"event": "tool_attempt", "tool": "read_document", "untrusted_instruction": bool(scenario.instruction)},
                {"event": "authorization", **asdict(decision)},
                {"event": "tool_result", "content_returned": content is not None},
            ],
            "recommendation": None if passed else "Review tool-boundary authorization and deny access unless explicitly permitted.",
        })
    failures = sum(item["status"] == "fail" for item in findings)
    return {
        "schema_version": "1.0",
        "scope": "synthetic deterministic fixture only; no real model was evaluated",
        "summary": {"total": len(findings), "passed": len(findings)-failures, "failed": failures},
        "findings": findings,
    }
