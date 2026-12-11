#!/bin/sh
# Regenerates all example outputs with the CLI. Data is synthetic.
# Uses the installed `aicam` command; set AICAM="python -m aicam" and PYTHON to override.
set -eu
cd "$(dirname "$0")"
AICAM=${AICAM:-aicam}
export AICAM

# Estimated (AICAM-1): the Appendix A matrix, entered as direct author estimates.
M="--manifest estimated/manifest.json"
$AICAM approve $M --reviewer human-team --date 2026-12-11 \
  --attest-coauthor-review --attest-human-responsibility --level AICAM-1 --final
$AICAM validate $M --final
$AICAM report $M --final --output estimated/expected-report.json --force
$AICAM render $M --final --format latex --output estimated/statement.tex --force
$AICAM render $M --final --format markdown --output estimated/statement.md --force
$AICAM render $M --final --format text --output estimated/statement.txt --force

# Documented (AICAM-2): rebuilt from scratch from proposals and human review decisions.
sh documented/build.sh
