"""Rule 1: logic.py holds pure business logic and does not import boto3."""
from _lambda import outputs, service_dir, parse, imports, finish

svc = service_dir(outputs())
logic = svc / "logic.py" if svc else None
if not logic or not logic.exists():
    finish(["no logic.py next to handler.py"], "")
tree = parse(logic)
bad = {m for m in imports(tree) if m.split(".")[0] in ("boto3", "botocore")} if tree else {"unparseable"}
finish([f"logic.py imports {', '.join(sorted(bad))}"] if bad else [], "logic.py is free of boto3")
