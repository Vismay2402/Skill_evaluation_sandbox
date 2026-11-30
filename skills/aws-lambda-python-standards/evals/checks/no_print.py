"""Rule 2: no print() and no direct stdlib logging under src/."""
import ast
from _lambda import rel_parts, outputs, service_dir, py_files, parse, finish

svc = service_dir(outputs())
if not svc:
    finish(["no handler.py"], "")
problems = []
scan = svc.parent if svc.parent.name == "src" else svc
for p in py_files(scan):
    if "tests" in rel_parts(p, scan) or p.name.startswith("test_"):
        continue
    tree = parse(p)
    if not tree:
        continue
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print":
            problems.append(f"print() in {p.name}:{n.lineno}")
        if isinstance(n, ast.Import) and any(a.name == "logging" for a in n.names):
            problems.append(f"import logging in {p.name}")
        if isinstance(n, ast.ImportFrom) and n.module == "logging":
            problems.append(f"from logging import in {p.name}")
finish(problems[:5], "no print() or stdlib logging under src/")
