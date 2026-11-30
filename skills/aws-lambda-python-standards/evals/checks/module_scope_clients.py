"""Rule 4: boto3 clients/resources created at module scope in handler.py, not inside the handler."""
import ast
from _lambda import outputs, service_dir, handler_file, parse, handler_func, finish

svc = service_dir(outputs())
if not svc:
    finish(["no handler.py"], "")
tree = parse(handler_file(outputs()))
if not tree:
    finish(["handler.py does not parse"], "")
is_client = lambda n: isinstance(n, ast.Call) and ast.unparse(n.func).endswith(("boto3.client", "boto3.resource", ".client", ".resource")) and "boto3" in ast.unparse(n.func)
top = any(is_client(n) for stmt in tree.body if not isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) for n in ast.walk(stmt))
fn = handler_func(tree)
inside = fn is not None and any(is_client(n) for n in ast.walk(fn))
problems = []
if not top:
    problems.append("no boto3 client/resource at module scope in handler.py")
if inside:
    problems.append("boto3 client created inside the handler function")
finish(problems, "boto3 clients at module scope")
