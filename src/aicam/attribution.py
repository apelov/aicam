"""Exact attribution arithmetic (SPECIFICATION.md §6.1–§6.2).

All values are `Fraction`s in basis points. Inputs are assumed to have passed
validation; nothing here rounds.
"""

from dataclasses import dataclass
from fractions import Fraction

from aicam.models import ACTIVITY_IDS, FULL_BP, UNKNOWN_ID


@dataclass(frozen=True)
class ActivityShares:
    id: str
    shares: dict  # contributor id or "unknown" -> Fraction (bp); sums to FULL_BP
    ai: Fraction
    human: Fraction
    unknown: Fraction


@dataclass(frozen=True)
class AiMix:
    state: str  # "ok" | "no_ai_credit" | "no_assessed_activities"
    denominator: Fraction  # sum_r lambda[r] * A[r]
    shares: dict  # AI contributor id -> Fraction (bp of attributed AI credit); sorted by share desc, id asc


def contributor_types(manifest: dict) -> dict:
    types = {c["id"]: c["type"] for c in manifest["contributors"]}
    types[UNKNOWN_ID] = "unknown"
    return types


def accepted_units(activity: dict) -> list:
    return [u for u in activity.get("units", []) if u["status"] == "accepted"]


def activity_allocation(activity: dict) -> dict:
    """B[r, j]: exact allocation of an applicable activity, from the estimate or from accepted units."""
    if activity["mode"] == "estimate":
        return {k: Fraction(v) for k, v in activity["allocation_bp"].items()}
    units = accepted_units(activity)
    total_weight = sum(u["weight"] for u in units)
    shares: dict = {}
    for unit in units:
        for key, bp in unit["allocation_bp"].items():
            shares[key] = shares.get(key, Fraction(0)) + unit["weight"] * bp
    return {k: v / total_weight for k, v in shares.items()}


def split(activity_id: str, shares: dict, types: dict) -> ActivityShares:
    ai = sum((v for k, v in shares.items() if types[k] == "ai"), Fraction(0))
    human = sum((v for k, v in shares.items() if types[k] == "human"), Fraction(0))
    unknown = shares.get(UNKNOWN_ID, Fraction(0))
    assert ai + human + unknown == FULL_BP
    return ActivityShares(activity_id, shares, ai, human, unknown)


def compute_activities(manifest: dict) -> dict:
    """Exact shares for every applicable activity, keyed by activity id."""
    types = contributor_types(manifest)
    return {
        a["id"]: split(a["id"], activity_allocation(a), types)
        for a in manifest["activities"]
        if is_assessed(a)
    }


def is_assessed(activity: dict) -> bool:
    """Applicable and computable. A units-mode activity with no accepted unit yet is
    reported as not assessed (allowed only in drafts)."""
    return activity["status"] == "applicable" and (activity["mode"] == "estimate" or bool(accepted_units(activity)))


def ai_mix(results: dict, types: dict, weights: dict | None = None) -> AiMix:
    """M[j] = FULL_BP * sum_r(lambda[r] * B[r,j]) / sum_r(lambda[r] * A[r]).

    `weights` maps activity id to a positive integer lambda[r] (default 1). v0.1
    manifests always use equal weights; the parameter exists for the engine-level test.
    """
    if not results:
        return AiMix("no_assessed_activities", Fraction(0), {})
    weights = weights or {}
    lam = {r: weights.get(r, 1) for r in results}
    denominator = sum((lam[r] * res.ai for r, res in results.items()), Fraction(0))
    if denominator == 0:
        return AiMix("no_ai_credit", denominator, {})
    totals: dict = {}
    for r, res in results.items():
        for j, v in res.shares.items():
            if types[j] == "ai" and v:
                totals[j] = totals.get(j, Fraction(0)) + lam[r] * v
    shares = {j: FULL_BP * v / denominator for j, v in totals.items()}
    ordered = dict(sorted(shares.items(), key=lambda kv: (-kv[1], kv[0])))
    return AiMix("ok", denominator, ordered)


def ordered_activities(manifest: dict) -> list:
    """Manifest activities in canonical baseline order."""
    by_id = {a["id"]: a for a in manifest["activities"]}
    return [by_id[i] for i in ACTIVITY_IDS]
