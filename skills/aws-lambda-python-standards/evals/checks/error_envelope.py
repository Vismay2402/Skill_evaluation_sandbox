"""Rule 5: {"error": {"code", "message", "request_id"}} envelope, INTERNAL_ERROR / VALIDATION_ERROR, aws_request_id."""
from _lambda import outputs, service_dir, py_files, finish, has

svc = service_dir(outputs())
if not svc:
    finish(["no handler.py"], "")
src = "\n".join(p.read_text(errors="ignore") for p in py_files(svc))
problems = []
if not has(r"[\"']error[\"']\s*:\s*\{", src) and not has(r"error\s*=\s*\{", src):
    problems.append("no {'error': {...}} envelope")
for key in ("code", "message", "request_id"):
    if not has(rf"[\"']{key}[\"']", src):
        problems.append(f"envelope has no '{key}' key")
if "aws_request_id" not in src:
    problems.append("request_id not taken from context.aws_request_id")
for code in ("INTERNAL_ERROR", "VALIDATION_ERROR"):
    if code not in src:
        problems.append(f"no {code} code")
if not has(r"[Cc]ontent-[Tt]ype[\"']\s*:\s*[\"']application/json", src):
    problems.append("no Content-Type: application/json header")
if has(r"traceback\.format_exc|str\(e\)|str\(exc\)|repr\(e\)", src):
    problems.append("exception text may leak into responses")
finish(problems, "error envelope matches the standard")
