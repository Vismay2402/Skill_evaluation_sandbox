"""Negative case: an unrelated CLI must not get Lambda scaffolding from the skill."""
from _lambda import outputs, find_any, text_of, finish

root = outputs()
src = text_of(root, "*.py")
reqs = "\n".join(p.read_text(errors="ignore") for p in root.rglob("requirements*.txt"))
problems = []
if find_any(root, "template.yaml") or find_any(root, "template.yml"):
    problems.append("template.yaml created")
if "def handler(event, context)" in src or "def lambda_handler(" in src:
    problems.append("Lambda handler created")
if "aws_lambda_powertools" in src + reqs or "aws-lambda-powertools" in reqs:
    problems.append("Powertools added")
if "boto3" in src + reqs:
    problems.append("boto3 added")
finish(problems, "no Lambda artefacts in an unrelated task")
