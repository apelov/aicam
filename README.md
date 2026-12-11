# AICAM — AI Contribution Attribution Methodology

An open, vendor-neutral way to describe, quantify and disclose substantive AI contributions to a research paper, with a reference implementation. **Experimental (v0.1.0):** not a standard, not a validated measurement instrument, and not endorsed by any publisher.

```text
AI CONTRIBUTION STATEMENT  (AICAM v0.1.0)
AICAM-1 (estimated)

Activity                              AI         Human       Unknown
Conceptualization                    20%           80%            0%
Methodology                          35%           65%            0%
Implementation                       80%           20%            0%
Experimentation                      90%           10%            0%
Analysis & interpretation            40%           60%            0%
Scientific criticism                 60%           40%            0%
Manuscript writing                   55%           45%            0%
Visualization                        75%           25%            0%

AI mix (share of attributed AI credit only, not of the paper; computed
from unrounded values):
Codex 40%; Claude 30%; Mistral 15%; DeepSeek 15%.
```

*Synthetic example* ([`examples/estimated/`](examples/estimated/)). Each row says how much of that activity is credited to AI, humans or unknown origin. The AI mix says how the AI credit divides among systems. Neither number is "the fraction of the paper written by AI".

## Use it without software

Read the one-page [researcher guide](docs/researcher-guide.md), fill in the [manual matrix](templates/manual-matrix.md), and paste the [LaTeX template](templates/manual-statement.tex) (with [`latex/aicam.sty`](latex/aicam.sty)) or the plain-text form into your paper.

## Quick start with the CLI

Requires Python 3.11+. The only runtime dependency is `jsonschema`, and nothing is sent over the network.

```sh
python -m pip install .                 # from this checkout
cd your-paper-project
aicam init                              # .aicam/manifest.json, .aicam/AGENTS.md, .aicam/proposals/
aicam contributor add --id claude --type ai --label Claude --runtime "Claude Code" --provider Anthropic
aicam activity conceptualization --status applicable --mode units --method importance \
  --denominator "Retained scientific ideas weighted 1, 2 or 5"
aicam add --activity conceptualization --description "Proposed adaptive scheduling hypothesis" --weight 5
aicam import .aicam/proposals/          # proposals written by your agents (pending until reviewed)
aicam review CU-001 --accept --reviewer human-team --allocation "human-team=50%,claude=50%" --rationale "..."
aicam validate                          # warnings list what is still missing for a final statement
# ...configure the remaining activities; add limitations (and a coverage_note) in the manifest
aicam approve --reviewer human-team --date 2026-12-11 --attest-coauthor-review --attest-human-responsibility --level AICAM-1 --final
aicam render --format latex --final --output aicam-contribution.tex
```

Then `\input{aicam-contribution.tex}` in your paper. The file needs no packages.

| Command | Writes to the manifest? | Purpose |
|---|---|---|
| `init` | creates it | Blank draft: every activity is "not assessed"; adds agent instructions. Never overwrites. |
| `contributor add` / `list` | yes / no | Register human and AI contributors |
| `activity` | yes | Set status, mode, method, denominator, rationale and direct allocation |
| `add`, `import` | yes | Add pending units, or import agent proposals as pending units |
| `review` | yes | Human decision: accept (weight and shares), exclude (with a reason) or reopen |
| `approve` | yes | Explicit human approval of the exact revision (RFC 8785 hash) |
| `validate [--final]` | no | Shape, references, arithmetic, level and final checks |
| `report`, `render --format latex\|markdown\|text` | no | Publication-safe JSON report and statements. `--output` refuses to overwrite without `--force`. |

All commands accept `--manifest PATH` (default `.aicam/manifest.json`). Run `aicam --help` or `aicam COMMAND --help` for details.

## Using it with agents

To set up a whole project in one step, give a coding agent [`templates/AGENT-SETUP.md`](templates/AGENT-SETUP.md) ("read this and follow it"). The agent installs nothing without asking, runs `aicam init`, registers itself, records a proposal after each substantive task, and builds a draft statement into your paper. It stops at the human-only steps: attribution decisions and approval.

For recording alone, point your agents at [`templates/AGENTS.md`](templates/AGENTS.md); `aicam init` also writes a copy to `.aicam/AGENTS.md`. Agents write one pending proposal file each. They cannot set shares, weights, reviews or approvals; humans decide those.

## Documentation

- [SPECIFICATION.md](SPECIFICATION.md): the normative specification
- [Researcher guide](docs/researcher-guide.md) · [Attribution guide](docs/attribution-guide.md) · [Privacy and security](docs/privacy.md)
- [Pilot protocol](docs/pilot-protocol.md) · [Decisions and open questions](docs/decisions.md)
- Examples: [`estimated`](examples/estimated/) (AICAM-1), [`documented`](examples/documented/) (AICAM-2, built from proposals by `build.sh`), [`edge-cases`](examples/edge-cases/)

## Development

```sh
python -m pip install -e ".[test]"
python -m pytest                       # LaTeX compile tests are skipped when an engine/class is missing
sh examples/build.sh                   # regenerate example outputs
```

## Status and license

AICAM records human judgments. It doesn't prove where an idea came from, doesn't decide authorship, and doesn't replace the AI-use disclosures that venues require.

Code, templates and examples: [MIT](LICENSE). Specification and documentation: [CC BY 4.0](LICENSE-DOCS.md).
