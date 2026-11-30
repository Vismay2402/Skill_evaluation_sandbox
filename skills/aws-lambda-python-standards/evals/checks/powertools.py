"""Rule 2: Powertools Logger + Tracer, handler decorated with inject_lambda_context and capture_lambda_handler."""
from _lambda import outputs, service_dir, handler_file, parse, handler_func, decorator_src, finish

svc = service_dir(outputs())
if not svc:
    finish(["no handler.py"], "")
src = (handler_file(outputs())).read_text(errors="ignore")
tree = parse(handler_file(outputs()))
problems = []
if "aws_lambda_powertools" not in src:
    problems.append("handler.py does not import aws_lambda_powertools")
for cls in ("Logger(", "Tracer("):
    if cls not in src:
        problems.append(f"no {cls[:-1]} instance")
fn = handler_func(tree) if tree else None
if not fn:
    problems.append("no handler(event, context) function")
else:
    decs = " ".join(decorator_src(fn))
    if "inject_lambda_context" not in decs:
        problems.append("handler not decorated with logger.inject_lambda_context")
    if "capture_lambda_handler" not in decs:
        problems.append("handler not decorated with tracer.capture_lambda_handler")
finish(problems, "Powertools logging and tracing in place")
