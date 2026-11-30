"""Shared helpers for the aws-lambda-python-standards checks.

Every check script is called as: python <check>.py <outputs_dir> <run_dir>
and exits 0 (pass) or 1 (fail), printing one line of evidence. Checks are static (AST, regex, YAML),
so they need no AWS access and no extra packages beyond pyyaml.
"""
import ast
import re
import sys
from pathlib import Path

import yaml

SKIP_DIRS = {".venv", "venv", "node_modules", "__pycache__", ".aws-sam", ".git", "site-packages"}


def outputs() -> Path:
    return Path(sys.argv[1])


def finish(problems, ok_msg):
    print(ok_msg if not problems else "problems: " + "; ".join(problems))
    sys.exit(1 if problems else 0)


def rel_parts(p: Path, root: Path) -> tuple:
    """Path parts inside the project only, so folders above the outputs dir never affect a check."""
    try:
        return p.relative_to(root).parts
    except ValueError:
        return p.parts


def py_files(root: Path):
    for p in root.rglob("*.py"):
        if not SKIP_DIRS & set(rel_parts(p, root)):
            yield p


def find(root: Path, name: str):
    return sorted((p for p in py_files(root) if p.name == name), key=lambda p: len(p.parts))


def find_any(root: Path, name: str):
    return sorted((p for p in root.rglob(name) if not SKIP_DIRS & set(rel_parts(p, root))), key=lambda p: len(p.parts))


def handler_file(root: Path):
    """The Lambda entry module: src/<svc>/handler.py if present, else any file defining handler(event, context)."""
    for h in find(root, "handler.py"):
        if h.parent.parent.name == "src":
            return h
    hs = find(root, "handler.py")
    if hs:
        return hs[0]
    for p in sorted(py_files(root), key=lambda p: len(p.parts)):
        if "tests" in rel_parts(p, root) or p.name.startswith("test_"):
            continue
        tree = parse(p)
        if tree is not None and handler_func(tree) is not None:
            return p
    return None


def service_dir(root: Path):
    """Folder holding the Lambda entry module (src/<service_name>/ when the layout rule is followed)."""
    h = handler_file(root)
    return h.parent if h else None


def parse(p: Path):
    try:
        return ast.parse(p.read_text(errors="ignore"))
    except SyntaxError:
        return None


def imports(tree) -> set:
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            names |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            names.add(n.module)
    return names


def handler_func(tree):
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and len(n.args.args) == 2:
            if n.name in ("handler", "lambda_handler") or [a.arg for a in n.args.args] == ["event", "context"]:
                return n
    return None


def decorator_src(fn) -> list:
    return [ast.unparse(d) for d in fn.decorator_list]


class _AnyTagLoader(yaml.SafeLoader):
    """Loads CloudFormation/SAM YAML, turning !Ref / !GetAtt / !Sub etc. into plain values."""


def _any_tag(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_scalar(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


_AnyTagLoader.add_multi_constructor("!", _any_tag)


def template(root: Path):
    for name in ("template.yaml", "template.yml"):
        for p in find_any(root, name):
            try:
                return p, yaml.load(p.read_text(errors="ignore"), Loader=_AnyTagLoader) or {}
            except yaml.YAMLError as e:
                return p, {"__error__": str(e)}
    return None, None


def functions(tpl: dict) -> dict:
    return {k: v for k, v in (tpl.get("Resources") or {}).items()
            if isinstance(v, dict) and v.get("Type") == "AWS::Serverless::Function"}


def text_of(root: Path, pattern="*.py") -> str:
    return "\n".join(p.read_text(errors="ignore") for p in root.rglob(pattern) if not SKIP_DIRS & set(rel_parts(p, root)))


def has(pattern: str, text: str) -> bool:
    return re.search(pattern, text, re.S) is not None
