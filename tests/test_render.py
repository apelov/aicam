import re
import shutil
import subprocess

import pytest
from conftest import EXAMPLES, ROOT, activity, manifest_with, unit, units_activity

from aicam import jsonio
from aicam.render import render_latex, render_markdown, render_text, tex
from aicam.report import build_report

EVIL = r"Ev\il {Lab} $x$ & #1 50% a_b ^c ~d \input{/etc/passwd} \end{document}"


def edge_manifest():
    contributors = [{"id": "human-team", "type": "human", "label": "Human authors"}]
    for n in range(6):
        contributors.append({"id": f"agent-{n}", "type": "ai", "label": f"Agent {n}", "runtime": f"Runtime {n}",
                             "provider": None, "model": None, "notes": "Unknown model."})
    contributors[1]["label"] = "A very long agent label that keeps going " * 3 + EVIL
    contributors.append({"id": "muller", "type": "ai", "label": "Müller-Ångström Agent", "runtime": "Café",
                         "provider": None, "model": None, "notes": "Unknown model."})
    m = manifest_with({
        "conceptualization": {"human-team": 9800, "agent-0": 100, "unknown": 100},
        "methodology": {"unknown": 10000},
        "implementation": {"agent-0": 2000, "agent-1": 2000, "agent-2": 2000, "agent-3": 2000, "agent-4": 1000,
                           "agent-5": 500, "muller": 500},
    }, contributors=contributors)
    activity(m, "writing").update({"status": "not_assessed", "rationale": "Not assessed in this pilot."})
    m["coverage_note"] = "Writing was not assessed."
    m["limitations"] = ["Edge-case fixture " + EVIL]
    return m


def test_edge_rendering_states():
    text = render_text(build_report(edge_manifest()))
    assert "N/A" in text and "Not assessed" in text
    assert "0%*" in text and "positive share below reporting resolution" in text
    assert "DRAFT" in text
    flat = " ".join(text.split()).lower()
    assert "coverage incomplete" in flat and "unknown provenance" in flat


def test_zero_ai_mix_message():
    text = render_markdown(build_report(manifest_with({"analysis": {"human-team": 10000}})))
    assert "No attributed AI contribution" in text


def test_tex_escaping_blocks_injection():
    out = tex(EVIL)
    for raw in (r"\input", r"\end{document}", "$x$", " 50%", "a_b"):
        assert raw not in out
    bare = re.sub(r"\\text[a-z]+\{\}", "", out)  # drop the escape macros themselves
    assert re.search(r"(?<!\\)[#$%&_{}]", bare) is None  # every special character is escaped
    assert r"\textbackslash{}input" in out and r"\$x\$" in out and r"\%" in out


def test_outputs_are_deterministic():
    m = edge_manifest()
    for fn in (render_text, render_markdown, render_latex):
        assert fn(build_report(m)) == fn(build_report(m))
    assert jsonio.dumps(build_report(m)) == jsonio.dumps(build_report(m))


def test_examples_match_committed_outputs():
    for name in ("estimated", "documented"):
        d = EXAMPLES / name
        report = build_report(jsonio.load(d / "manifest.json"), require_final=True)
        assert jsonio.dumps(report) == (d / "expected-report.json").read_text(encoding="utf-8"), name
        assert render_latex(report) == (d / "statement.tex").read_text(encoding="utf-8"), name


def test_public_outputs_exclude_private_and_restricted_evidence():
    m = jsonio.load(EXAMPLES / "documented" / "manifest.json")
    private_refs = [e["ref"] for a in m["activities"] for u in a["units"] for e in u.get("evidence", [])
                    if e["availability"] in ("private", "restricted")]
    assert private_refs
    report = build_report(m)
    outputs = [jsonio.dumps(report), render_text(report), render_markdown(report), render_latex(report)]
    for ref in private_refs:
        assert all(ref not in o for o in outputs), ref
    assert report["publication_mode"] == "public" and "not the full audit record" in report["notice"]
    # Public evidence is listed.
    assert "synthetic-runs-0001-0040" in jsonio.dumps(report)


def test_draft_vs_final_labels():
    m = jsonio.load(EXAMPLES / "estimated" / "manifest.json")
    assert "DRAFT" not in render_text(build_report(m))
    m["publication_state"] = "draft"
    assert "DRAFT, not approved for publication" in render_text(build_report(m))


# --- LaTeX compilation (skipped when the engine or class is not installed) ---------------

def _compile(tmp_path, engine, main_tex, files):
    if not shutil.which(engine):
        pytest.skip(f"{engine} not installed")
    for name, content in files.items():
        (tmp_path / name).write_text(content, encoding="utf-8")
    (tmp_path / "main.tex").write_text(main_tex, encoding="utf-8")
    for _ in range(2):  # second pass settles page references (acmart)
        proc = subprocess.run([engine, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "main.tex"],
                              cwd=tmp_path, capture_output=True, text=True, timeout=180)
    log = (tmp_path / "main.log").read_text(encoding="utf-8", errors="replace")
    assert proc.returncode == 0, log[-3000:]
    # Horizontal overflow means the statement does not fit the column. (Overfull \vbox
    # warnings during \output come from class page balancing, e.g. acmart's last page,
    # and also occur with plain text; see docs/decisions.md.)
    assert "Overfull \\hbox" not in log, [line for line in log.splitlines() if "Overfull" in line]
    return log


def _class_available(cls):
    if not shutil.which("kpsewhich"):
        return False
    return subprocess.run(["kpsewhich", f"{cls}.cls"], capture_output=True, text=True).stdout.strip() != ""


@pytest.mark.parametrize("paper", ["paper.tex", "paper-twocolumn.tex", "paper-ieeetran.tex", "paper-acmart.tex"])
@pytest.mark.parametrize("example", ["estimated", "documented"])
def test_examples_compile_with_pdflatex(tmp_path, paper, example):
    src = (EXAMPLES / "estimated" / paper).read_text()
    for cls in ("IEEEtran", "acmart"):
        if f"{{{cls}}}" in src and not _class_available(cls):
            pytest.skip(f"{cls}.cls not installed")
    statement = (EXAMPLES / example / "statement.tex").read_text()
    _compile(tmp_path, "pdflatex", src, {"statement.tex": statement})


@pytest.mark.parametrize("engine", ["pdflatex", "lualatex", "xelatex"])
@pytest.mark.parametrize("layout", ["", "twocolumn"])
def test_edge_statement_compiles(tmp_path, engine, layout):
    statement = render_latex(build_report(edge_manifest()))
    main = rf"\documentclass[{layout}]{{article}}\begin{{document}}\input{{statement.tex}}\end{{document}}"
    _compile(tmp_path, engine, main, {"statement.tex": statement})


def test_manual_package_template_compiles(tmp_path):
    files = {"aicam.sty": (ROOT / "latex" / "aicam.sty").read_text(),
             "manual-statement.tex": (ROOT / "templates" / "manual-statement.tex").read_text()}
    main = r"\documentclass[twocolumn]{article}\usepackage{aicam}\begin{document}\input{manual-statement.tex}\end{document}"
    _compile(tmp_path, "pdflatex", main, files)


def test_units_mode_breakdown_sums_to_displayed_ai():
    units = [unit("A", 5, {"human-team": 2000, "codex": 8000}), unit("B", 1, {"claude": 10000})]
    report = build_report(units_activity(manifest_with({}), "implementation", "importance", units))
    d = next(a for a in report["activities"] if a["id"] == "implementation")["display"]
    assert sum(v["pp"] for v in d["by_ai_contributor"].values()) == d["ai"]["pp"] == 85


def test_package_layout_matches_generated_layout():
    sty = (ROOT / "latex" / "aicam.sty").read_text()
    generated = render_latex(build_report(manifest_with({"analysis": {"human-team": 10000}})))
    for token in (r"\parbox[t]{0.42\linewidth}", r"\makebox[0.18\linewidth][r]", r"\hrule height 0.8pt",
                  r"\vskip 3pt minus 2pt", r"\small\raggedright", "AI CONTRIBUTION STATEMENT"):
        assert token in sty and token in generated, token


def test_edge_case_example_is_current():
    d = EXAMPLES / "edge-cases"
    m = jsonio.load(d / "manifest.json")
    assert m == edge_manifest()
    assert render_text(build_report(m)) == (d / "statement.txt").read_text(encoding="utf-8")


def test_reports_conform_to_report_schema():
    from jsonschema import Draft202012Validator

    from aicam.validation import schema

    validator = Draft202012Validator(schema("report"))
    reports = [build_report(edge_manifest()), build_report(manifest_with({}))]
    reports += [build_report(jsonio.load(EXAMPLES / n / "manifest.json")) for n in ("estimated", "documented")]
    for r in reports:
        assert list(validator.iter_errors(r)) == []
