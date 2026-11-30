"""Rule 6: Powertools BatchProcessor / partial response and ReportBatchItemFailures in the template."""
from _lambda import outputs, service_dir, py_files, template, functions, finish

root = outputs()
svc = service_dir(root)
src = "\n".join(p.read_text(errors="ignore") for p in py_files(svc)) if svc else ""
problems = []
if not ("process_partial_response" in src or "batchItemFailures" in src):
    problems.append("handler does not return partial batch failures")
if "BatchProcessor" not in src:
    problems.append("Powertools BatchProcessor not used")
p, tpl = template(root)
found = False
for fn in functions(tpl or {}).values():
    for ev in ((fn.get("Properties") or {}).get("Events") or {}).values():
        if isinstance(ev, dict) and ev.get("Type") == "SQS":
            if "ReportBatchItemFailures" in (ev.get("Properties") or {}).get("FunctionResponseTypes", []):
                found = True
if not found:
    problems.append("SQS event lacks FunctionResponseTypes: [ReportBatchItemFailures]")
finish(problems, "partial batch failures handled end to end")
