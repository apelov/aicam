#!/bin/sh
# Rebuilds the documented (AICAM-2) example from scratch using only the CLI.
# All data is synthetic. Run from anywhere: sh examples/documented/build.sh
# Uses the installed `aicam` command; set AICAM="python -m aicam" and PYTHON to override.
set -eu
cd "$(dirname "$0")"
AICAM=${AICAM:-aicam}
PYTHON=${PYTHON:-python3}  # must be able to import aicam
M="--manifest manifest.json"

rm -f manifest.json statement.tex statement.md statement.txt expected-report.json
cp ../../templates/blank-manifest.json manifest.json

# Contributors (agents in the proposals are registered automatically on import).
$AICAM contributor add $M --id ana --type human --label "Ana Müller"
$AICAM contributor add $M --id raj --type human --label "Raj Patel"

# Activity configuration: every baseline activity is assessed (AICAM-2 needs full coverage).
for a in conceptualization methodology implementation criticism writing; do
  $AICAM activity $a $M --status applicable --mode units --method importance \
    --denominator "Retained contributions weighted 1 (minor), 2 (substantial) or 5 (fundamental)"
done
$AICAM activity experimentation $M --status applicable --mode units --method measured \
  --denominator "Simulation runs in the final results (1 run = weight 1)"
$AICAM activity analysis $M --status applicable --mode units --method equal \
  --denominator "Retained analytical results, equally weighted"
$AICAM activity visualization $M --status not_applicable \
  --rationale "The paper contains no figures; results are reported in tables."

# Agent proposals become pending units.
$AICAM import $M proposals/

# Units recorded by the authors.
$AICAM add $M --id CU-H01 --activity conceptualization --description "Adaptive scheduling hypothesis" \
  --role originated --evidence "file:private:notes/2026-11-hypothesis.md"
$AICAM add $M --id CU-H02 --activity conceptualization --description "Burst-tolerance research question, refined from an AI suggestion" \
  --role extended --evidence "conversation:private:session-2026-11-20" --evidence "file:private:notes/2026-11-questions.md"
$AICAM add $M --id CU-H03 --activity methodology --description "Queueing model and evaluation design" \
  --role originated --evidence "file:private:notes/design.md"
$AICAM add $M --id CU-H04 --activity experimentation --description "Baseline runs executed manually" \
  --role executed --evidence "run:public:synthetic-runs-baseline-01-10"
$AICAM add $M --id CU-H05 --activity analysis --description "Statistical comparison of schedulers" \
  --role originated --evidence "file:restricted:analysis/compare.ipynb"
$AICAM add $M --id CU-H06 --activity analysis --description "Interpretation of tail-latency results" \
  --role extended --evidence "conversation:private:session-2026-12-08"
$AICAM add $M --id CU-H07 --activity analysis --description "Sensitivity argument recovered from an unlogged discussion" \
  --evidence "other:unavailable:no record kept"
$AICAM add $M --id CU-H08 --activity criticism --description "Authors' internal review of threats to validity" \
  --role reviewed --evidence "file:private:notes/review.md"
$AICAM add $M --id CU-H09 --activity writing --description "Introduction, results and discussion sections" \
  --role drafted --evidence "file:private:paper/main.tex"

# Human review decisions (weights and shares are human judgments).
R="--reviewer ana"
$AICAM review $M CU-H01 --accept $R --weight 5 --allocation "ana=60%,raj=40%" --rationale "Hypothesis formed by the authors"
$AICAM review $M CU-H02 --accept $R --weight 2 --allocation "ana=50%,claude=50%" --rationale "Question proposed by Claude, reframed by Ana"
$AICAM review $M CU-H03 --accept $R --weight 5 --allocation "raj=100%" --rationale "Model designed by Raj"
$AICAM review $M P-claude-20261203-method --accept $R --weight 2 --allocation "raj=40%,claude=60%" --rationale "Backoff formulation suggested by Claude, parameterised by Raj"
$AICAM review $M P-codex-20261201-impl --accept $R --weight 5 --allocation "raj=20%,codex=80%" --rationale "Codex wrote the harness to the authors' design"
$AICAM review $M P-claude-20261204-helpers --accept $R --weight 1 --allocation "claude=100%" --rationale "Minor helper code, written by Claude"
$AICAM review $M P-codex-20261206-gpu --exclude $R --reason "Abandoned prototype; not used in the paper and led to no retained insight"
$AICAM review $M P-codex-20261202-runs --accept $R --weight 40 --allocation "codex=100%" --rationale "Codex selected, launched and monitored these 40 runs"
$AICAM review $M CU-H04 --accept $R --weight 10 --allocation "ana=100%" --rationale "Baseline runs executed by Ana"
$AICAM review $M CU-H05 --accept $R --weight 1 --allocation "ana=100%" --rationale "Analysis by Ana"
$AICAM review $M CU-H06 --accept $R --weight 1 --allocation "ana=50%,claude=50%" --rationale "Interpretation developed jointly in discussion"
$AICAM review $M CU-H07 --accept $R --weight 1 --allocation "unknown=100%" --rationale "Origin cannot be reconstructed; no record kept"
$AICAM review $M P-claude-20261205-critique --accept $R --weight 2 --allocation "ana=30%,claude=70%" --rationale "Counterexample found by Claude, checked by Ana"
$AICAM review $M CU-H08 --accept $R --weight 2 --allocation "raj=100%" --rationale "Threats-to-validity review by Raj"
$AICAM review $M CU-H09 --accept $R --weight 5 --allocation "ana=70%,raj=30%" --rationale "Drafted by the authors"
$AICAM review $M P-claude-20261207-related --accept $R --weight 2 --allocation "ana=40%,claude=60%" --rationale "Synthesis drafted by Claude, revised by Ana"

# Project metadata, then explicit human approval of this exact revision.
$PYTHON - <<'PY'
import json
from aicam import jsonio, workflow
m = jsonio.load("manifest.json")
m["project"] = {"title": "Synthetic example: adaptive scheduling study", "id": "example-documented"}
m["limitations"] = [
    "Synthetic, illustrative data; this is not a real research paper.",
    "Importance weights are author judgments; model identifiers were not recorded.",
]
for c in m["contributors"]:
    if c["type"] == "ai":
        c["notes"] = "Synthetic example: model version not recorded."
workflow.save(__import__("pathlib").Path("manifest.json"), m)
PY

$AICAM approve $M --reviewer ana --reviewer raj --date 2026-12-11 \
  --attest-coauthor-review --attest-human-responsibility --level AICAM-2 --final
$AICAM validate $M --final
$AICAM report $M --final --output expected-report.json
$AICAM render $M --final --format latex --output statement.tex
$AICAM render $M --final --format markdown --output statement.md
$AICAM render $M --final --format text --output statement.txt
