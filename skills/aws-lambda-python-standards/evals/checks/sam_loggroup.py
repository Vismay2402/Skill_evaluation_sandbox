"""Rule 7: an explicit AWS::Logs::LogGroup with RetentionInDays: 30 for every function."""
from _lambda import outputs, template, functions, finish

p, tpl = template(outputs())
if not tpl or "__error__" in tpl:
    finish(["no parseable template.yaml"], "")
res = tpl.get("Resources") or {}
groups = [v for v in res.values() if isinstance(v, dict) and v.get("Type") == "AWS::Logs::LogGroup"]
fns = functions(tpl)
problems = []
if len(groups) < max(1, len(fns)):
    problems.append(f"{len(groups)} log group(s) for {len(fns)} function(s)")
bad = [g for g in groups if str((g.get("Properties") or {}).get("RetentionInDays")) != "30"]
if bad:
    problems.append(f"{len(bad)} log group(s) without RetentionInDays: 30")
finish(problems, f"{len(groups)} log group(s), 30-day retention")
