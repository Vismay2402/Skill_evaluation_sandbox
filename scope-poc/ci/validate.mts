// CI check for the Scope POC: validates the skill, scenarios and criteria with Scope's own code.
// Usage (from a microsoft/scope checkout): pnpm --dir apps/cli exec tsx scope-poc/ci/validate.mts <scope-repo> <sandbox-repo>
import { readFileSync, readdirSync } from "fs";
import { join } from "path";

const [scopeRepo, sandbox] = process.argv.slice(2);
const poc = join(sandbox, "scope-poc");
const { parseSkillMd } = await import(join(scopeRepo, "packages/shared/src/skills/skill-parser.ts"));
const { validateSkillFrontmatter } = await import(join(scopeRepo, "packages/shared/src/skills/skill-validator.ts"));
const { resolveScenarioAndPersona } = await import(join(scopeRepo, "apps/cli/src/config-loader.ts"));

let failed = false;
const skill = "aws-lambda-python-standards";
const parsed = parseSkillMd(readFileSync(join(sandbox, "skills", skill, "SKILL.md"), "utf8"));
const v = validateSkillFrontmatter(parsed.frontmatter ?? parsed, skill);
console.log(`skill ${skill}: ${v.valid ? "valid" : "INVALID"}`, v.errors, v.warnings);
if (!v.valid) failed = true;

const criteriaIds = new Set<string>();
for (const f of readdirSync(join(poc, "criteria"))) {
  for (const m of readFileSync(join(poc, "criteria", f), "utf8").matchAll(/^id:\s*(\S+)/gm)) criteriaIds.add(m[1]);
}
for (const f of readdirSync(join(poc, "scenarios"))) {
  const s = resolveScenarioAndPersona(join(poc, "scenarios", f), undefined, undefined);
  const missing = s.criteria.filter((c: string) => !criteriaIds.has(c));
  console.log(`scenario ${f}: ${s.criteria.length} criteria${missing.length ? `, MISSING ${missing.join(", ")}` : ""}`);
  if (!s.task || missing.length) failed = true;
}
process.exit(failed ? 1 : 0);
