import copy
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

from aicam import cli, workflow
from aicam.models import ACTIVITY_IDS

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def manifest_with(allocations: dict, contributors=None, **extra) -> dict:
    """Draft manifest: given activities in estimate mode, the rest not_applicable."""
    m = workflow.blank_manifest()
    m["contributors"] = contributors or [
        {"id": "human-team", "type": "human", "label": "Human authors"},
        {"id": "claude", "type": "ai", "label": "Claude", "runtime": "Claude Code", "provider": "Anthropic", "model": None,
         "notes": "Model version not recorded."},
        {"id": "codex", "type": "ai", "label": "Codex", "runtime": "Codex", "provider": "OpenAI", "model": None,
         "notes": "Model version not recorded."},
    ]
    m["activities"] = []
    for aid in ACTIVITY_IDS:
        if aid in allocations:
            m["activities"].append({"id": aid, "status": "applicable", "mode": "estimate", "method": "judgment",
                                    "denominator": "Retained contributions", "allocation_bp": allocations[aid], "units": []})
        else:
            m["activities"].append({"id": aid, "status": "not_applicable", "rationale": "Not part of this study.", "units": []})
    m["limitations"] = ["Test fixture."]
    m.update(extra)
    return m


def activity(m: dict, aid: str) -> dict:
    return next(a for a in m["activities"] if a["id"] == aid)


def units_activity(m: dict, aid: str, method: str, units: list) -> dict:
    m = copy.deepcopy(m)
    a = activity(m, aid)
    a.clear()
    a.update({"id": aid, "status": "applicable", "mode": "units", "method": method,
              "denominator": "Retained units", "units": units})
    return m


def unit(uid, weight, alloc, status="accepted", **kw) -> dict:
    u = {"id": uid, "description": f"Unit {uid}", "status": status, "weight": weight, "allocation_bp": alloc}
    if status == "accepted":
        u["review"] = {"status": "approved", "reviewer": "human-team", "rationale": "Test"}
    u.update(kw)
    return u


def run_cli(*args, cwd=None) -> tuple:
    """Run the CLI in-process. Returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    import os

    old = os.getcwd()
    if cwd:
        os.chdir(cwd)
    try:
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = cli.main([str(a) for a in args])
            except SystemExit as exc:  # argparse --help / usage errors
                code = exc.code
    finally:
        os.chdir(old)
    return code, out.getvalue(), err.getvalue()


@pytest.fixture
def write_json(tmp_path):
    def _write(name, obj):
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, indent=2), encoding="utf-8")
        return p

    return _write
