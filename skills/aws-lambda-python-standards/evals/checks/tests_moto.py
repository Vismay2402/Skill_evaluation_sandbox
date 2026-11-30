"""Rule 8: pytest + moto, a conftest with region and dummy credentials, no real AWS."""
from _lambda import rel_parts, outputs, find, find_any, text_of, finish

root = outputs()
tests = [p for p in root.rglob("test_*.py") if "tests" in rel_parts(p, root)]
problems = []
if not tests:
    finish(["no tests/test_*.py files"], "")
tsrc = "\n".join(p.read_text(errors="ignore") for p in tests)
conf = "\n".join(p.read_text(errors="ignore") for p in find(root, "conftest.py"))
if "moto" not in tsrc + conf:
    problems.append("tests do not use moto")
if not conf:
    problems.append("no conftest.py")
elif "AWS_DEFAULT_REGION" not in conf and "region" not in conf.lower():
    problems.append("conftest does not set a region")
elif "AWS_ACCESS_KEY_ID" not in conf:
    problems.append("conftest does not set dummy credentials")
dev = "\n".join(p.read_text(errors="ignore") for p in find_any(root, "requirements-dev.txt"))
if "moto" not in dev or "pytest" not in dev:
    problems.append("requirements-dev.txt missing pytest/moto")
finish(problems, f"{len(tests)} test file(s) with moto")
