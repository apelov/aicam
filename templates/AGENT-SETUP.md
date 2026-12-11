# AICAM setup instructions for a coding agent

Give this file (or its URL) to your coding agent with: "Read this and follow it for this project."

---

This research project reports AI contributions with AICAM v0.1.0 (AI Contribution Attribution Methodology). Follow these steps. Steps marked **HUMAN** are decisions only the researchers may make: prepare them, then stop and ask. Never perform them yourself.

## 1. Set up (once)

1. Check whether `aicam` is available (`aicam --version`). If not, ask the researcher before installing anything. Do not install software without permission.
2. If `.aicam/manifest.json` does not exist, run `aicam init`. Never overwrite an existing manifest.
3. Make the recording instructions persistent: add one line to this project's agent instruction file (`CLAUDE.md`, `AGENTS.md` or equivalent), creating it if needed:
   `Follow the AI contribution recording instructions in .aicam/AGENTS.md.`
   Show the researcher the change. Do not alter other content in that file.
4. Register yourself if you are not listed (`aicam contributor list`):
   `aicam contributor add --id <short-id> --type ai --label <name> --runtime "<your agent/interface>" --provider <provider>`
   Add `--model <exact id>` only if you actually know it; otherwise give `--notes "Model version not reported by the interface."` Never guess a model.
5. Tell the researcher the human authors must be registered too (`aicam contributor add --type human ...`), or that the default `human-team` will be used.

## 2. While working (every session)

- Follow `.aicam/AGENTS.md`. After each substantive research task (an idea, a method, code, an experiment run, an analysis, a critique, a substantial passage or figure), write **one pending proposal** to `.aicam/proposals/<proposal_id>.json`. Skip routine edits, formatting and proofreading.
- Record what came from the humans or other agents. Use evidence references (file paths, commit IDs, run IDs), not raw prompts or unpublished data.
- Never edit `.aicam/manifest.json` by hand, and never write shares, weights, reviews or approvals.

## 3. Before the paper is finished

1. Run `aicam import .aicam/proposals/` and `aicam validate`. Fix only technical errors in your own proposals; report everything else.
2. **HUMAN:** prepare, but do not run, the decisions the researchers must make, as a checklist:
   - each activity's status and denominator (`aicam activity ...`): applicable, N/A or not assessed;
   - accept or exclude each pending unit, with weight and shares (`aicam review ...`);
   - limitations, and a coverage note if any activity stays not assessed;
   - the documentation level (AICAM-1 or AICAM-2).
3. Render a draft and include it in the paper:
   `aicam render --format latex --output aicam-contribution.tex --force`
   Add `\input{aicam-contribution.tex}` near the acknowledgements or author-contribution section (ask where if unclear). It needs no LaTeX packages and will say DRAFT until approved.
4. **HUMAN:** after all co-authors have reviewed the attribution, the researchers run `aicam approve --reviewer <id> --date <YYYY-MM-DD> --attest-coauthor-review --attest-human-responsibility --level <AICAM-1|AICAM-2> --final`. Never run this yourself, even if asked to "finish everything"; explain that approval is a human attestation.
5. After approval, regenerate the final statement:
   `aicam render --format latex --final --output aicam-contribution.tex --force`
   and confirm the paper compiles.

## Rules

- You record and prepare; humans attribute and approve.
- If anything above conflicts with the researchers' instructions or the venue's AI-disclosure policy, ask.
- The statement complements, and does not replace, the venue's required AI-use disclosure.
