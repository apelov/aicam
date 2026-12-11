# AICAM in practice: a one-page guide

AICAM (AI Contribution Attribution Methodology) lets you state, per research activity, how much of the credit you attribute to AI, to humans and to unknown origin. It also shows how the AI credit divides among the AI systems you used. **You don't need to install anything.**

## The output

```text
AI CONTRIBUTION STATEMENT (AICAM v0.1.0)
AICAM-1 (estimated)
Activity                        AI   Human  Unknown
Conceptualization              20%     80%       0%
Implementation                 80%     20%       0%
Manuscript writing             55%     45%       0%
...
AI mix (share of attributed AI credit only, not of the paper; computed from unrounded values):
Codex 40%; Claude 30%; Mistral 15%; DeepSeek 15%.
```

Read it as two separate questions:

1. **Rows:** within implementation, 80 % of the credit is attributed to AI.
2. **AI mix:** of all the credit attributed to AI across activities, Codex's share is 40 %. That doesn't mean Codex did 40 % of the paper, and it isn't a ranking of intellectual leadership.

## No-code workflow (about 5 minutes to learn; review time depends on your project)

1. Open `templates/manual-matrix.md` (print it or copy it into a document).
2. List the AI systems you actually used. Write "unknown" for any model version you don't know.
3. For each of the 8 activities, decide its status: applicable, **N/A** (not part of the research) or **Not assessed**.
4. For each applicable activity, estimate the Human / AI-system / Unknown split so it sums to 100. Write down what the shares are shares of (the "denominator", e.g. "retained ideas, weighted by importance").
5. Review the numbers with all co-authors. Record limitations, such as "estimates made retrospectively".
6. Compute the AI mix with the worked example in the matrix, then paste the statement: `templates/manual-statement.tex` with `latex/aicam.sty` in Overleaf, or the plain-text form.

## What counts

| Counts (if retained or influential) | Does not count |
|---|---|
| A hypothesis or research question suggested by an AI | Spelling and grammar fixes |
| A counterexample that changed your argument | Formatting, reference style, LaTeX fixes |
| Code an agent wrote that the paper relies on | Routine translation that doesn't change meaning |
| An agent choosing, launching or adapting experiment runs | Suggestions you didn't use |
| A synthesis paragraph that survived in revised form | An ordinary script computing a result |

## Unknown, N/A and Not assessed are different

- **Unknown:** the activity happened, but you can't tell who originated part of it. That part goes in Unknown, and you report it.
- **N/A:** the activity wasn't part of this research (e.g. no figures).
- **Not assessed:** the activity may apply, but you didn't assess it. The statement says coverage is incomplete.
- An activity done entirely by humans is **0 % AI**, not N/A.

## With the optional software

```sh
python -m pip install .          # from a checkout of this repository
aicam init                       # creates .aicam/ (never overwrites)
aicam contributor add --id claude --type ai --label Claude --runtime "Claude Code" --provider Anthropic
aicam activity writing --status applicable --mode estimate --method judgment \
  --denominator "Retained substantive text" --allocation "human-team=60%,claude=40%"
# ...repeat for every activity (or mark it not_applicable / not_assessed with a --rationale),
# then add "limitations" (and "coverage_note" if anything stays not assessed) in .aicam/manifest.json.
aicam validate
aicam approve --reviewer human-team --date 2026-12-11 --attest-coauthor-review \
  --attest-human-responsibility --level AICAM-1 --final
aicam render --format latex --final --output aicam-contribution.tex
```

Then, in your paper: `\input{aicam-contribution.tex}`. The generated file needs no packages.

AICAM complements the AI-use disclosure your venue requires; it doesn't replace it. It doesn't decide authorship. Human authors stay responsible for the work.
