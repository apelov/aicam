"""Publication-safe calculated report (SPECIFICATION.md §9).

The report is derived deterministically from a valid manifest. Exact values are
basis-point fractions written as strings ("80000/19"); display values are integer
percentage points. Human contributors are aggregated as "human". Evidence that is
not `public` is reported only as counts.
"""

from fractions import Fraction

from aicam import __version__
from aicam.attribution import ai_mix, compute_activities, contributor_types, ordered_activities
from aicam.jsonio import AicamError
from aicam.models import ACTIVITY_LABELS, LEVEL_LABELS, SPEC_VERSION
from aicam.provenance import manifest_sha256
from aicam.rounding import largest_remainder
from aicam.validation import approval_state, errors, validate

PARTITION = ("ai", "human", "unknown")  # tie-break order for activity partitions


def exact(value: Fraction) -> str:
    return str(Fraction(value))


def _pp(bp: Fraction) -> Fraction:
    return Fraction(bp) / 100


def _display(exact_bp: Fraction, shown_pp: int) -> dict:
    return {"pp": shown_pp, "positive_rounded_to_zero": exact_bp > 0 and shown_pp == 0}


def build_report(manifest: dict, require_final: bool = False) -> dict:
    """Validate and calculate. Raises AicamError listing errors if the manifest is invalid,
    or if require_final is set and the manifest is not final-eligible."""
    issues = validate(manifest)
    errs = errors(issues)
    if errs:
        raise AicamError("manifest is invalid:\n" + "\n".join(f"  {e}" for e in errs))
    final_eligible = manifest["publication_state"] == "final"  # validate() applied final rules
    if require_final and not final_eligible:
        final_issues = errors(validate(manifest, final=True))
        raise AicamError("manifest is not eligible for final output:\n" + "\n".join(f"  {e}" for e in final_issues))

    inc = manifest["reporting"]["rounding_increment_pp"]
    types = contributor_types(manifest)
    labels = {c["id"]: c["label"] for c in manifest["contributors"]}
    results = compute_activities(manifest)
    mix = ai_mix(results, types)

    activities = [_activity_entry(a, results.get(a["id"]), types, inc) for a in ordered_activities(manifest)]
    statuses = [a["status"] for a in manifest["activities"]]
    any_unknown = any(r.unknown > 0 for r in results.values())

    report = {
        "report_type": "aicam-report",
        "spec_version": SPEC_VERSION,
        "implementation": {"name": "aicam", "version": __version__},
        "publication_mode": "public",
        "status_label": "FINAL" if final_eligible else "DRAFT",
        "project": manifest["project"],
        "scope": manifest["scope"],
        "documentation_level": manifest["documentation_level"],
        "documentation_level_label": LEVEL_LABELS.get(manifest["documentation_level"]),
        "publication_state": manifest["publication_state"],
        "manifest_sha256": manifest_sha256(manifest),
        "approval": _approval_entry(manifest),
        "reporting": {
            "rounding_increment_pp": inc,
            "activity_weights": {"scheme": "equal", "weights": {a["id"]: 1 for a in activities if a["exact"] is not None}},
        },
        "coverage": {
            "applicable": statuses.count("applicable"),
            "not_applicable": statuses.count("not_applicable"),
            "not_assessed": statuses.count("not_assessed"),
            "assessed": len(results),
            "complete": len(results) == statuses.count("applicable") and "not_assessed" not in statuses,
            "note": manifest.get("coverage_note"),
        },
        "ai_contributors": [_contributor_entry(c) for c in manifest["contributors"] if c["type"] == "ai"],
        "activities": activities,
        "ai_mix": _mix_entry(mix, inc, labels, any_unknown, len(results) != statuses.count("applicable") or "not_assessed" in statuses),
        "ai_lead": manifest.get("ai_lead"),
        "limitations": manifest["limitations"],
        "statement_reference": manifest.get("statement_reference"),
        "warnings": [str(i) for i in issues],
        "notice": "Publication-safe summary; not the full audit record. Private and restricted evidence details are omitted.",
    }
    return report


def _approval_entry(m: dict) -> dict:
    a = m["approval"]
    entry = {"status": approval_state(m)}
    if a["status"] == "approved":
        entry.update({"reviewer_count": len(a["reviewers"]), "date": a["date"], "attestations": a["attestations"]})
    entry["note"] = "Human attestation recorded in the manifest; not a cryptographic signature and not verified by software."
    return entry


def _contributor_entry(c: dict) -> dict:
    return {k: c.get(k) for k in ("id", "label", "runtime", "provider", "model")}


def _activity_entry(a: dict, res, types: dict, inc: int) -> dict:
    units = a.get("units", [])
    entry = {
        "id": a["id"],
        "label": ACTIVITY_LABELS[a["id"]],
        "status": a["status"],
        "mode": a.get("mode") if a["status"] == "applicable" else None,
        "method": a.get("method") if a["status"] == "applicable" else None,
        "denominator": a.get("denominator") if a["status"] == "applicable" else None,
        "rationale": a.get("rationale"),
        "units": {
            "accepted": sum(u["status"] == "accepted" for u in units),
            "pending": sum(u["status"] == "pending" for u in units),
            "excluded": sum(u["status"] == "excluded" for u in units),
            "accepted_without_available_evidence": sum(
                u["status"] == "accepted"
                and bool(u.get("evidence"))
                and all(e["availability"] == "unavailable" for e in u["evidence"])
                for u in units
            ),
        },
        "evidence": _evidence_entry(units),
        "exact": None,
        "display": None,
    }
    if res is None:
        return entry
    by_ai = {j: v for j, v in sorted(res.shares.items(), key=lambda kv: (-kv[1], kv[0])) if types[j] == "ai" and v}
    entry["exact"] = {
        "ai": exact(res.ai),
        "human": exact(res.human),
        "unknown": exact(res.unknown),
        "by_ai_contributor": {j: exact(v) for j, v in by_ai.items()},
    }
    exacts = {"ai": res.ai, "human": res.human, "unknown": res.unknown}
    shown = largest_remainder([(k, _pp(exacts[k])) for k in PARTITION], inc)
    # Split the displayed AI share among AI contributors so the parts add up to it.
    if by_ai:
        sub_items = [(j, Fraction(shown["ai"]) * v / res.ai) for j, v in sorted(by_ai.items())]
        sub = largest_remainder(sub_items, inc, shown["ai"])
    else:
        sub = {}
    entry["display"] = {
        **{k: _display(exacts[k], shown[k]) for k in PARTITION},
        "by_ai_contributor": {j: _display(v, sub[j]) for j, v in by_ai.items()},
    }
    return entry


def _evidence_entry(units: list) -> dict:
    counts = {"public": 0, "restricted": 0, "private": 0, "unavailable": 0}
    public = []
    for u in units:
        if u["status"] != "accepted":
            continue
        for e in u.get("evidence", []):
            counts[e["availability"]] += 1
            if e["availability"] == "public":
                public.append({"unit": u["id"], "kind": e["kind"], "ref": e["ref"]})
    return {"counts": counts, "public_references": public}


def _mix_entry(mix, inc: int, labels: dict, any_unknown: bool, incomplete: bool) -> dict:
    caveats = ["Share of attributed AI credit only, not of the paper; computed from unrounded values."]
    if any_unknown:
        caveats.append("Excludes credit of unknown provenance.")
    if incomplete:
        caveats.append("Coverage incomplete: some activities were not assessed.")
    entry = {"state": mix.state, "denominator_exact": exact(mix.denominator), "entries": [], "caveats": caveats}
    if mix.state != "ok":
        entry["message"] = {"no_ai_credit": "No attributed AI contribution", "no_assessed_activities": "No assessed activities"}[mix.state]
        return entry
    shown = largest_remainder([(j, _pp(v)) for j, v in sorted(mix.shares.items())], inc)
    entry["entries"] = [
        {"contributor": j, "label": labels[j], "exact": exact(v), "display": _display(v, shown[j])}
        for j, v in mix.shares.items()
    ]
    assert sum(e["display"]["pp"] for e in entry["entries"]) == 100
    return entry

