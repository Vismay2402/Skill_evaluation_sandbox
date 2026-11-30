"""Rule 1: src/<service_name>/ with handler.py, logic.py, config.py and tests/test_logic.py + tests/test_handler.py."""
from _lambda import outputs, service_dir, find, finish

root = outputs(); problems = []
svc = service_dir(root)
if svc is None:
    finish(["no handler.py found"], "")
if not (svc / "handler.py").exists():
    problems.append("entry module is not named handler.py")
if svc.parent.name != "src":
    problems.append(f"entry module is in {svc.relative_to(root) or '.'}, not src/<service_name>/")
for f in ("logic.py", "config.py", "__init__.py"):
    if not (svc / f).exists():
        problems.append(f"missing {f} next to handler.py")
for t in ("test_logic.py", "test_handler.py"):
    if not any(p.parent.name == "tests" for p in find(root, t)):
        problems.append(f"missing tests/{t}")
finish(problems, f"layout ok: {svc.relative_to(root)}")
