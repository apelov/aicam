"""Human-readable statements rendered from a report (SPECIFICATION.md §10).

`statement()` builds one format-neutral model; the text, Markdown and LaTeX
renderers only lay it out, so the three formats cannot diverge in content.
All user-controlled text is escaped for the target format.
"""

import re
import textwrap
from dataclasses import dataclass, field

from aicam.models import ACCOUNTABILITY, CREDIT_NOT_AUTHORSHIP, MARKER_LEGEND, ROUTINE_EXCLUSION

TITLE = "AI Contribution Statement"


@dataclass
class Row:
    label: str
    ai: str
    human: str
    unknown: str
    breakdown: str  # per-activity split of the displayed AI share among AI systems


@dataclass
class Statement:
    version: str
    status: str
    draft: bool
    rows: list
    mix_heading: str
    mix_entries: list  # (label, cell) pairs; empty when there is no AI mix
    mix_message: str
    notes: list = field(default_factory=list)
    systems: str = ""
    marker_main: bool = False  # a 0%* appears in the activity table or the AI mix
    marker_breakdown: bool = False  # a 0%* appears in the per-activity breakdown

    @property
    def mix(self) -> str:
        if not self.mix_entries:
            return self.mix_message + "."
        return "; ".join(f"{label} {cell}" for label, cell in self.mix_entries) + "."


def _cell(display: dict | None, status: str) -> str:
    if status == "not_applicable":
        return "N/A"
    if status == "not_assessed" or display is None:
        return "Not assessed"
    return f"{display['pp']}%" + ("*" if display["positive_rounded_to_zero"] else "")


def _system_description(c: dict) -> str:
    parts = [c["runtime"] or "runtime unspecified", c["provider"] or "provider unspecified", c["model"] or "model unspecified"]
    return f"{c['label']} ({'; '.join(parts)})"


def statement(report: dict) -> Statement:
    labels = {c["id"]: c["label"] for c in report["ai_contributors"]}
    marker_main = marker_breakdown = False
    rows = []
    for a in report["activities"]:
        d = a["display"] or {}
        cells = [_cell(d.get(k), a["status"]) for k in ("ai", "human", "unknown")]
        sub = d.get("by_ai_contributor", {})
        breakdown = ", ".join(f"{labels[j]} {_cell(v, 'applicable')}" for j, v in sub.items())
        # Markers come from the report's flags, never from searching text (labels may contain "*").
        marker_main |= any(d[k]["positive_rounded_to_zero"] for k in ("ai", "human", "unknown") if k in d)
        marker_breakdown |= any(v["positive_rounded_to_zero"] for v in sub.values())
        rows.append(Row(a["label"], *cells, breakdown or ("none" if a["status"] == "applicable" else "")))

    mix = report["ai_mix"]
    mix_entries = [(e["label"], _cell(e["display"], "applicable")) for e in mix["entries"]]
    marker_main |= any(e["display"]["positive_rounded_to_zero"] for e in mix["entries"])
    mix_heading = "AI mix (" + "; ".join(c[0].lower() + c[1:].rstrip(".") for c in mix["caveats"]) + "):"

    level = report["documentation_level"]
    level_text = f"{level} ({report['documentation_level_label']})" if level else "no documentation level declared"
    draft = report["status_label"] == "DRAFT"
    status = f"DRAFT, not approved for publication; target: {level_text}" if draft else level_text

    methods = {a["mode"] for a in report["activities"] if a["exact"] is not None}
    method = {
        frozenset({"estimate"}): "Author estimates",
        frozenset({"units"}): "Reviewed contribution units",
        frozenset({"estimate", "units"}): "Author estimates and reviewed contribution units",
    }.get(frozenset(methods), "No assessed activities")
    notes = [
        f"{method}; equal activity weights; {report['reporting']['rounding_increment_pp']} pp resolution. {ROUTINE_EXCLUSION}",
    ]
    if report["coverage"]["note"]:
        notes.append(f"Coverage: {report['coverage']['note']}")
    notes += [f"Limitation: {x}" for x in report["limitations"]]
    if report["statement_reference"]:
        notes.append(f"Record: {report['statement_reference']}")
    notes.append(ACCOUNTABILITY)

    by_id = {c["id"]: c for c in report["ai_contributors"]}
    systems = ""
    if mix["state"] == "ok":
        systems = f"AI systems ({CREDIT_NOT_AUTHORSHIP}): " + "; ".join(
            _system_description(by_id[e["contributor"]]) for e in mix["entries"]
        ) + "."
        lead = report["ai_lead"]
        if lead:
            systems += f" Designated lead AI contributor: {labels[lead['contributor']]} ({lead['rationale']})."
    return Statement(f"AICAM v{report['spec_version']}", status, draft, rows, mix_heading, mix_entries,
                     mix.get("message", ""), notes, systems, marker_main, marker_breakdown)


# --- plain text ---------------------------------------------------------------------------

_WIDTH = 72


def render_text(report: dict) -> str:
    s = statement(report)
    out = [f"{TITLE.upper()}  ({s.version})", s.status, ""]
    lw = 26
    out.append(f"{'Activity':<{lw}}{'AI':>14}{'Human':>14}{'Unknown':>14}")
    for r in s.rows:
        label_lines = textwrap.wrap(r.label, lw - 1) or [""]
        out.append(f"{label_lines[0]:<{lw}}{r.ai:>14}{r.human:>14}{r.unknown:>14}")
        out += label_lines[1:]
    out.append("")
    out += textwrap.wrap(s.mix_heading, _WIDTH)
    out += textwrap.wrap(s.mix, _WIDTH)
    out.append("")
    out.append("AI share by system within each activity:")
    for r in s.rows:
        if r.breakdown:
            out += textwrap.wrap(f"{r.label}: {r.breakdown}", _WIDTH, subsequent_indent="  ")
    out.append("")
    for n in ([s.systems] if s.systems else []) + s.notes + ([MARKER_LEGEND] if s.marker_main or s.marker_breakdown else []):
        out += textwrap.wrap(n, _WIDTH)
    return "\n".join(out) + "\n"


# --- Markdown -----------------------------------------------------------------------------

# Characters with Markdown meaning in running text and table cells (HTML, emphasis, code,
# links, table pipes, strikethrough, headings).
_MD_SPECIAL = re.compile(r"([\\`*_\[\]|<>~#])")


def md(text: str) -> str:
    return _MD_SPECIAL.sub(r"\\\1", " ".join(text.split()))


def render_markdown(report: dict) -> str:
    s = statement(report)
    out = [f"### {TITLE} ({md(s.version)})", "", f"**{md(s.status)}**", ""]
    out.append("| Activity | AI | Human | Unknown | AI share by system |")
    out.append("|---|---:|---:|---:|---|")
    for r in s.rows:
        out.append(f"| {md(r.label)} | {md(r.ai)} | {md(r.human)} | {md(r.unknown)} | {md(r.breakdown)} |")
    out += ["", f"{md(s.mix_heading)} {md(s.mix)}", ""]
    for n in ([s.systems] if s.systems else []) + s.notes + ([MARKER_LEGEND] if s.marker_main or s.marker_breakdown else []):
        out.append(f"- {md(n)}")
    return "\n".join(out) + "\n"


# --- LaTeX ----------------------------------------------------------------------------------

_TEX_MAP = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "#": r"\#",
    "%": r"\%",
    "_": r"\_",
    "^": r"\textasciicircum{}",
    "~": r"\textasciitilde{}",
    "<": r"\textless{}",
    ">": r"\textgreater{}",
    "|": r"\textbar{}",
    "-": "-{}",  # prevent -- and --- ligatures in user text
}


def tex(text: str) -> str:
    """Escape user-controlled text: no TeX in the input is ever interpreted."""
    text = " ".join(text.split())  # collapse newlines/tabs: no paragraph breaks from input
    return "".join(_TEX_MAP.get(ch, ch) for ch in text)


def _tex_cell(value: str) -> str:
    if value.endswith("*"):
        return tex(value[:-1]) + r"\textsuperscript{*}"
    return tex(value)


def _tex_row(label: str, ai: str, human: str, unknown: str) -> str:
    cells = "".join(rf"\makebox[0.18\linewidth][r]{{{c}}}" for c in (ai, human, unknown))
    return rf"\noindent\parbox[t]{{0.42\linewidth}}{{\raggedright {label}\strut}}\hfill{cells}\par"


def render_latex(report: dict) -> str:
    s = statement(report)
    L = [
        f"% {TITLE}, generated by aicam {report['implementation']['version']} ({s.version}). Do not edit by hand.",
        f"% Manifest SHA-256 (approval hash input): {report['manifest_sha256']}",
        "% Self-contained: needs no packages. Include with \\input{...}.",
        r"\begingroup",
        r"\par\medskip\small\raggedright",
        r"\hrule height 0.8pt\nopagebreak\vskip 3pt minus 2pt",
        rf"\noindent\textbf{{{tex(TITLE.upper())}}}\hfill\mbox{{{tex(s.version)}}}\par\nopagebreak",
        (rf"\noindent\textbf{{{tex(s.status)}}}\par" if s.draft else rf"\noindent {tex(s.status)}\par"),
        # Rows are ordinary lines, not a tabular, so the statement can break between
        # rows across columns and pages instead of forming one unbreakable block.
        r"\nopagebreak\vskip 3pt minus 2pt\hrule\nopagebreak\vskip 2pt minus 1pt",
        _tex_row("Activity", "AI", "Human", "Unknown"),
        r"\nopagebreak\vskip 2pt minus 1pt\hrule\nopagebreak\vskip 2pt minus 1pt",
    ]
    for r in s.rows:
        L.append(_tex_row(tex(r.label), _tex_cell(r.ai), _tex_cell(r.human), _tex_cell(r.unknown)))
    L += [r"\nopagebreak\vskip 2pt minus 1pt\hrule\vskip 3pt minus 2pt"]
    mix = "; ".join(f"{tex(label)} {_tex_cell(cell)}" for label, cell in s.mix_entries) + "." if s.mix_entries else tex(s.mix)
    L.append(rf"\noindent\textbf{{{tex(s.mix_heading)}}} {mix}\par")
    L.append(r"\smallskip\footnotesize")
    for n in ([s.systems] if s.systems else []) + s.notes:
        L.append(rf"\noindent {tex(n)}\par")
    if s.marker_main:  # the LaTeX statement omits the per-activity breakdown
        L.append(rf"\noindent\textsuperscript{{*}}{tex(MARKER_LEGEND[1:])}\par")
    L += [r"\nopagebreak\vskip 3pt minus 2pt\hrule height 0.8pt\smallskip", r"\endgroup"]
    return "\n".join(L) + "\n"


RENDERERS = {"text": render_text, "markdown": render_markdown, "latex": render_latex}
