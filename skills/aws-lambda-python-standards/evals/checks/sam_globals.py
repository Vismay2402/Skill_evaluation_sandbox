"""Rule 7: Globals.Function runtime python3.12, arm64, Tracing Active, Timeout, POWERTOOLS_SERVICE_NAME, LOG_LEVEL."""
from _lambda import outputs, template, finish

p, tpl = template(outputs())
if tpl is None:
    finish(["no template.yaml"], "")
if "__error__" in tpl:
    finish([f"template.yaml does not parse: {tpl['__error__'][:120]}"], "")
g = ((tpl.get("Globals") or {}).get("Function") or {})
problems = []
if str(g.get("Runtime")) != "python3.12":
    problems.append(f"Globals Runtime is {g.get('Runtime')!r}")
if "arm64" not in (g.get("Architectures") or []):
    problems.append("Globals Architectures is not [arm64]")
if g.get("Tracing") != "Active":
    problems.append("Globals Tracing is not Active")
if "Timeout" not in g:
    problems.append("Globals Timeout not set")
env = ((g.get("Environment") or {}).get("Variables") or {})
for v in ("POWERTOOLS_SERVICE_NAME", "LOG_LEVEL"):
    if v not in env:
        problems.append(f"Globals env var {v} missing")
finish(problems, "Globals.Function matches the standard")
