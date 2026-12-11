import copy

import pytest
from conftest import activity, manifest_with, unit, units_activity

from aicam import jsonio, workflow
from aicam.jsonio import AicamError
from aicam.provenance import canonicalize, manifest_sha256
from aicam.validation import errors, validate

BASE = {"analysis": {"human-team": 7000, "claude": 3000}}


def errs(m, final=False):
    return [str(e) for e in errors(validate(m, final=final))]


def has_error(m, text, final=False):
    found = errs(m, final)
    assert any(text in e for e in found), found


def test_valid_draft():
    assert errs(manifest_with(BASE)) == []


@pytest.mark.parametrize("value,text", [
    (-100, "less than the minimum"),
    (3000.0, "non-integer"),
    (True, "is not of type 'integer'"),
])
def test_rejects_bad_allocation_values(value, text):
    has_error(manifest_with({"analysis": {"human-team": 7000, "claude": value}}), text)


def test_rejects_non_summing_and_unregistered():
    has_error(manifest_with({"analysis": {"human-team": 7000, "claude": 2000}}), "must sum to exactly 10000")
    has_error(manifest_with({"analysis": {"human-team": 7000, "gpt": 3000}}), "unregistered contributor id 'gpt'")


def test_duplicate_json_keys_rejected():
    with pytest.raises(AicamError, match="duplicate JSON object key 'claude'"):
        jsonio.loads('{"claude": 1, "claude": 2}')


def test_duplicate_ids():
    m = manifest_with(BASE)
    m["contributors"].append(dict(m["contributors"][0]))
    has_error(m, "duplicate contributor id")
    m = units_activity(manifest_with({}), "implementation", "equal", [unit("U1", 1, {"human-team": 10000}), unit("U1", 1, {"human-team": 10000})])
    has_error(m, "duplicate unit id")


def test_unknown_activity_and_missing_baseline():
    m = manifest_with(BASE)
    activity(m, "writing")["id"] = "literature_review"
    has_error(m, "activities[6].id")


def test_unsupported_version():
    m = manifest_with(BASE, spec_version="0.2.0")
    has_error(m, "unsupported specification version '0.2.0'")


def test_unknown_field_rejected():
    m = manifest_with(BASE)
    m["contributors"][1]["vendor"] = "x"
    has_error(m, "Additional properties are not allowed")


def test_incompatible_modes():
    m = manifest_with(BASE)
    a = activity(m, "analysis")
    a["mode"] = "units"
    a["method"] = "equal"
    has_error(m, "units mode derives the allocation")
    m = manifest_with(BASE)
    activity(m, "analysis")["units"] = [unit("U1", 1, {"human-team": 10000})]
    has_error(m, "estimate mode must not have accepted units")
    m = manifest_with(BASE)
    a = activity(m, "writing")
    a["allocation_bp"] = {"human-team": 10000}
    has_error(m, "must not have an allocation")


def test_invalid_weights():
    m = units_activity(manifest_with({}), "methodology", "importance", [unit("U1", 3, {"human-team": 10000})])
    has_error(m, "importance weighting allows only 1")
    m = units_activity(manifest_with({}), "methodology", "equal", [unit("U1", 2, {"human-team": 10000})])
    has_error(m, "equal weighting requires weight 1")
    m = units_activity(manifest_with({}), "methodology", "measured", [unit("U1", 0, {"human-team": 10000})])
    has_error(m, "less than the minimum of 1")


def test_pending_units_allowed_anywhere_but_block_final():
    m = manifest_with(BASE)
    activity(m, "writing")["units"] = [{"id": "P1", "description": "Draft", "status": "pending"}]
    assert errs(m) == []
    has_error(m, "pending unit must be accepted or excluded", final=True)


def test_empty_units_activity_is_draft_warning_and_final_error():
    m = units_activity(manifest_with(BASE), "writing", "importance", [])
    assert errs(m) == []
    assert any("needs at least one accepted unit" in str(i) for i in validate(m))
    has_error(m, "needs at least one accepted unit", final=True)


def test_exclusion_requires_reason():
    m = units_activity(manifest_with(BASE), "writing", "equal", [unit("U1", 1, {"human-team": 10000}),
                                                                 {"id": "U2", "description": "x", "status": "excluded"}])
    has_error(m, "'exclusion_reason' is a required property")


def test_reviewer_must_be_human():
    u = unit("U1", 1, {"human-team": 10000})
    u["review"]["reviewer"] = "claude"
    has_error(units_activity(manifest_with({}), "writing", "equal", [u]), "reviewer must be a registered human")


def test_relations_self_and_cycles():
    a = unit("A", 1, {"human-team": 10000}, relations=[{"type": "derived_from", "unit": "A"}])
    has_error(units_activity(manifest_with({}), "writing", "equal", [a]), "cannot relate to itself")
    a = unit("A", 1, {"human-team": 10000}, relations=[{"type": "derived_from", "unit": "B"}])
    b = unit("B", 1, {"human-team": 10000}, relations=[{"type": "derived_from", "unit": "A"}])
    has_error(units_activity(manifest_with({}), "writing", "equal", [a, b]), "form a cycle")


def test_duplicate_ai_identity_needs_differentiation():
    m = manifest_with(BASE)
    m["contributors"].append({"id": "claude-2", "type": "ai", "label": "Claude again", "runtime": "Claude Code",
                              "provider": "Anthropic", "model": None})
    has_error(m, "same runtime/provider/model as 'claude'")
    m["contributors"][1]["differentiation"] = "Used for the 2025 pilot"
    m["contributors"][-1]["differentiation"] = "Used for the 2026 study"
    assert errs(m) == []


def test_ai_unspecified_is_reserved():
    m = manifest_with(BASE)
    m["contributors"].append({"id": "ai-unspecified", "type": "ai", "label": "X", "runtime": "Something", "provider": None, "model": None})
    has_error(m, "reserved for an AI contributor with null")


def test_aicam3_not_claimable():
    has_error(manifest_with(BASE, documentation_level="AICAM-3"), "AICAM-3 is defined but not claimable")


def _aicam2():
    units = [
        unit("U1", 5, {"human-team": 6000, "claude": 4000}, evidence=[{"kind": "commit", "ref": "abc", "availability": "private"}]),
        unit("U2", 1, {"unknown": 10000}, evidence=[{"kind": "other", "ref": "none", "availability": "unavailable"}]),
    ]
    m = units_activity(manifest_with({}), "analysis", "importance", units)
    m["documentation_level"] = "AICAM-2"
    return m


def _final(m):
    m = workflow.approve(m, reviewers=["human-team"], date="2026-12-11", coauthor_review=True, human_responsibility=True)
    m["publication_state"] = "final"
    return m


def test_aicam2_prerequisites():
    m = _aicam2()
    assert errs(_final(m), final=True) == []

    bad = copy.deepcopy(m)
    activity(bad, "analysis")["units"][1]["allocation_bp"] = {"human-team": 10000}
    has_error(_final(bad), "must allocate the full 10000 bp to 'unknown'", final=True)

    bad = copy.deepcopy(m)
    activity(bad, "writing").update({"status": "not_assessed"})
    bad["coverage_note"] = "Writing not assessed."
    has_error(_final(bad), "AICAM-2 requires full coverage", final=True)

    bad = copy.deepcopy(m)
    del activity(bad, "analysis")["units"][0]["evidence"]
    has_error(_final(bad), "at least one evidence reference", final=True)


def test_approval_hash_stale_and_state_switch():
    m = _final(manifest_with(BASE, documentation_level="AICAM-1"))
    assert errs(m, final=True) == []
    # publication_state is excluded from the hash: draft <-> final keeps the approval valid.
    m["publication_state"] = "draft"
    assert errs(m, final=False) == []
    m["publication_state"] = "final"
    changed = copy.deepcopy(m)
    activity(changed, "analysis")["allocation_bp"] = {"human-team": 6000, "claude": 4000}
    has_error(changed, "stale")
    retitled = copy.deepcopy(m)
    retitled["project"]["title"] = "Typo fixed"
    has_error(retitled, "stale")


def test_final_requires_level_approval_and_limitations():
    m = manifest_with(BASE, publication_state="final", limitations=[])
    found = errs(m)
    assert any("declared level" in e for e in found)
    assert any("requires human approval" in e for e in found)


def test_missing_model_note_required_in_final():
    m = manifest_with(BASE, documentation_level="AICAM-1")
    del m["contributors"][1]["notes"]
    assert any("model identifier is unspecified" in str(i) and i.severity == "warning" for i in validate(m))
    has_error(_final(m), "model identifier is unspecified", final=True)
    m["contributors"][1]["notes"] = "Model version not recorded by the interface."
    assert errs(_final(m), final=True) == []


def test_granularity_and_resolution_warnings():
    m = manifest_with({"analysis": {"human-team": 7050, "claude": 2950}})
    m["reporting"]["rounding_increment_pp"] = 1
    warnings = [str(i) for i in validate(m) if i.severity == "warning"]
    assert any("false precision" in w for w in warnings)
    assert any("1 pp resolution" in w for w in warnings)


def test_jcs_reference_vectors():
    # RFC 8785 section 3.2.2 (string and literals) and 3.2.3 (property sorting).
    bs, q = chr(92), chr(34)
    string = chr(0x20AC) + "$" + chr(0x0F) + chr(0x0A) + "A'B" + q + bs + bs + q + "/"
    expected_string = q + chr(0x20AC) + "$" + bs + "u000f" + bs + "nA'B" + bs + q + bs * 4 + bs + q + "/" + q
    assert canonicalize({"string": string, "literals": [None, True, False]}) == (
        '{"literals":[null,true,false],"string":' + expected_string + "}"
    )
    names = {chr(0x20AC): "Euro", chr(0x0D): "CR", chr(0xFB33): "Dalet", "1": "One",
             chr(0x1F600): "Emoji", chr(0x80): "Control", chr(0xF6): "o-umlaut"}
    order = list(jsonio.loads(canonicalize(names)))
    assert [names[k] for k in order] == ["CR", "One", "Control", "o-umlaut", "Euro", "Emoji", "Dalet"]
    with pytest.raises(AicamError):
        canonicalize({"x": 1.5})


def test_hash_ignores_approval_and_state_only():
    m = manifest_with(BASE)
    h = manifest_sha256(m)
    assert manifest_sha256({**m, "publication_state": "final", "approval": {"status": "pending", "x": 1}}) == h
    assert manifest_sha256({**m, "scope": "Other"}) != h
