"""Report the shared lint warnings for Python files.

These check GUIDANCE.md Code rules that Ruff cannot check, or whose hits are often correct code,
so they warn and never block. Ruff has no warning level, so this script reports them instead.
Usage: python3 -I python_warnings.py FILE...
Prints one line per warning as `path:line:col: CODE message` and exits 0. A file that cannot be
read or parsed gets no warnings: Ruff reports the syntax error.
"""

import ast
import io
import sys
import tokenize

MAX_FUNCTION_LINES = 30
MAX_FILE_LINES = 300
BANNED_NAMES = frozenset({"data", "info", "result", "handle", "process", "tmp", "x"})
NON_CODE_TOKENS = frozenset(
    {
        tokenize.COMMENT,
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENCODING,
        tokenize.ENDMARKER,
    }
)


def code_lines(source: str, tree: ast.Module) -> set[int]:
    """The line numbers that hold code: no blank lines, comments or docstrings."""
    lines = set()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type not in NON_CODE_TOKENS:
            lines.update(range(token.start[0], token.end[0] + 1))
    return lines - docstring_lines(tree)


def docstring_lines(tree: ast.Module) -> set[int]:
    lines = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            first = node.body[0] if node.body else None
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                lines.update(range(first.lineno, first.end_lineno + 1))
    return lines


def bound_names(node: ast.AST) -> list[str]:
    """The names that this node binds: a definition, an argument, a target or an `as` name."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.arg):
        return [node.arg]
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
        return [node.id]
    if isinstance(node, ast.ExceptHandler) and node.name:
        return [node.name]
    return []


def node_warnings(path: str, node: ast.AST, lines_of_code: set[int]) -> list[str]:
    """The function-length and print warnings of one node."""
    where = f"{path}:{getattr(node, 'lineno', 1)}:{getattr(node, 'col_offset', 0) + 1}"
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        length = len(lines_of_code & set(range(node.lineno, node.end_lineno + 1)))
        if length > MAX_FUNCTION_LINES:
            return [
                f"{where}: TW001 Function `{node.name}` has {length} lines of code "
                f"(limit {MAX_FUNCTION_LINES}). Split it."
            ]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
        return [
            f"{where}: TW004 `print` call. Log through the configured logger, unless this is a "
            "command's own output."
        ]
    return []


def banned_name_warnings(path: str, tree: ast.Module) -> list[str]:
    """One warning per banned name, at the first place the file binds it."""
    warnings = []
    reported_names = set()
    for node in ast.walk(tree):
        for name in bound_names(node):
            if name in BANNED_NAMES and name not in reported_names:
                reported_names.add(name)
                warnings.append(
                    f"{path}:{node.lineno}:{node.col_offset + 1}: TW003 `{name}` says nothing "
                    "about what it holds or does. Name it for that."
                )
    return warnings


def file_warnings(path: str) -> list[str]:
    try:
        # tokenize.open follows a coding cookie, as Python and Ruff do.
        with tokenize.open(path) as file:
            source = file.read()
        tree = ast.parse(source, filename=path)
        lines_of_code = code_lines(source, tree)
    except (OSError, UnicodeDecodeError, SyntaxError, tokenize.TokenError):
        return []
    warnings = banned_name_warnings(path, tree)
    if len(lines_of_code) > MAX_FILE_LINES:
        warnings.append(
            f"{path}:1:1: TW002 The file has {len(lines_of_code)} lines of code "
            f"(limit {MAX_FILE_LINES}). Split it into modules with one purpose each."
        )
    for node in ast.walk(tree):
        warnings.extend(node_warnings(path, node, lines_of_code))
    return sorted(warnings, key=lambda line: int(line[len(path) + 1 :].split(":")[0]))


if __name__ == "__main__":
    for path in sys.argv[1:]:
        for warning in file_warnings(path):
            print(warning)
