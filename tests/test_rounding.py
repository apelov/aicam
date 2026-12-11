from fractions import Fraction

import pytest
from conftest import manifest_with

from aicam.report import build_report
from aicam.rounding import largest_remainder


def test_thirds_sum_to_100_with_stable_tie_order():
    third = Fraction(100, 3)
    assert largest_remainder([("ai", third), ("human", third), ("unknown", third)], 5) == {"ai": 35, "human": 35, "unknown": 30}
    assert largest_remainder([("ai", third), ("human", third), ("unknown", third)], 1) == {"ai": 34, "human": 33, "unknown": 33}


def test_largest_remainder_wins_over_order():
    # 2.4 / 2.6 increments -> second has the larger remainder.
    assert largest_remainder([("a", Fraction(12)), ("b", Fraction(13)), ("c", Fraction(75))], 5) == {"a": 10, "b": 15, "c": 75}


def test_rejects_inconsistent_input():
    with pytest.raises(ValueError):
        largest_remainder([("a", Fraction(50))], 5)


def test_98_1_1_rounds_to_human_100_with_markers():
    report = build_report(manifest_with({"writing": {"human-team": 9800, "claude": 100, "unknown": 100}}))
    w = next(a for a in report["activities"] if a["id"] == "writing")
    assert w["exact"] == {"ai": "100", "human": "9800", "unknown": "100", "by_ai_contributor": {"claude": "100"}}
    d = w["display"]
    assert (d["ai"]["pp"], d["human"]["pp"], d["unknown"]["pp"]) == (0, 100, 0)
    assert d["ai"]["positive_rounded_to_zero"] and d["unknown"]["positive_rounded_to_zero"]
    assert not d["human"]["positive_rounded_to_zero"]


def test_positive_human_share_below_resolution_is_marked():
    report = build_report(manifest_with({"implementation": {"human-team": 100, "codex": 9900}}))
    d = next(a for a in report["activities"] if a["id"] == "implementation")["display"]
    assert d["human"] == {"pp": 0, "positive_rounded_to_zero": True}
    assert d["ai"]["pp"] == 100


def test_small_mix_share_is_kept_and_marked():
    report = build_report(manifest_with({"writing": {"human-team": 5000, "claude": 4900, "codex": 100}}))
    entries = {e["contributor"]: e for e in report["ai_mix"]["entries"]}
    assert entries["codex"]["display"] == {"pp": 0, "positive_rounded_to_zero": True}  # 2 % of AI credit
    assert sum(e["display"]["pp"] for e in entries.values()) == 100
