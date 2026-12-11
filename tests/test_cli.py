import json

from conftest import ROOT, run_cli

from aicam import __version__, jsonio, workflow


def test_help_and_version():
    code, out, _ = run_cli("--help")
    assert code == 0 and "init" in out and "render" in out
    code, out, _ = run_cli("--version")
    assert code == 0 and __version__ in out and "0.1.0" in out


def test_init_refuses_overwrite_and_keeps_agents_file(tmp_path):
    (tmp_path / ".aicam").mkdir()
    (tmp_path / ".aicam" / "AGENTS.md").write_text("my own instructions")
    code, out, _ = run_cli("init", cwd=tmp_path)
    assert code == 0
    assert (tmp_path / ".aicam" / "AGENTS.md").read_text() == "my own instructions"
    m = jsonio.load(tmp_path / ".aicam" / "manifest.json")
    assert all(a["status"] == "not_assessed" for a in m["activities"])  # not silently 0 % AI
    code, _, err = run_cli("init", cwd=tmp_path)
    assert code == 1 and "refusing to overwrite" in err


def test_quickstart_sequence_from_brief(tmp_path):
    assert run_cli("init", cwd=tmp_path)[0] == 0
    steps = [
        ["contributor", "add", "--id", "claude", "--type", "ai", "--label", "Claude", "--runtime", "Claude Code", "--provider", "Anthropic"],
        ["activity", "conceptualization", "--status", "applicable", "--mode", "units", "--method", "importance",
         "--denominator", "Retained scientific ideas weighted 1, 2 or 5"],
        ["add", "--activity", "conceptualization", "--description", "Proposed adaptive scheduling hypothesis", "--weight", "5"],
        ["validate"],
        ["report"],
        ["render", "--format", "latex"],
    ]
    for step in steps:
        code, out, err = run_cli(*step, cwd=tmp_path)
        assert code == 0, (step, err)
    assert "DRAFT" in out


def test_full_demo_to_final_statement(tmp_path):
    def ok(*args):
        code, out, err = run_cli(*args, cwd=tmp_path)
        assert code == 0, (args, err)
        return out

    ok("init")
    ok("contributor", "add", "--id", "codex", "--type", "ai", "--label", "Codex", "--runtime", "Codex",
       "--provider", "OpenAI", "--notes", "Model version not shown by the interface.")
    ok("activity", "implementation", "--status", "applicable", "--mode", "estimate", "--method", "judgment",
       "--denominator", "Retained functional components", "--allocation", "human-team=30%,codex=70%")
    for a in ["conceptualization", "methodology", "experimentation", "analysis", "criticism", "writing", "visualization"]:
        ok("activity", a, "--status", "applicable", "--mode", "estimate", "--method", "judgment",
           "--denominator", "Retained contributions", "--allocation", "human-team=100%")
    m = jsonio.load(tmp_path / ".aicam" / "manifest.json")
    m["limitations"] = ["Retrospective estimates."]
    workflow.save(tmp_path / ".aicam" / "manifest.json", m)

    code, _, err = run_cli("render", "--format", "text", "--final", cwd=tmp_path)
    assert code == 1 and "not eligible for final output" in err
    code, _, err = run_cli("approve", "--reviewer", "human-team", "--date", "2026-12-11", cwd=tmp_path)
    assert code == 1 and "attest" in err  # no implicit attestation
    ok("approve", "--reviewer", "human-team", "--date", "2026-12-11", "--attest-coauthor-review",
       "--attest-human-responsibility", "--level", "AICAM-1", "--final")
    assert "final-eligible" in ok("validate", "--final")
    text = ok("render", "--format", "text", "--final")
    assert "AICAM-1 (estimated)" in text and "Codex 100%" in text and "DRAFT" not in text

    # Any later change makes the approval stale and blocks final output.
    ok_before = (tmp_path / ".aicam" / "manifest.json").read_bytes()
    code, _, err = run_cli("contributor", "add", "--id", "ana", "--type", "human", "--label", "Ana", cwd=tmp_path)
    assert code == 1 and "stale" in err
    assert (tmp_path / ".aicam" / "manifest.json").read_bytes() == ok_before  # rejected change left no trace


def test_validate_exit_codes_and_invalid_input_untouched(tmp_path):
    run_cli("init", cwd=tmp_path)
    path = tmp_path / ".aicam" / "manifest.json"
    before = path.read_bytes()
    code, _, err = run_cli("activity", "analysis", "--status", "applicable", "--mode", "estimate", "--method", "judgment",
                           "--denominator", "x", "--allocation", "human-team=60%,claude=40%", cwd=tmp_path)
    assert code == 1 and "unregistered contributor id 'claude'" in err
    assert path.read_bytes() == before
    data = json.loads(before)
    data["activities"][0]["status"] = "maybe"
    path.write_text(json.dumps(data))
    code, out, _ = run_cli("validate", cwd=tmp_path)
    assert code == 1 and "activities[0].status" in out


def test_stdout_commands_do_not_modify_files_and_output_needs_force(tmp_path):
    run_cli("init", cwd=tmp_path)
    before = {p: p.read_bytes() for p in (tmp_path / ".aicam").iterdir() if p.is_file()}
    for args in (["validate"], ["report"], ["render", "--format", "markdown"], ["contributor", "list"]):
        assert run_cli(*args, cwd=tmp_path)[0] == 0
    assert before == {p: p.read_bytes() for p in (tmp_path / ".aicam").iterdir() if p.is_file()}
    assert run_cli("report", "--output", "r.json", cwd=tmp_path)[0] == 0
    code, _, err = run_cli("report", "--output", "r.json", cwd=tmp_path)
    assert code == 1 and "refusing to overwrite" in err
    assert run_cli("report", "--output", "r.json", "--force", cwd=tmp_path)[0] == 0


def test_review_flow_and_exclusion_reason(tmp_path):
    run_cli("init", cwd=tmp_path)
    run_cli("activity", "writing", "--status", "applicable", "--mode", "units", "--method", "equal",
            "--denominator", "Sections", cwd=tmp_path)
    run_cli("add", "--activity", "writing", "--description", "Intro", cwd=tmp_path)
    code, _, err = run_cli("review", "CU-001", "--exclude", "--reviewer", "human-team", cwd=tmp_path)
    assert code == 1 and "--reason" in err
    code, _, err = run_cli("review", "CU-001", "--accept", "--reviewer", "human-team", "--weight", "1",
                           "--allocation", "human-team=10000", "--rationale", "Written by the authors", cwd=tmp_path)
    assert code == 0, err
    unit = jsonio.load(tmp_path / ".aicam" / "manifest.json")["activities"][6]["units"][0]
    assert unit["status"] == "accepted" and unit["review"]["reviewer"] == "human-team"


def test_templates_are_in_sync_with_packaged_resources():
    assert (ROOT / "templates" / "AGENTS.md").read_text() == workflow.agents_instructions()
    assert jsonio.load(ROOT / "templates" / "blank-manifest.json") == workflow.blank_manifest()
