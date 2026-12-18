from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path


OLD_FORMAT_RE = re.compile(
    r'(?<!%)%'
    r'(?:\([^)]+\))?'
    r'[-+0-9#*. ]*'
    r'[diouxXeEfFgGaAcrs]',
)
LOGGING_METHODS = frozenset({
    'critical',
    'debug',
    'error',
    'exception',
    'fatal',
    'info',
    'warn',
    'warning',
})


def _logging_message(node: ast.Call) -> ast.expr | None:
    if not isinstance(node.func, ast.Attribute):
        return None
    if node.func.attr == 'log':
        if len(node.args) >= 3:
            return node.args[1]
        return None
    if node.func.attr in LOGGING_METHODS and len(node.args) >= 2:
        return node.args[0]
    return None


def _format_string(node: ast.AST) -> ast.expr | None:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
        return node.left
    if isinstance(node, ast.Call):
        return _logging_message(node)
    return None


def check(source: str, path: str) -> list[str]:
    errors: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, (ast.BinOp, ast.Call)):
            continue
        format_string = _format_string(node)
        if not isinstance(format_string, ast.Constant):
            continue
        if not isinstance(format_string.value, str):
            continue
        if OLD_FORMAT_RE.search(format_string.value):
            errors.append(
                f'{path}:{node.lineno}: old-style string formatting with %',
            )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('filenames', nargs='*')
    args = parser.parse_args(argv)
    ret = 0
    for filename in args.filenames:
        source = Path(filename).read_text(encoding='utf-8')
        try:
            errors = check(source, filename)
        except SyntaxError as exc:
            errors = [f'{filename}: cannot parse: {exc}']
        for error in errors:
            print(error)
        ret |= bool(errors)
    return ret


if __name__ == '__main__':
    sys.exit(main())
