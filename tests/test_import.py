import copy
import json

import pytest
from conftest import EXAMPLES, activity, manifest_with

from aicam import workflow
from aicam.jsonio import AicamError

PROPOSALS = EXAMPLES / "documented" / "proposals"


def proposal(**over):
    p = json.loads((PROPOSALS / "P-codex-20261201-impl.json").read_text())
    p.update(over)
    return p


def base():
    return manifest_with({"analysis": {"human-team": 10000}})


def test_import_creates_pending_units_and_registers_agents(write_json):
    m, imported, skipped = workflow.import_proposals(base(), workflow.proposal_files(PROPOSALS))
    assert len(imported) == 7 and skipped == []
    units = {u["id"]: u for a in m["activities"] for u in a["units"]}
    u = units["P-codex-20261201-impl"]
    assert u["status"] == "pending" and "weight" not in u and u["suggested_weight"] == 5
    assert "allocation_bp" not in u and "review" not in u
    # Imported into activities that are not_applicable in this manifest: allowed, still pending.
    assert activity(m, "implementation")["status"] == "not_applicable"


def test_reimport_is_idempotent():
    files = workflow.proposal_files(PROPOSALS)
    m, _, _ = workflow.import_proposals(base(), files)
    again, imported, skipped = workflow.import_proposals(m, files)
    assert imported == [] and len(skipped) == 7 and again == m


def test_conflicting_id_fails(write_json):
    m, _, _ = workflow.import_proposals(base(), [write_json("a.json", proposal())])
    changed = write_json("b.json", proposal(description="Something else"))
    with pytest.raises(AicamError, match="already exists with different content"):
        workflow.import_proposals(m, [changed])


def test_contributor_identity_conflict_fails(write_json):
    m = base()
    m["contributors"][2]["provider"] = "Someone else"  # 'codex' registered with a different provider
    with pytest.raises(AicamError, match="differs from the registered identity"):
        workflow.import_proposals(m, [write_json("a.json", proposal())])


@pytest.mark.parametrize("field,value", [
    ("allocation_bp", {"codex": 10000}),
    ("weight", 5),
    ("review", {"status": "approved", "reviewer": "human-team", "rationale": "x"}),
    ("approval", {"status": "approved"}),
    ("status", "accepted"),
])
def test_proposal_cannot_smuggle_final_credit_or_approval(write_json, field, value):
    with pytest.raises(AicamError, match="proposal validation failed"):
        workflow.import_proposals(base(), [write_json("a.json", proposal(**{field: value}))])


def test_one_invalid_proposal_aborts_whole_import(write_json):
    good = write_json("good.json", proposal())
    bad = write_json("bad.json", proposal(proposal_id="P2", activity="literature_review"))
    m = base()
    before = copy.deepcopy(m)
    with pytest.raises(AicamError):
        workflow.import_proposals(m, [good, bad])
    assert m == before


def test_duplicate_keys_in_proposal_rejected(tmp_path):
    p = tmp_path / "dup.json"
    p.write_text('{"spec_version": "0.1.0", "spec_version": "0.1.0"}')
    with pytest.raises(AicamError, match="duplicate JSON object key"):
        workflow.import_proposals(base(), [p])
