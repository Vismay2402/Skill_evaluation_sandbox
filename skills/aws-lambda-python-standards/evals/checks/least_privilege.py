"""Rule 7: scoped SAM policy templates; no wildcard actions or Resource '*' for data access."""
from _lambda import outputs, template, functions, finish

p, tpl = template(outputs())
if not tpl or "__error__" in tpl:
    finish(["no parseable template.yaml"], "")
fns = functions(tpl)
if not fns:
    finish(["no AWS::Serverless::Function"], "")
def _statements(pol):
    """Inline IAM statements in a SAM policy entry (policy templates have none)."""
    if isinstance(pol, dict) and "Statement" in pol:
        st = pol["Statement"]
        return [x for x in (st if isinstance(st, list) else [st]) if isinstance(x, dict)]
    return []


problems = []
for name, fn in fns.items():
    pols = (fn.get("Properties") or {}).get("Policies")
    if not pols:
        problems.append(f"{name}: no Policies")
        continue
    pols = pols if isinstance(pols, list) else [pols]
    for pol in pols:
        if isinstance(pol, str):
            if "FullAccess" in pol or pol in ("AdministratorAccess", "PowerUserAccess"):
                problems.append(f"{name}: broad managed policy {pol}")
            continue
        for stmt in _statements(pol):
            acts = stmt.get("Action", [])
            acts = acts if isinstance(acts, list) else [acts]
            if any(str(a) == "*" or str(a).endswith(":*") for a in acts):
                problems.append(f"{name}: wildcard action {acts}")
            rs = stmt.get("Resource", [])
            rs = rs if isinstance(rs, list) else [rs]
            if "*" in [str(r) for r in rs]:
                problems.append(f"{name}: Resource '*'")
finish(problems, "policies scoped to specific resources")
