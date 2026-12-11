"""Command-line interface. Exit codes: 0 success, 1 validation/refused operation, 2 usage error.

Commands that modify the manifest: init, contributor add, activity, add, import, review,
approve. All other commands only read it. Output written to stdout never touches files.
"""

import argparse
import sys
from pathlib import Path

from aicam import __version__, jsonio, workflow
from aicam.jsonio import AicamError
from aicam.models import ACTIVITY_IDS, CLAIMABLE_LEVELS, ESTIMATE_METHODS, MODES, ROLES, STATUSES, SUPPORTED_SPEC_VERSIONS, UNIT_METHODS
from aicam.render import RENDERERS
from aicam.report import build_report
from aicam.validation import errors, validate


def _manifest_arg(p: argparse.ArgumentParser) -> None:
    p.add_argument("--manifest", type=Path, default=workflow.DEFAULT_MANIFEST,
                   help="manifest path (default: .aicam/manifest.json)")


def _output_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--output", type=Path, help="write to this file instead of stdout")
    p.add_argument("--force", action="store_true", help="allow --output to overwrite an existing file")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aicam",
        description="AI Contribution Attribution Methodology (AICAM): record, validate and report AI contributions to research.",
    )
    parser.add_argument("--version", action="version",
                        version=f"aicam {__version__} (specification versions: {', '.join(SUPPORTED_SPEC_VERSIONS)})")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    p = sub.add_parser("init", help="create .aicam/ with a blank draft manifest and agent instructions")
    p.add_argument("--dir", type=Path, default=Path("."), help="project directory (default: current directory)")

    p = sub.add_parser("contributor", help="register or list contributors")
    csub = p.add_subparsers(dest="action", required=True, metavar="ACTION")
    pa = csub.add_parser("add", help="register a contributor")
    _manifest_arg(pa)
    pa.add_argument("--id", required=True)
    pa.add_argument("--type", required=True, choices=["human", "ai"])
    pa.add_argument("--label", required=True)
    pa.add_argument("--runtime", help="AI agent/runtime or interface, e.g. 'Claude Code'")
    pa.add_argument("--provider", help="model provider, if known")
    pa.add_argument("--model", help="exact model identifier, only if actually known")
    pa.add_argument("--notes")
    pa.add_argument("--differentiation", help="required when two AI contributors share runtime/provider/model")
    pl = csub.add_parser("list", help="list contributors")
    _manifest_arg(pl)

    p = sub.add_parser("activity", help="set an activity's status, mode, method and explanations")
    _manifest_arg(p)
    p.add_argument("activity_id", choices=ACTIVITY_IDS, metavar="ACTIVITY")
    p.add_argument("--status", required=True, choices=STATUSES)
    p.add_argument("--mode", choices=MODES)
    p.add_argument("--method", choices=sorted(set(ESTIMATE_METHODS + UNIT_METHODS)))
    p.add_argument("--denominator", help="what the shares are shares of")
    p.add_argument("--rationale", help="required for not_applicable / not_assessed")
    p.add_argument("--allocation", help="estimate mode: e.g. 'human-team=70%%,claude=20%%,unknown=10%%' or basis points")
    p.add_argument("--clear-allocation", action="store_true", help="explicitly discard an existing direct allocation")

    p = sub.add_parser("add", help="add a pending contribution unit")
    _manifest_arg(p)
    p.add_argument("--activity", required=True, choices=ACTIVITY_IDS)
    p.add_argument("--description", required=True)
    p.add_argument("--id", dest="unit_id", help="unit ID (default: next CU-NNN)")
    p.add_argument("--weight", type=int)
    p.add_argument("--role", action="append", choices=ROLES)
    p.add_argument("--timestamp")
    p.add_argument("--proposed-by", help="registered contributor who proposed the unit")
    p.add_argument("--evidence", action="append", metavar="KIND:AVAILABILITY:REF",
                   help="evidence reference, e.g. 'commit:private:3f2a9c1' (repeatable)")
    p.add_argument("--notes")

    p = sub.add_parser("import", help="validate proposals (file or directory) and import them as pending units")
    _manifest_arg(p)
    p.add_argument("path", type=Path)

    p = sub.add_parser("review", help="record a human decision on a unit")
    _manifest_arg(p)
    p.add_argument("unit_id", metavar="UNIT")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--accept", action="store_const", const="accept", dest="decision")
    g.add_argument("--exclude", action="store_const", const="exclude", dest="decision")
    g.add_argument("--reopen", action="store_const", const="reopen", dest="decision")
    p.add_argument("--reviewer", required=True, help="registered human contributor making the decision")
    p.add_argument("--rationale")
    p.add_argument("--weight", type=int)
    p.add_argument("--allocation", help="e.g. 'human-team=20%%,codex=80%%' or basis points")
    p.add_argument("--reason", help="required with --exclude")

    p = sub.add_parser("approve", help="record human approval of the current manifest revision")
    _manifest_arg(p)
    p.add_argument("--reviewer", action="append", required=True, dest="reviewers")
    p.add_argument("--date", required=True, help="approval date, YYYY-MM-DD")
    p.add_argument("--attest-coauthor-review", action="store_true", help="all co-authors reviewed the attribution")
    p.add_argument("--attest-human-responsibility", action="store_true", help="human authors take responsibility for the work")
    p.add_argument("--level", choices=CLAIMABLE_LEVELS, help="declare the achieved documentation level")
    p.add_argument("--final", action="store_true", help="also set publication_state to final (must then be final-eligible)")

    p = sub.add_parser("validate", help="validate the manifest")
    _manifest_arg(p)
    p.add_argument("--final", action="store_true", help="also require final-output eligibility")

    p = sub.add_parser("report", help="calculate the publication-safe JSON report")
    _manifest_arg(p)
    _output_args(p)
    p.add_argument("--final", action="store_true", help="fail unless the manifest is final-eligible")

    p = sub.add_parser("render", help="render the human-readable statement")
    _manifest_arg(p)
    p.add_argument("--format", required=True, choices=sorted(RENDERERS))
    _output_args(p)
    p.add_argument("--final", action="store_true", help="fail unless the manifest is final-eligible")
    return parser


def _emit(text: str, output: Path | None, force: bool) -> None:
    if output is None:
        sys.stdout.write(text)
    else:
        jsonio.write_atomic(output, text, overwrite=force)
        print(f"wrote {output}", file=sys.stderr)


def _save(path: Path, manifest: dict, before: dict) -> None:
    warnings = workflow.save(path, manifest)
    for w in warnings:
        print(w, file=sys.stderr)
    if before["approval"]["status"] == "approved" and manifest["approval"] == before["approval"]:
        print("note: the recorded approval no longer matches this revision; re-run 'aicam approve'", file=sys.stderr)


def run(args) -> int:
    cmd = args.command
    if cmd == "init":
        for path in workflow.init(args.dir):
            print(f"created {path}")
        print("Next: register contributors (aicam contributor add) and configure activities (aicam activity).")
        print("Agent instructions are in .aicam/AGENTS.md; copy or reference them from your agent's own")
        print("instruction file (e.g. AGENTS.md or CLAUDE.md). aicam init never edits those files.")
        return 0

    m = workflow.load(args.manifest)
    if cmd == "contributor" and args.action == "list":
        errs = errors(validate(m))
        if errs:
            for e in errs:
                print(e)
            return 1
        for c in m["contributors"]:
            ident = "" if c["type"] == "human" else " | ".join(c.get(k) or "unspecified" for k in ("runtime", "provider", "model"))
            print(f"{c['id']}\t{c['type']}\t{c['label']}\t{ident}")
        return 0
    if cmd == "contributor":
        new = workflow.add_contributor(m, id=args.id, type=args.type, label=args.label, runtime=args.runtime,
                                       provider=args.provider, model=args.model, notes=args.notes,
                                       differentiation=args.differentiation)
        _save(args.manifest, new, m)
        print(f"registered contributor {args.id}")
        return 0
    if cmd == "activity":
        alloc = workflow.parse_allocation(args.allocation) if args.allocation else None
        new = workflow.configure_activity(m, args.activity_id, status=args.status, mode=args.mode, method=args.method,
                                          denominator=args.denominator, rationale=args.rationale, allocation=alloc,
                                          clear_allocation=args.clear_allocation)
        _save(args.manifest, new, m)
        print(f"updated activity {args.activity_id}")
        return 0
    if cmd == "add":
        new, uid = workflow.add_unit(m, activity=args.activity, description=args.description, unit_id=args.unit_id,
                                     weight=args.weight, roles=args.role, timestamp=args.timestamp,
                                     proposed_by=args.proposed_by, notes=args.notes,
                                     evidence=[workflow.parse_evidence(e) for e in args.evidence or []])
        _save(args.manifest, new, m)
        print(f"added pending unit {uid}")
        note = workflow.activity_config_note(new, args.activity)
        if note:
            print(note, file=sys.stderr)
        return 0
    if cmd == "import":
        new, imported, skipped = workflow.import_proposals(m, workflow.proposal_files(args.path))
        if imported:
            _save(args.manifest, new, m)
        for uid in imported:
            print(f"imported pending unit {uid}")
        unit_activity = {u["id"]: a["id"] for a in new["activities"] for u in a.get("units", [])}
        for aid in sorted({unit_activity[u] for u in imported}):
            note = workflow.activity_config_note(new, aid)
            if note:
                print(note, file=sys.stderr)
        for uid in skipped:
            print(f"skipped {uid} (identical proposal already imported)")
        return 0
    if cmd == "review":
        alloc = workflow.parse_allocation(args.allocation) if args.allocation else None
        new = workflow.review_unit(m, args.unit_id, decision=args.decision, reviewer=args.reviewer,
                                   rationale=args.rationale, weight=args.weight, allocation=alloc, reason=args.reason)
        _save(args.manifest, new, m)
        print(f"unit {args.unit_id}: {dict(accept='accepted', exclude='excluded', reopen='reopened')[args.decision]}")
        return 0
    if cmd == "approve":
        new = workflow.approve(m, reviewers=args.reviewers, date=args.date, coauthor_review=args.attest_coauthor_review,
                               human_responsibility=args.attest_human_responsibility, level=args.level, final=args.final)
        for w in workflow.save(args.manifest, new):
            print(w, file=sys.stderr)
        print(f"approved revision {new['approval']['manifest_sha256']}")
        return 0
    if cmd == "validate":
        issues = validate(m, final=args.final)
        for i in issues:
            print(i)
        if errors(issues):
            return 1
        print("valid" + (" and final-eligible" if args.final or m["publication_state"] == "final" else " (draft rules)"))
        return 0
    if cmd in ("report", "render"):
        report = build_report(m, require_final=args.final)
        text = jsonio.dumps(report) if cmd == "report" else RENDERERS[args.format](report)
        _emit(text, args.output, args.force)
        return 0
    raise AssertionError(cmd)


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except AicamError as exc:
        print(f"aicam: error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"aicam: error: {exc}", file=sys.stderr)
        return 1
