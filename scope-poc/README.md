# Skill POC: `aws-lambda-python-standards`, evaluated two ways

This POC tests one skill, [`skills/aws-lambda-python-standards`](../skills/aws-lambda-python-standards/SKILL.md),
with both evaluators:

| | **skilleval** (this repo's pipeline) | **Microsoft Scope** ([microsoft.github.io/scope](https://microsoft.github.io/scope/)) |
|---|---|---|
| Runs where | GitHub Actions, on the PR (`claude -p`) | Your machine or VM (Docker Compose stack) |
| Agents | Claude (any model in the Run workflow form) | **GitHub Copilot and Claude Code** side by side |
| Compares | with skill vs without skill, per model | with skill vs without skill, per agent |
| Grading | Deterministic check scripts + grader agent | Scope's Judge (LLM over workspace + tool-call history) |
| Output | `report.pdf`, verdict, human approval gate | Portal reports + `results/summary.md` scorecard |
| Answers | "Is this skill worth keeping on Claude?" | "Does it work on Copilot too, and is it found without being asked?" |

The skill encodes team standards no agent follows by default: a `src/<svc>/` layout with a boto3-free
`logic.py`, Powertools logging, a frozen `config.py`, a fixed error envelope, SQS partial batches, arm64 +
X-Ray + 30-day log groups, least-privilege IAM and moto tests. Every rule is objectively checkable, so any
difference between with-skill and without-skill runs comes from the skill and not from the model's general
knowledge.

## 1. skilleval: runs on the PR, no setup

Opening the PR that adds `skills/aws-lambda-python-standards/` starts **Actions → Skill evaluation**
automatically. It runs 4 cases with and without the skill:

| Case | Prompt mentions the standards? | Checks |
|---|---|---|
| `orders-api-explicit` | Yes | 11 rule checks (scripts) + behaviour (grader) |
| `payments-sqs-implicit` | No: does the description pull the skill in? | 8 rule checks incl. partial batch + behaviour |
| `csv-s3-implicit` | No | 7 rule checks incl. least privilege on S3 + behaviour |
| `photo-renamer-cli` | Unrelated: must **not** trigger | no Lambda artefacts + behaviour |

There are also 12 trigger queries (`evals/trigger_evals.json`) for description accuracy. The rule checks are
static (AST, regex, YAML) in `skills/aws-lambda-python-standards/evals/checks/`. `tests/test_lambda_checks.py`
proves each one passes a compliant project and fails a naive one.

To demo: open the PR → **Checks → Skill evaluation** → wait for `report.pdf` and the summary comment → approve in
the `skill-eval-approval` environment → results are committed and **Skill approval check** turns green.

The release manifest (`distribution/aws-lambda-python-standards.yaml`) has `channels: []`, so the skill is
evaluated but never distributed.

## 2. Microsoft Scope: Copilot vs Claude Code, skill on/off

**Matrix:** `copilot-no-skill`, `copilot-skill`, `claude-code-no-skill`, `claude-code-skill`. Profile versions
and the skill commit are pinned, and only the skill varies.
**Tasks:** `scenarios/` (same four task shapes as above). **Criteria:** `criteria/`, 24 in total:

- `skl_*`: was the skill loaded? (the Judge reads tool calls)
- `std_*`: one per rule
- `fn_*`: does the code still work?
- `neg_*`: did the skill stay out of the unrelated task?

**Volume:** 80 runs per round, or 40 with Copilot only.

> Scope reads skills from the repo's **default branch**, so merge the skill to `main` before running this part.
> Scope's docs list skills as Copilot-only, but the worker code at the pinned commit also installs them into
> `.claude/skills` for Claude Code. The smoke test in step 2 confirms it on your build.

```bash
# 1. Scope stack (separate checkout)
git clone https://github.com/microsoft/scope.git ~/code/scope && cd ~/code/scope
corepack enable && pnpm install --frozen-lockfile
echo "ANTHROPIC_API_KEY=sk-ant-..." >> .env.local          # Claude Code worker
gh auth login                                             # account with a Copilot seat (Copilot worker + Judge)
GITHUB_TOKEN="$(gh auth token)" pnpm docker:dev:all       # Portal: pnpm open:portal

# 2. This kit
cd <this repo>/scope-poc
cp poc.env.example poc.env                 # set SCOPE_REPO, COPILOT_MODEL, CLAUDE_MODEL
bash scripts/01_setup.sh                   # project, criteria, skill import+pin, 4 profiles
RUNS_PER_PROFILE=1 bash scripts/02_run_matrix.sh smoke s1_api_explicit
#   In the Portal, open a *-skill run: the log shows "Installed N skill path(s) to workspace",
#   and the tool calls show the agent reading .claude/skills/... or .copilot/skills/...

# 3. Round 1 and scorecard
bash scripts/02_run_matrix.sh round1
python3 scripts/04_analyze.py --round round1      # -> results/summary.md, runs.csv, rules.csv

# 4. Improve the skill and run round 2 (baseline profiles stay pinned)
#    edit skills/aws-lambda-python-standards/SKILL.md, merge to main
bash scripts/03_new_skill_version.sh
bash scripts/02_run_matrix.sh round2
python3 scripts/04_analyze.py
```

The scorecard (`results/summary.md`) has three sections:

1. **Skill uplift per task and agent:** standards off → on, functional off → on, trigger rate, reference-file
   reads and token overhead
2. **False triggers** on the unrelated task
3. **Rule by rule,** flagging any rule still under 80% with the skill on. These are the fixes for the next
   SKILL.md revision

### Decision bars (suggested)

| Question | Bar |
|---|---|
| Changes behaviour? | Standards uplift ≥ +40 pts on every positive task |
| Found without being asked? | Trigger rate ≥ 90% on the two implicit tasks |
| Stays out when irrelevant? | 100% on the negative task |
| Keeps code correct? | Functional rate doesn't drop by more than one run |
| Works on both agents? | Copilot and Claude Code both meet the bars |
| Judge trustworthy? | ≥ 90% agreement on a 20% human spot-check |

## Files

```
skills/aws-lambda-python-standards/        the skill + skilleval evals (cases, trigger queries, check scripts)
distribution/aws-lambda-python-standards.yaml   manifest, no channels (POC only)
tests/test_lambda_checks.py, tests/fixtures/lambda_checks/   check-script self-tests
scope-poc/criteria, scenarios               Scope criteria (24) and tasks (4)
scope-poc/scripts                           setup, run matrix, new skill version, analyse
scope-poc/ci/validate.mts                   used by .github/workflows/scope-poc-validate.yml
```
