"""Rule 3: env vars read only in config.py, into a frozen dataclass, failing fast."""
import ast
from _lambda import rel_parts, outputs, service_dir, py_files, parse, finish

svc = service_dir(outputs())
cfg = svc / "config.py" if svc else None
if not cfg or not cfg.exists():
    finish(["no config.py next to handler.py"], "")
src = cfg.read_text(errors="ignore")
tree = parse(cfg)
problems = []
frozen = False
for n in ast.walk(tree) if tree else []:
    if isinstance(n, ast.ClassDef):
        for d in n.decorator_list:
            if "dataclass" in ast.unparse(d) and "frozen=True" in ast.unparse(d):
                frozen = True
if not frozen:
    problems.append("config.py has no @dataclass(frozen=True)")
if "os.environ" not in src and "getenv" not in src:
    problems.append("config.py does not read environment variables")
if not any(k in src for k in ("raise", "KeyError", "os.environ[")):
    problems.append("config.py does not fail fast on a missing variable")
scan = svc.parent if svc.parent.name == "src" else svc
for p in py_files(scan):
    if "tests" in rel_parts(p, scan) or p.name.startswith(("test_", "conftest")):
        continue
    if p.name != "config.py" and ("os.environ" in p.read_text(errors="ignore") or "getenv(" in p.read_text(errors="ignore")):
        problems.append(f"{p.name} reads the environment directly")
finish(problems, "config.py frozen dataclass, sole reader of env vars")
