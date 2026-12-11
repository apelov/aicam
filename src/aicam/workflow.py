"""Manifest-mutating operations behind the CLI.

Every operation works on a copy, validates the result, and only then writes it
atomically, so invalid input never leaves a partially written manifest. Nothing
here approves or reviews anything on a person's behalf: each human decision is an
explicit argument.
"""

import copy
import re
from importlib import resources
from pathlib import Path

from aicam import jsonio
from aicam.jsonio import AicamError
from aicam.models import (
    ACTIVITY_IDS,
    DEFAULT_ROUNDING_PP,
    HUMAN_TEAM_ID,
    SPEC_VERSION,
)
from aicam.provenance import manifest_sha256, sha256_of
from aicam.validation import errors, validate, validate_proposal

DEFAULT_MANIFEST = Path(".aicam/manifest.json")


def blank_manifest() -> dict:
    return {
        "spec_version": SPEC_VERSION,
        "project": {"title": "Untitled research project"},
        "scope": "Contributions retained in the submitted version of the paper",
        "documentation_level": None,
        "publication_state": "draft",
        "contributors": [{"id": HUMAN_TEAM_ID, "type": "human", "label": "Human authors"}],
        "reporting": {"rounding_increment_pp": DEFAULT_ROUNDING_PP, "activity_weights": "equal"},
        "activities": [
            {"id": a, "status": "not_assessed", "rationale": "Not yet assessed.", "units": []} for a in ACTIVITY_IDS
        ],
        "approval": {"status": "pending"},
        "limitations": [],
    }


def agents_instructions() -> str:
    return resources.files("aicam").joinpath("resources", "AGENTS.md").read_text("utf-8")


def init(directory: Path) -> list:
    """Create <directory>/.aicam with a blank manifest, AGENTS.md and proposals/.

    Never overwrites: refuses if the manifest exists, and leaves an existing AGENTS.md
    untouched. Returns the paths it created.
    """
    base = Path(directory) / ".aicam"
    manifest_path = base / "manifest.json"
    if manifest_path.exists():
        raise AicamError(f"{manifest_path}: already exists; refusing to overwrite")
    created = []
    jsonio.write_atomic(manifest_path, jsonio.dumps(blank_manifest()), overwrite=False)
    created.append(manifest_path)
    agents = base / "AGENTS.md"
    if not agents.exists():
        jsonio.write_atomic(agents, agents_instructions(), overwrite=False)
        created.append(agents)
    proposals = base / "proposals"
    if not proposals.exists():
        proposals.mkdir()
        created.append(proposals)
    return created


# --- load / save ------------------------------------------------------------------------


def load(path: Path) -> dict:
    data = jsonio.load(path)
    if not isinstance(data, dict):
        raise AicamError(f"{path}: a manifest must be a JSON object")
    return data


def save(path: Path, manifest: dict) -> list:
    """Validate (draft rules) and write atomically. Returns warnings."""
    issues = validate(manifest)
    errs = errors(issues)
    if errs:
        raise AicamError("change rejected; the result would be invalid:\n" + "\n".join(f"  {e}" for e in errs))
    jsonio.write_atomic(path, jsonio.dumps(manifest), overwrite=True)
    return [i for i in issues if i.severity == "warning"]


def _require_valid(manifest: dict) -> None:
    errs = errors(validate(manifest))
    if errs:
        raise AicamError("the manifest is currently invalid; fix it first:\n" + "\n".join(f"  {e}" for e in errs))


def _activity(manifest: dict, activity_id: str) -> dict:
    for a in manifest["activities"]:
        if a["id"] == activity_id:
            return a
    raise AicamError(f"unknown activity {activity_id!r}; expected one of: {', '.join(ACTIVITY_IDS)}")


def _unit(manifest: dict, unit_id: str) -> tuple:
    for a in manifest["activities"]:
        for u in a.get("units", []):
            if u["id"] == unit_id:
                return a, u
    raise AicamError(f"unknown unit {unit_id!r}")


def _all_unit_ids(manifest: dict) -> set:
    return {u["id"] for a in manifest["activities"] for u in a.get("units", [])}


def parse_allocation(spec: str) -> dict:
    """'human-team=2000,codex=80%' -> {'human-team': 2000, 'codex': 8000}. Integers only."""
    alloc = {}
    for part in filter(None, (p.strip() for p in spec.split(","))):
        m = re.fullmatch(r"([^=\s]+)\s*=\s*(\d+)(%?)", part)
        if not m:
            raise AicamError(f"bad allocation entry {part!r}; use ID=BASIS_POINTS or ID=PERCENT% with integers")
        key, value = m.group(1), int(m.group(2)) * (100 if m.group(3) else 1)
        if key in alloc:
            raise AicamError(f"duplicate allocation key {key!r}")
        alloc[key] = value
    if not alloc:
        raise AicamError("empty allocation")
    return alloc


def parse_evidence(spec: str) -> dict:
    """'commit:private:3f2a9c1' -> {'kind': 'commit', 'availability': 'private', 'ref': '3f2a9c1'}."""
    parts = spec.split(":", 2)
    if len(parts) != 3 or not all(parts):
        raise AicamError(f"bad evidence {spec!r}; use KIND:AVAILABILITY:REF")
    return {"kind": parts[0], "ref": parts[2], "availability": parts[1]}


# --- operations -------------------------------------------------------------------------


def add_contributor(manifest: dict, *, id, type, label, runtime=None, provider=None, model=None, notes=None, differentiation=None) -> dict:
    _require_valid(manifest)
    m = copy.deepcopy(manifest)
    if any(c["id"] == id for c in m["contributors"]):
        raise AicamError(f"contributor {id!r} already exists")
    entry = {"id": id, "type": type, "label": label}
    if type == "ai":
        entry.update({"runtime": runtime, "provider": provider, "model": model})
    elif any(v is not None for v in (runtime, provider, model)):
        raise AicamError("runtime, provider and model apply only to AI contributors")
    if notes:
        entry["notes"] = notes
    if differentiation:
        entry["differentiation"] = differentiation
    m["contributors"].append(entry)
    return m


def configure_activity(manifest: dict, activity_id: str, *, status, mode=None, method=None, denominator=None,
                       rationale=None, allocation=None, clear_allocation=False) -> dict:
    _require_valid(manifest)
    m = copy.deepcopy(manifest)
    a = _activity(m, activity_id)
    accepted = [u["id"] for u in a.get("units", []) if u["status"] == "accepted"]
    if accepted and not (status == "applicable" and mode == "units"):
        raise AicamError(
            f"{activity_id} has accepted units ({', '.join(accepted)}); exclude or reopen them before leaving units mode"
        )
    keeps_estimate = status == "applicable" and mode == "estimate"
    if "allocation_bp" in a and not keeps_estimate and not clear_allocation:
        raise AicamError(f"{activity_id} has a direct allocation; pass --clear-allocation to discard it explicitly")
    a["status"] = status
    for key, value in (("mode", mode), ("method", method), ("denominator", denominator), ("rationale", rationale)):
        if value is not None:
            a[key] = value
    if status != "applicable":
        for key in ("mode", "method", "denominator"):
            a.pop(key, None)
    if not keeps_estimate:
        a.pop("allocation_bp", None)
    if allocation is not None:
        if not keeps_estimate:
            raise AicamError("--allocation applies only to an applicable activity in estimate mode")
        a["allocation_bp"] = allocation
    a.setdefault("units", [])
    return m


def next_unit_id(manifest: dict) -> str:
    ids = _all_unit_ids(manifest)
    n = 1
    while f"CU-{n:03d}" in ids:
        n += 1
    return f"CU-{n:03d}"


def add_unit(manifest: dict, *, activity, description, unit_id=None, weight=None, roles=None,
             timestamp=None, proposed_by=None, evidence=None, notes=None) -> tuple:
    """Add a pending unit to any baseline activity. Returns (manifest, unit id)."""
    _require_valid(manifest)
    m = copy.deepcopy(manifest)
    a = _activity(m, activity)
    unit_id = unit_id or next_unit_id(m)
    if unit_id in _all_unit_ids(m):
        raise AicamError(f"unit {unit_id!r} already exists")
    unit = {"id": unit_id, "description": description, "status": "pending"}
    optional = {"weight": weight, "roles": roles, "timestamp": timestamp, "proposed_by": proposed_by,
                "evidence": evidence, "notes": notes}
    unit.update({k: v for k, v in optional.items() if v is not None and v != []})
    a.setdefault("units", []).append(unit)
    return m, unit_id


def review_unit(manifest: dict, unit_id: str, *, decision, reviewer, rationale=None, weight=None,
                allocation=None, reason=None) -> dict:
    """Record a human decision on a unit: accept, exclude, or reopen as pending."""
    _require_valid(manifest)
    m = copy.deepcopy(manifest)
    _, u = _unit(m, unit_id)
    reviewers = {c["id"] for c in m["contributors"] if c["type"] == "human"}
    if reviewer not in reviewers:
        raise AicamError(f"reviewer {reviewer!r} is not a registered human contributor")
    if decision == "accept":
        if not rationale:
            raise AicamError("accepting a unit requires --rationale")
        if weight is not None:
            u["weight"] = weight
        if allocation is not None:
            u["allocation_bp"] = allocation
        if "weight" not in u or "allocation_bp" not in u:
            raise AicamError("accepting a unit requires a weight and an allocation (--weight, --allocation)")
        u["status"] = "accepted"
        u["review"] = {"status": "approved", "reviewer": reviewer, "rationale": rationale}
        u.pop("exclusion_reason", None)
    elif decision == "exclude":
        if not reason:
            raise AicamError("excluding a unit requires --reason")
        u["status"] = "excluded"
        u["exclusion_reason"] = reason
        u["review"] = {"status": "approved", "reviewer": reviewer, "rationale": rationale or reason}
    elif decision == "reopen":
        u["status"] = "pending"
        u.pop("review", None)
        u.pop("exclusion_reason", None)
    else:
        raise AicamError(f"unknown decision {decision!r}")
    return m


def approve(manifest: dict, *, reviewers, date, coauthor_review, human_responsibility, level=None, final=False) -> dict:
    """Record human approval of the current revision. All attestations must be explicit."""
    if not (coauthor_review and human_responsibility):
        raise AicamError("approval requires both --attest-coauthor-review and --attest-human-responsibility")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date or ""):
        raise AicamError("approval requires --date YYYY-MM-DD")
    if not reviewers:
        raise AicamError("approval requires at least one --reviewer")
    _require_valid({**manifest, "approval": {"status": "pending"}, "publication_state": "draft"})
    m = copy.deepcopy(manifest)
    if level is not None:
        m["documentation_level"] = level
    if final:
        m["publication_state"] = "final"
    _require_valid({**m, "approval": {"status": "pending"}, "publication_state": "draft"})
    humans = {c["id"] for c in m["contributors"] if c["type"] == "human"}
    unknown = [r for r in reviewers if r not in humans]
    if unknown:
        raise AicamError(f"reviewers must be registered human contributors: {', '.join(unknown)}")
    m["approval"] = {
        "status": "approved",
        "reviewers": list(reviewers),
        "date": date,
        "attestations": {"coauthor_review": True, "human_responsibility": True},
        "manifest_sha256": manifest_sha256(m),
    }
    return m


# --- proposal import --------------------------------------------------------------------


def proposal_files(path: Path) -> list:
    path = Path(path)
    if path.is_dir():
        return sorted(p for p in path.iterdir() if p.suffix == ".json" and p.is_file())
    return [path]


def import_proposals(manifest: dict, paths: list) -> tuple:
    """Import proposals as pending units. Returns (manifest, imported ids, skipped ids).

    All proposals are validated first; any error aborts the whole import. Re-importing
    an identical proposal is a no-op; a different proposal with an existing ID fails.
    """
    _require_valid(manifest)
    m = copy.deepcopy(manifest)
    problems, proposals = [], []
    for p in paths:
        try:
            data = jsonio.load(p)
        except AicamError as exc:
            problems.append(str(exc))
            continue
        issues = validate_proposal(data)
        if issues:
            problems += [f"{p}: {i}" for i in issues]
        else:
            proposals.append((p, data))
    if problems:
        raise AicamError("proposal validation failed; nothing imported:\n" + "\n".join(f"  {x}" for x in problems))

    contributors = {c["id"]: c for c in m["contributors"]}
    units = {u["id"]: u for a in m["activities"] for u in a.get("units", [])}
    imported, skipped = [], []
    for p, prop in proposals:
        pid, digest = prop["proposal_id"], sha256_of(prop)
        if pid in units:
            if units[pid].get("proposal_sha256") == digest:
                skipped.append(pid)
                continue
            raise AicamError(f"{p}: unit ID {pid!r} already exists with different content; nothing imported")
        pc = prop["contributor"]
        existing = contributors.get(pc["id"])
        if existing is None:
            entry = {"id": pc["id"], "type": pc["type"], "label": pc["label"]}
            if pc["type"] == "ai":
                entry.update({k: pc[k] for k in ("runtime", "provider", "model")})
            m["contributors"].append(entry)
            contributors[pc["id"]] = entry
        elif existing["type"] != pc["type"] or any(existing.get(k) != pc[k] for k in ("runtime", "provider", "model")):
            raise AicamError(
                f"{p}: contributor {pc['id']!r} differs from the registered identity "
                "(type/runtime/provider/model); reconcile the manifest or the proposal first; nothing imported"
            )
        unit = {"id": pid, "description": prop["description"], "status": "pending", "roles": prop["roles"],
                "proposed_by": pc["id"], "origin_notes": prop["origin_notes"], "evidence": prop["evidence"]}
        for src, dst in (("suggested_weight", "suggested_weight"), ("timestamp", "timestamp"),
                         ("output_ref", "output_ref"), ("uncertainty", "notes")):
            if src in prop:
                unit[dst] = prop[src]
        unit["proposal_sha256"] = digest
        _activity(m, prop["activity"]).setdefault("units", []).append(unit)
        units[pid] = unit
        imported.append(pid)
    return m, imported, skipped


def activity_config_note(manifest: dict, activity_id: str) -> str | None:
    a = _activity(manifest, activity_id)
    if not (a["status"] == "applicable" and a.get("mode") == "units"):
        return f"note: {activity_id} is not applicable/units; pending units there must be resolved before final output"
    return None

