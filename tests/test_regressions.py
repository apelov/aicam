"""Regression tests for defects found by an independent adversarial review (Gemini 4 Neon via agy, 2026-12-11)."""

import json
import shutil
import subprocess

import pytest
from conftest import manifest_with, run_cli, unit, units_activity

from aicam import jsonio, workflow
from aicam.jsonio import AicamError
from aicam.render import render_latex, render_text, statement
from aicam.report import build_report
from aicam.validation import errors, validate, validate_proposal

BASE = {"analysis": {"human-team": 7000, "claude": 3000}}


def errs(m, final=False):
    return [str(e) for e in errors(validate(m, final=final))]


@pytest.mark.parametrize("mutate", [
    lambda m: m["contributors"].append({"id": "unknown\n", "type": "ai", "label": "X", "runtime": "R", "provider": "P", "model": "M"}),
    lambda m: m["contributors"].__setitem__(1, {**m["contributors"][1], "id": "claude\n"}),
    lambda m: m.__setitem__("approval", {"status": "approved", "reviewers": ["human-team"], "date": "2026-12-11\n",
                                         "attestations": {"coauthor_review": True, "human_responsibility": True},
                                         "manifest_sha256": "a" * 64 + "\n"}),
])
def test_trailing_newline_does_not_bypass_patterns(mutate):
    m = manifest_with(BASE)
    mutate(m)
    assert any("does not match" in e for e in errs(m))


def test_trailing_newline_proposal_id_rejected():
    from conftest import EXAMPLES
    p = jsonio.load(EXAMPLES / "documented" / "proposals" / "P-codex-20261201-impl.json")
    p["proposal_id"] += "\n"
    assert validate_proposal(p)


@pytest.mark.parametrize("bad", ["\x00", "\x07", "\x1b[31m", "\x7f", "\ud800"])
def test_control_characters_and_surrogates_rejected(bad):
    m = manifest_with(BASE, limitations=[f"Test {bad} control"])
    assert any("control characters" in e for e in errs(m))


def test_tab_and_newline_allowed_in_free_text_and_collapsed_in_latex():
    m = manifest_with(BASE, limitations=["Line one\nline two\twith tab"])
    assert errs(m) == []
    assert "Line one line two with tab" in render_latex(build_report(m))


def test_unsafe_integers_rejected_without_crash():
    m = manifest_with(BASE, extensions={"big": 2**53})
    assert any("safe range" in e for e in errs(m))
    approved = workflow.approve(manifest_with(BASE), reviewers=["human-team"], date="2026-12-11",
                                coauthor_review=True, human_responsibility=True)
    approved["extensions"] = {"big": 2**60}
    assert any("safe range" in e for e in errs(approved))  # no exception from hashing


def test_huge_integer_literal_is_a_clean_error(tmp_path):
    p = tmp_path / "m.json"
    p.write_text('{"x": ' + "9" * 5000 + "}")
    code, _, err = run_cli("validate", "--manifest", p)
    assert code == 1 and "aicam: error" in err and "Traceback" not in err


def test_human_proposal_with_runtime_rejected():
    from conftest import EXAMPLES
    p = jsonio.load(EXAMPLES / "documented" / "proposals" / "P-codex-20261201-impl.json")
    p["contributor"] = {"id": "bob", "type": "human", "label": "Bob", "runtime": "Claude Code", "provider": None, "model": None}
    assert any("human contributors must have null" in str(i) for i in validate_proposal(p))


def test_human_proposal_imports_twice_idempotently(tmp_path):
    from conftest import EXAMPLES
    p = jsonio.load(EXAMPLES / "documented" / "proposals" / "P-codex-20261201-impl.json")
    p["contributor"] = {"id": "bob", "type": "human", "label": "Bob", "runtime": None, "provider": None, "model": None}
    f1, f2 = tmp_path / "1.json", tmp_path / "2.json"
    f1.write_text(json.dumps(p))
    f2.write_text(json.dumps({**p, "proposal_id": "P-2"}))
    m, _, _ = workflow.import_proposals(manifest_with(BASE), [f1])
    m, imported, _ = workflow.import_proposals(m, [f2])
    assert imported == ["P-2"]


def test_marker_legend_not_triggered_by_label_asterisk():
    contributors = [
        {"id": "human-team", "type": "human", "label": "Human authors"},
        {"id": "codex", "type": "ai", "label": "Codex*Pro 100%*Edition", "runtime": "Codex", "provider": "OpenAI",
         "model": None, "notes": "n"},
    ]
    report = build_report(manifest_with({"analysis": {"human-team": 5000, "codex": 5000}}, contributors=contributors))
    s = statement(report)
    assert not s.marker_main and not s.marker_breakdown
    tex = render_latex(report)
    assert "positive share below" not in tex and "positive share below" not in render_text(report)
    assert r"100\%*Edition" in tex and r"100\%\textsuperscript{*}Edition" not in tex  # label printed verbatim


def test_latex_legend_only_for_markers_it_shows():
    # Breakdown-only marker: AI 5 % shown, Claude 0.1 % inside it -> 0%* in the breakdown only.
    m = manifest_with({"analysis": {"human-team": 9500, "codex": 490, "claude": 10}, "writing": {"claude": 10000}})
    report = build_report(m)
    s = statement(report)
    assert s.marker_breakdown and not s.marker_main
    assert "positive share below" not in render_latex(report)  # LaTeX omits the breakdown
    assert "positive share below" in render_text(report)


def test_add_weight_zero_rejected(tmp_path):
    run_cli("init", cwd=tmp_path)
    code, _, err = run_cli("add", "--activity", "writing", "--description", "x", "--weight", "0", cwd=tmp_path)
    assert code == 1 and "minimum of 1" in err


@pytest.mark.parametrize("content,args", [
    ("{}", ["contributor", "list"]),
    ("[]", ["approve", "--reviewer", "human-team", "--date", "2026-12-11", "--attest-coauthor-review", "--attest-human-responsibility"]),
    ("[]", ["validate"]),
])
def test_malformed_manifest_root_is_a_clean_error(tmp_path, content, args):
    p = tmp_path / "m.json"
    p.write_text(content)
    code, out, err = run_cli(*args, "--manifest", p)
    assert code == 1 and "Traceback" not in err


def test_contributor_list_refuses_invalid_manifest(tmp_path):
    p = tmp_path / "m.json"
    p.write_text("{}")
    code, out, err = run_cli("contributor", "list", "--manifest", p)
    assert code == 1 and "error: $.spec_version" in out


def test_schema_conformance_gaps_closed():
    m = manifest_with(BASE)
    for k in ("runtime", "provider", "model"):
        del m["contributors"][1][k]
    assert any("'runtime' is a required property" in e for e in errs(m))

    m = manifest_with(BASE)
    m["contributors"][0].update({"runtime": None, "provider": None, "model": None})
    assert any("must not have runtime" in e for e in errs(m))

    m = manifest_with(BASE)
    m["approval"] = {"status": "pending", "reviewers": ["human-team"]}
    assert errs(m)

    m = workflow.approve(manifest_with(BASE), reviewers=["human-team"], date="2026-12-11",
                         coauthor_review=True, human_responsibility=True)
    m["approval"]["date"] = "2026-99-99"
    assert any("calendar date" in e for e in errs(m))

    m = manifest_with(BASE)
    next(a for a in m["activities"] if a["id"] == "writing").update({"mode": "estimate", "method": "judgment"})
    assert any("must not have a mode" in e for e in errs(m))


def test_report_counter_and_method_note_and_weight_order():
    u = unit("U1", 1, {"claude": 10000}, evidence=[{"kind": "other", "ref": "none", "availability": "unavailable"}])
    m = units_activity(manifest_with({}), "writing", "equal", [u])
    m["activities"].reverse()  # input order must not leak into the report
    m["activities"].append(m["activities"].pop(0))
    report = build_report(m)
    w = next(a for a in report["activities"] if a["id"] == "writing")
    assert w["units"]["accepted_without_available_evidence"] == 1

    empty = units_activity(manifest_with({}), "writing", "equal", [])
    assert "No assessed activities;" in render_text(build_report(empty))

    two = build_report(manifest_with({"writing": {"claude": 10000}, "conceptualization": {"claude": 10000}}))
    assert list(two["reporting"]["activity_weights"]["weights"]) == ["conceptualization", "writing"]


def test_long_derived_from_chain_has_no_recursion_error():
    n = 3000
    units = [unit(f"U-{i:04d}", 1, {"human-team": 10000},
                  relations=[{"type": "derived_from", "unit": f"U-{i - 1:04d}"}] if i else []) for i in range(n)]
    units.reverse()
    m = units_activity(manifest_with({}), "writing", "equal", units)
    assert errs(m) == []
    units[-1]["relations"] = [{"type": "derived_from", "unit": f"U-{n - 1:04d}"}]  # close the loop
    assert any("form a cycle" in e for e in errs(units_activity(manifest_with({}), "writing", "equal", units)))


@pytest.mark.skipif(not shutil.which("pdflatex"), reason="pdflatex not installed")
def test_hostile_text_compiles(tmp_path):
    hostile = r"\input{x} \write18{rm} \def\a{b} $ & # % { } ~ ^ < > | -- --- ` ' é ü \\"
    m = manifest_with(BASE, limitations=[hostile])
    m["project"]["title"] = hostile
    (tmp_path / "s.tex").write_text(render_latex(build_report(m)))
    (tmp_path / "main.tex").write_text(r"\documentclass{article}\begin{document}\input{s.tex}\end{document}")
    proc = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "main.tex"],
                          cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0
