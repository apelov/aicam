"""Manifest and proposal validation (SPECIFICATION.md §5, §7, §8).

JSON Schema checks shape; this module adds cross-record, arithmetic, level and
final-state rules. Validation never certifies that evidence is complete or true.
"""

import datetime
import json
import re
from dataclasses import dataclass
from functools import cache
from importlib import resources

from jsonschema import Draft202012Validator, ValidationError, validators

from aicam.attribution import compute_activities, contributor_types
from aicam.models import (
    ACTIVITY_IDS,
    AI_UNSPECIFIED_ID,
    CLAIMABLE_LEVELS,
    ESTIMATE_METHODS,
    FULL_BP,
    IMPORTANCE_WEIGHTS,
    SUPPORTED_SPEC_VERSIONS,
    UNIT_METHODS,
    UNKNOWN_ID,
)
from aicam.provenance import manifest_sha256


@dataclass(frozen=True)
class Issue:
    path: str
    message: str
    severity: str = "error"  # "error" | "warning"

    def __str__(self) -> str:
        return f"{self.severity}: {self.path}: {self.message}"


@cache
def schema(name: str) -> dict:
    text = resources.files("aicam").joinpath("resources", "schemas", f"{name}.schema.json").read_text("utf-8")
    return json.loads(text)


def _path(parts) -> str:
    out = "$"
    for p in parts:
        out += f"[{p}]" if isinstance(p, int) else f".{p}"
    return out


def _ecma_pattern(validator, pattern, instance, schema):
    """`pattern` with ECMA-262 semantics for a final `$`: end of input only.

    Python's `re` lets `$` match before a trailing newline, so `"unknown\n"` would pass
    an ID pattern under the stock validator."""
    if isinstance(instance, str) and not re.search(re.sub(r"(?<!\\)\$$", r"\\Z", pattern), instance):
        yield ValidationError(f"{instance!r} does not match {pattern!r}")


_Validator = validators.extend(Draft202012Validator, {"pattern": _ecma_pattern})


def _schema_issues(instance, name: str) -> list:
    validator = _Validator(schema(name))
    errors = sorted(validator.iter_errors(instance), key=lambda e: (list(map(str, e.absolute_path)), e.message))
    return [Issue(_path(e.absolute_path), e.message) for e in errors]


_MAX_SAFE_INTEGER = 2**53 - 1
# C0/C1 controls (tab and newline allowed in free text), unpaired surrogates.
_BAD_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\ud800-\udfff]")


def _scalar_issues(value, parts=()) -> list:
    """Checks JSON Schema cannot express: integers only (Schema accepts 1.0), integers
    within the RFC 8785 safe range, and no control characters or unpaired surrogates."""
    if isinstance(value, float):
        return [Issue(_path(parts), "non-integer numbers are not allowed; use integers (basis points for shares)")]
    if isinstance(value, int) and not isinstance(value, bool) and abs(value) > _MAX_SAFE_INTEGER:
        return [Issue(_path(parts), "integer outside the safe range (|n| <= 2^53 - 1)")]
    if isinstance(value, str):
        return [Issue(_path(parts), "control characters and unpaired surrogates are not allowed in text")] if _BAD_CHARS.search(value) else []
    if isinstance(value, dict):
        out = [Issue(_path(parts), "control characters and unpaired surrogates are not allowed in keys") for k in value if _BAD_CHARS.search(k)]
        return out + [i for k, v in value.items() for i in _scalar_issues(v, (*parts, k))]
    if isinstance(value, list):
        return [i for n, v in enumerate(value) for i in _scalar_issues(v, (*parts, n))]
    return []


def _version_issues(record: dict) -> list:
    version = record.get("spec_version") if isinstance(record, dict) else None
    if version not in SUPPORTED_SPEC_VERSIONS:
        return [Issue("$.spec_version", f"unsupported specification version {version!r}; supported: {', '.join(SUPPORTED_SPEC_VERSIONS)}")]
    return []


def validate_proposal(proposal) -> list:
    issues = _version_issues(proposal) or _schema_issues(proposal, "proposal") or _scalar_issues(proposal)
    if issues:
        return issues
    c = proposal["contributor"]
    if c["type"] == "human" and any(c[k] is not None for k in ("runtime", "provider", "model")):
        return [Issue("$.contributor", "human contributors must have null runtime, provider and model")]
    return []


def validate(manifest, final: bool = False) -> list:
    """Return all issues. With final=True, final-eligibility rules are errors (§8.2)."""
    issues = _version_issues(manifest) or _schema_issues(manifest, "manifest")
    if issues:
        return issues  # later checks assume a supported, well-shaped record
    issues = _scalar_issues(manifest)
    if issues:
        return issues
    issues = _semantic_issues(manifest)
    if any(i.severity == "error" for i in issues):
        return issues
    final = final or manifest["publication_state"] == "final"
    return issues + _publication_issues(manifest, final)


def errors(issues) -> list:
    return [i for i in issues if i.severity == "error"]


# --- semantic rules -------------------------------------------------------------------


def _semantic_issues(m: dict) -> list:
    out = []
    contributors = m["contributors"]
    types = {}
    for n, c in enumerate(contributors):
        p = f"$.contributors[{n}]"
        if c["id"] in types:
            out.append(Issue(f"{p}.id", f"duplicate contributor id {c['id']!r}"))
        types[c["id"]] = c["type"]
        if c["type"] == "human" and any(k in c for k in ("runtime", "provider", "model")):
            out.append(Issue(p, "human contributors must not have runtime, provider or model fields"))
        if c["id"] == AI_UNSPECIFIED_ID and (c["type"] != "ai" or any(c.get(k) is not None for k in ("runtime", "provider", "model"))):
            out.append(Issue(p, f"{AI_UNSPECIFIED_ID!r} is reserved for an AI contributor with null runtime, provider and model"))
    out += _duplicate_identity_issues(contributors)
    known = set(types) | {UNKNOWN_ID}

    seen_activities = [a["id"] for a in m["activities"]]
    for aid in ACTIVITY_IDS:
        if seen_activities.count(aid) != 1:
            out.append(Issue("$.activities", f"baseline activity {aid!r} must appear exactly once"))

    unit_ids = {}
    for an, a in enumerate(m["activities"]):
        for un, u in enumerate(a.get("units", [])):
            p = f"$.activities[{an}].units[{un}].id"
            if u["id"] in unit_ids:
                out.append(Issue(p, f"duplicate unit id {u['id']!r}"))
            unit_ids[u["id"]] = (an, un)

    for an, a in enumerate(m["activities"]):
        out += _activity_issues(a, f"$.activities[{an}]", known, types)

    out += _relation_issues(m, unit_ids)

    if "ai_lead" in m and types.get(m["ai_lead"]["contributor"]) != "ai":
        out.append(Issue("$.ai_lead.contributor", "must be a registered AI contributor"))
    if m["documentation_level"] == "AICAM-3":
        out.append(Issue("$.documentation_level", "AICAM-3 is defined but not claimable in v0.1; declare AICAM-1 or AICAM-2"))
    if "date" in m["approval"]:
        try:
            datetime.date.fromisoformat(m["approval"]["date"])
        except ValueError:
            out.append(Issue("$.approval.date", "not a valid calendar date (YYYY-MM-DD)"))
    for n, r in enumerate(m["approval"].get("reviewers", [])):
        if types.get(r) != "human":
            out.append(Issue(f"$.approval.reviewers[{n}]", "approvers must be registered human contributors"))
    if m["reporting"]["rounding_increment_pp"] == 1 and not all(
        a.get("method") == "measured" for a in m["activities"] if a["status"] == "applicable"
    ):
        out.append(Issue("$.reporting.rounding_increment_pp", "1 pp resolution SHOULD be used only when every assessed activity uses a measured denominator", "warning"))
    return out


def _identity(c: dict) -> tuple:
    return (c.get("runtime"), c.get("provider"), c.get("model"))


def _duplicate_identity_issues(contributors: list) -> list:
    out = []
    ai = [(n, c) for n, c in enumerate(contributors) if c["type"] == "ai"]
    for i, (n1, c1) in enumerate(ai):
        for n2, c2 in ai[i + 1 :]:
            if _identity(c1) == _identity(c2) and not (c1.get("differentiation") and c2.get("differentiation")):
                out.append(Issue(
                    f"$.contributors[{n2}]",
                    f"same runtime/provider/model as {c1['id']!r}; add a 'differentiation' to both or merge them",
                ))
    return out


def _allocation_issues(alloc: dict, p: str, known: set) -> list:
    out = [Issue(f"{p}.{k}", f"unregistered contributor id {k!r}") for k in alloc if k not in known]
    total = sum(alloc.values())
    if total != FULL_BP:
        out.append(Issue(p, f"allocations sum to {total} bp; must sum to exactly {FULL_BP}"))
    return out


def _granularity_warning(alloc: dict, p: str) -> list:
    if any(v % 100 for v in alloc.values()):
        return [Issue(p, "judgment-based shares SHOULD be multiples of 500 bp (5 pp) or 100 bp (1 pp); finer values suggest false precision", "warning")]
    return []


def _activity_issues(a: dict, p: str, known: set, types: dict) -> list:
    out = []
    status, mode, method = a["status"], a.get("mode"), a.get("method")
    units = a.get("units", [])
    accepted = [u for u in units if u["status"] == "accepted"]
    if status != "applicable":
        for key in ("mode", "method"):
            if key in a:
                out.append(Issue(f"{p}.{key}", f"a {status} activity must not have a {key}"))
        if "allocation_bp" in a:
            out.append(Issue(f"{p}.allocation_bp", f"a {status} activity must not have an allocation"))
        if accepted:
            out.append(Issue(f"{p}.units", f"a {status} activity must not have accepted units"))
    elif mode == "estimate":
        if method not in ESTIMATE_METHODS:
            out.append(Issue(f"{p}.method", f"estimate mode requires method {' or '.join(ESTIMATE_METHODS)}"))
        if "allocation_bp" not in a:
            out.append(Issue(p, "estimate mode requires allocation_bp"))
        else:
            out += _allocation_issues(a["allocation_bp"], f"{p}.allocation_bp", known)
            if method == "judgment":
                out += _granularity_warning(a["allocation_bp"], f"{p}.allocation_bp")
        if accepted:
            out.append(Issue(f"{p}.units", "estimate mode must not have accepted units; switch to units mode or exclude them"))
    else:  # units mode
        if method not in UNIT_METHODS:
            out.append(Issue(f"{p}.method", f"units mode requires method {', '.join(UNIT_METHODS)}"))
        if "allocation_bp" in a:
            out.append(Issue(f"{p}.allocation_bp", "units mode derives the allocation from accepted units; remove allocation_bp"))

    for un, u in enumerate(units):
        up = f"{p}.units[{un}]"
        if "allocation_bp" in u:
            out += _allocation_issues(u["allocation_bp"], f"{up}.allocation_bp", known)
        if u["status"] == "accepted":
            w = u["weight"]
            if method == "equal" and w != 1:
                out.append(Issue(f"{up}.weight", "equal weighting requires weight 1"))
            elif method == "importance" and w not in IMPORTANCE_WEIGHTS:
                out.append(Issue(f"{up}.weight", "importance weighting allows only 1 (minor), 2 (substantial) or 5 (fundamental)"))
            if method in ("equal", "importance"):
                out += _granularity_warning(u["allocation_bp"], f"{up}.allocation_bp")
            if "review" not in u:
                out.append(Issue(up, "accepted unit has no human review record (required for final reports)", "warning"))
        if "review" in u and types.get(u["review"]["reviewer"]) != "human":
            out.append(Issue(f"{up}.review.reviewer", "reviewer must be a registered human contributor"))
        if "proposed_by" in u and u["proposed_by"] not in types:
            out.append(Issue(f"{up}.proposed_by", f"unregistered contributor id {u['proposed_by']!r}"))
    return out


def _relation_issues(m: dict, unit_ids: dict) -> list:
    out, derived = [], {}
    for an, a in enumerate(m["activities"]):
        for un, u in enumerate(a.get("units", [])):
            for rn, rel in enumerate(u.get("relations", [])):
                p = f"$.activities[{an}].units[{un}].relations[{rn}].unit"
                if rel["unit"] == u["id"]:
                    out.append(Issue(p, "a unit cannot relate to itself"))
                elif rel["unit"] not in unit_ids:
                    out.append(Issue(p, f"unknown unit id {rel['unit']!r}"))
                elif rel["type"] == "derived_from":
                    derived.setdefault(u["id"], []).append(rel["unit"])
    # Iterative cycle detection over derived_from edges (no recursion limit on long chains).
    state = {}  # 1 = on the current path, 2 = done
    for start in sorted(derived):
        if start in state:
            continue
        stack = [(start, iter(derived.get(start, [])))]
        state[start] = 1
        while stack:
            node, children = stack[-1]
            nxt = next(children, None)
            if nxt is None:
                state[node] = 2
                stack.pop()
            elif state.get(nxt) == 1:
                out.append(Issue("$.activities", f"derived_from relations form a cycle involving unit {nxt!r}"))
                return out
            elif nxt not in state:
                state[nxt] = 1
                stack.append((nxt, iter(derived.get(nxt, []))))
    return out


# --- publication, level and approval rules -----------------------------------------------


def approval_state(m: dict) -> str:
    """'approved' (matches current revision), 'stale' or 'pending'."""
    approval = m["approval"]
    if approval["status"] != "approved":
        return "pending"
    return "approved" if approval["manifest_sha256"] == manifest_sha256(m) else "stale"


def level_shortfalls(m: dict) -> list:
    """Unmet structural prerequisites of the declared level, as (path, message)."""
    level = m["documentation_level"]
    out = []
    if level in CLAIMABLE_LEVELS and not m["limitations"]:
        out.append(("$.limitations", f"{level} requires documented limitations and uncertainty"))
    if level != "AICAM-2":
        return out
    for an, a in enumerate(m["activities"]):
        p = f"$.activities[{an}]"
        if a["status"] == "not_assessed":
            out.append((p, "AICAM-2 requires full coverage; no activity may be not_assessed"))
        elif a["status"] == "applicable" and a["mode"] != "units":
            out.append((p, "AICAM-2 requires units mode for every applicable activity"))
        for un, u in enumerate(a.get("units", [])):
            if u["status"] != "accepted":
                continue
            up = f"{p}.units[{un}]"
            if "review" not in u:
                out.append((up, "AICAM-2 requires human review of every accepted unit"))
            evidence = u.get("evidence", [])
            if not evidence:
                out.append((up, "AICAM-2 requires at least one evidence reference (use availability 'unavailable' if it is missing)"))
            elif all(e["availability"] == "unavailable" for e in evidence) and u["allocation_bp"].get(UNKNOWN_ID, 0) != FULL_BP:
                out.append((up, "an accepted unit without available evidence must allocate the full 10000 bp to 'unknown' under AICAM-2"))
    return out


def _publication_issues(m: dict, final: bool) -> list:
    """Rules that are errors for final output and warnings for drafts."""
    sev = "error" if final else "warning"
    out = []
    if final and m["publication_state"] != "final":
        out.append(Issue("$.publication_state", "final output requires publication_state 'final'"))
    if final and m["documentation_level"] not in CLAIMABLE_LEVELS:
        out.append(Issue("$.documentation_level", "final output requires a declared level (AICAM-1 or AICAM-2)"))
    state = approval_state(m)
    if state == "stale":
        out.append(Issue("$.approval", "approval does not match the current manifest revision (stale); re-approve", sev))
    elif final and state == "pending":
        out.append(Issue("$.approval", "final output requires human approval of this revision (aicam approve)"))
    for an, a in enumerate(m["activities"]):
        for un, u in enumerate(a.get("units", [])):
            up = f"$.activities[{an}].units[{un}]"
            if final and u["status"] == "pending":
                out.append(Issue(up, "pending unit must be accepted or excluded with a reason before final output"))
            if final and u["status"] == "accepted" and "review" not in u:
                out.append(Issue(up, "accepted unit requires a human review record in final output"))
    for an, a in enumerate(m["activities"]):
        if a["status"] == "applicable" and a["mode"] == "units" and not any(u["status"] == "accepted" for u in a.get("units", [])):
            out.append(Issue(f"$.activities[{an}].units", "units mode needs at least one accepted unit; until then the activity is reported as not assessed", sev))
    if any(a["status"] == "not_assessed" for a in m["activities"]) and "coverage_note" not in m:
        out.append(Issue("$.coverage_note", "activities are not assessed; disclose incomplete coverage in coverage_note", sev))
    out += _missing_model_issues(m, sev)
    if m["documentation_level"] in CLAIMABLE_LEVELS:
        out += [Issue(p, msg, sev) for p, msg in level_shortfalls(m)]
    return out


def _missing_model_issues(m: dict, sev: str) -> list:
    """AI contributors with credit but no model identifier need an explanatory note."""
    results = compute_activities(m)
    types = contributor_types(m)
    credited = {j for r in results.values() for j, v in r.shares.items() if v and types[j] == "ai"}
    out = []
    for n, c in enumerate(m["contributors"]):
        if c["id"] in credited and c.get("model") is None and "notes" not in c:
            out.append(Issue(f"$.contributors[{n}]", "model identifier is unspecified; add 'notes' explaining why", sev))
    return out
