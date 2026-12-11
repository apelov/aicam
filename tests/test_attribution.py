from fractions import Fraction

from conftest import EXAMPLES, manifest_with, unit, units_activity

from aicam import jsonio
from aicam.attribution import ai_mix, compute_activities, contributor_types
from aicam.report import build_report

# Appendix A, percentages: human, codex, claude, mistral, deepseek.
APPENDIX_A = {
    "conceptualization": (80, 0, 10, 5, 5),
    "methodology": (65, 5, 15, 5, 10),
    "implementation": (20, 50, 20, 5, 5),
    "experimentation": (10, 70, 10, 5, 5),
    "analysis": (60, 5, 20, 5, 10),
    "criticism": (40, 5, 25, 15, 15),
    "writing": (45, 0, 20, 25, 10),
    "visualization": (25, 45, 15, 10, 5),
}


def test_appendix_a_fixture_shares_and_mix():
    m = jsonio.load(EXAMPLES / "estimated" / "manifest.json")
    results = compute_activities(m)
    for aid, (human, *ai) in APPENDIX_A.items():
        assert results[aid].human == human * 100
        assert results[aid].ai == sum(ai) * 100
        assert results[aid].unknown == 0
    mix = ai_mix(results, contributor_types(m))
    # Independently: column sums 180, 135, 75, 65 over 455.
    assert mix.shares == {
        "codex": Fraction(180 * 10000, 455),
        "claude": Fraction(135 * 10000, 455),
        "mistral": Fraction(75 * 10000, 455),
        "deepseek": Fraction(65 * 10000, 455),
    }
    report = build_report(m)
    shown = [(e["contributor"], e["display"]["pp"]) for e in report["ai_mix"]["entries"]]
    assert shown == [("codex", 40), ("claude", 30), ("mistral", 15), ("deepseek", 15)]


def test_importance_weighted_example():
    ai_shares = [0, 2000, 10000, 5000, 5000]
    units = [unit(f"U{i}", w, {"claude": a, "human-team": 10000 - a}) for i, (w, a) in enumerate(zip([5, 5, 5, 2, 2], ai_shares))]
    m = units_activity(manifest_with({}), "methodology", "importance", units)
    res = compute_activities(m)["methodology"]
    assert res.ai == Fraction(80000, 19)  # ~42.1053 %
    report = build_report(m)
    meth = next(a for a in report["activities"] if a["id"] == "methodology")
    assert meth["exact"]["ai"] == "80000/19"
    assert meth["display"]["ai"]["pp"] == 40  # 42.1 % -> 40 at 5 pp
    assert meth["display"]["human"]["pp"] == 60


def test_direct_and_unit_modes_agree():
    alloc = {"human-team": 5000, "claude": 3000, "unknown": 2000}
    direct = compute_activities(manifest_with({"analysis": alloc}))["analysis"]
    units = [unit("A", 1, {"human-team": 10000}), unit("B", 1, {"claude": 6000, "unknown": 4000})]
    via_units = compute_activities(units_activity(manifest_with({}), "analysis", "equal", units))["analysis"]
    assert direct.shares == via_units.shares
    assert (direct.ai, direct.human, direct.unknown) == (via_units.ai, via_units.human, via_units.unknown)


def test_custom_activity_weights_change_only_the_mix():
    m = manifest_with({"conceptualization": {"claude": 10000}, "methodology": {"codex": 10000}})
    results = compute_activities(m)
    mix = ai_mix(results, contributor_types(m), weights={"conceptualization": 3, "methodology": 1})
    assert mix.shares == {"claude": 7500, "codex": 2500}
    assert results["conceptualization"].ai == 10000 and results["methodology"].ai == 10000


def test_unknown_is_not_renormalized():
    m = manifest_with({"analysis": {"human-team": 5000, "claude": 3000, "unknown": 2000}})
    report = build_report(m)
    a = next(x for x in report["activities"] if x["id"] == "analysis")
    assert {k: a["display"][k]["pp"] for k in ("ai", "human", "unknown")} == {"ai": 30, "human": 50, "unknown": 20}
    assert any("unknown provenance" in c for c in report["ai_mix"]["caveats"])


def test_ai_unspecified_counts_in_ai_mix():
    contributors = [
        {"id": "human-team", "type": "human", "label": "Human authors"},
        {"id": "ai-unspecified", "type": "ai", "label": "Unspecified AI", "runtime": None, "provider": None, "model": None},
    ]
    m = manifest_with({"writing": {"human-team": 6000, "ai-unspecified": 4000}}, contributors=contributors)
    report = build_report(m)
    assert [e["contributor"] for e in report["ai_mix"]["entries"]] == ["ai-unspecified"]
    assert report["ai_mix"]["entries"][0]["display"]["pp"] == 100


def test_all_human_all_unknown_and_empty_states():
    m = manifest_with({"analysis": {"human-team": 10000}, "writing": {"unknown": 10000}})
    report = build_report(m)
    by = {a["id"]: a for a in report["activities"]}
    assert by["analysis"]["exact"]["ai"] == "0" and by["analysis"]["display"]["ai"]["pp"] == 0
    assert by["analysis"]["display"]["ai"]["positive_rounded_to_zero"] is False
    assert by["writing"]["display"]["unknown"]["pp"] == 100
    assert report["ai_mix"]["state"] == "no_ai_credit"
    assert report["ai_mix"]["message"] == "No attributed AI contribution"

    none = build_report(manifest_with({}))
    assert none["ai_mix"]["state"] == "no_assessed_activities"
    assert none["ai_mix"]["message"] == "No assessed activities"


def test_pending_and_excluded_units_do_not_count():
    units = [
        unit("A", 1, {"human-team": 10000}),
        unit("B", 1, {"claude": 10000}, status="pending"),
        unit("C", 1, {"claude": 10000}, status="excluded", exclusion_reason="Unused"),
    ]
    m = units_activity(manifest_with({}), "implementation", "equal", units)
    assert compute_activities(m)["implementation"].ai == 0
