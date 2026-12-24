"""Scripted code changes for the Loom stale-flag test (BL-0211): pick functions, rename / change signature / delete / no-op / bystander edit,
one commit per change. Drafted by the local Qwen3.8 model; reviewed and patched by hand (unparsable files skipped, non-ASCII header
lines refused because ast offsets are bytes, supports_signature() dry run). Standard library only, no network."""
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path


def _iter_py_files(repo: Path) -> list[Path]:
    """Yield .py files in repo, skipping excluded dirs."""
    skip = {"tests", "test", "hidden", ".git", "node_modules"}
    out: list[Path] = []
    for p in repo.rglob("*.py"):
        parts = p.relative_to(repo).parts
        if any(part in skip for part in parts):
            continue
        out.append(p)
    return out


def _read_lines(path: Path) -> list[str]:
    """Read file preserving line endings."""
    data = path.read_bytes()
    text = data.decode("utf-8")
    if text.endswith("\n"):
        lines = text.split("\n")[:-1]
    else:
        lines = text.split("\n")
    return lines


def _write_lines(path: Path, lines: list[str]) -> None:
    """Write lines preserving trailing newline if present."""
    data = path.read_bytes()
    had_trailing = data.endswith(b"\n")
    text = "\n".join(lines)
    if had_trailing:
        text += "\n"
    path.write_text(text, encoding="utf-8")


def _parse(path: Path) -> ast.Module:
    """Parse a file, raising ValueError on failure."""
    try:
        return ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError as e:
        raise ValueError(f"parse error in {path}: {e}") from e


def _top_level_functions(tree: ast.Module) -> list[ast.FunctionDef]:
    """Return top-level FunctionDef nodes (not async, not nested)."""
    out = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            out.append(node)
    return out


def _all_function_names(tree: ast.Module) -> list[str]:
    """Collect all FunctionDef names (top-level and nested)."""
    names = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.append(node.name)
    return names


def _has_plain_params_only(node: ast.FunctionDef) -> bool:
    """Check function has only plain positional params, no decorators."""
    if node.decorator_list:
        return False
    args = node.args
    if args.vararg is not None:
        return False
    if args.kwonlyargs:
        return False
    if args.kw_defaults:
        return False
    if args.kwarg is not None:
        return False
    if args.posonlyargs:
        return False
    return True


def candidates(
    repo: Path,
    exclude: set[tuple[str, str]] = frozenset(),
    min_len: int = 8,
) -> list[dict]:
    """Find candidate top-level functions for scripted changes."""
    py_files = _iter_py_files(repo)
    # First pass: collect all function names across repo to detect duplicates
    name_counts: dict[str, int] = {}
    file_trees: dict[Path, ast.Module] = {}
    for p in list(py_files):
        try:
            tree = _parse(p)
        except (ValueError, UnicodeDecodeError):
            py_files.remove(p)  # unparsable (for example Python 2) files are not candidates and are not counted
            continue
        file_trees[p] = tree
        for name in _all_function_names(tree):
            name_counts[name] = name_counts.get(name, 0) + 1

    # Second pass: collect all .py text for reference counting
    all_texts: dict[Path, str] = {}
    for p in py_files:
        all_texts[p] = p.read_text(encoding="utf-8")

    results: list[dict] = []
    for p in py_files:
        tree = file_trees[p]
        rel = p.relative_to(repo).as_posix()
        lines = _read_lines(p)
        if len(lines) > 1500:
            continue
        for fn in _top_level_functions(tree):
            name = fn.name
            if len(name) < min_len:
                continue
            if name.startswith("_"):
                continue
            if (rel, name) in exclude:
                continue
            if name_counts.get(name, 0) != 1:
                continue
            if not _has_plain_params_only(fn):
                continue
            if fn.body[0].lineno == fn.lineno:
                continue  # one-line def (`def f(x): return x`): the body shares the def line, so comment/marker edits cannot sit inside the function
            # Count references
            pattern = re.compile(r"\b" + re.escape(name) + r"\b")
            total_refs = 0
            for text in all_texts.values():
                total_refs += len(pattern.findall(text))
            n_refs = total_refs - 1
            results.append(
                {
                    "path": rel,
                    "name": name,
                    "lineno": fn.lineno,
                    "end_lineno": fn.end_lineno,
                    "n_refs": n_refs,
                }
            )
    results.sort(key=lambda d: (d["path"], d["name"]))
    return results


def pick(cands: list[dict], n: int, seed: str, per_path: int = 1) -> list[dict]:
    """Deterministically pick n candidates, at most per_path from one file."""
    def key(c: dict) -> str:
        return hashlib.sha256(f"{seed}|{c['path']}|{c['name']}".encode()).hexdigest()

    sorted_cands = sorted(cands, key=key)
    seen_paths: dict[str, int] = {}
    out: list[dict] = []
    for c in sorted_cands:
        if seen_paths.get(c["path"], 0) >= per_path:
            continue
        seen_paths[c["path"]] = seen_paths.get(c["path"], 0) + 1
        out.append(c)
        if len(out) >= n:
            break
    return out


def _verify_parse(repo: Path, relpath: str) -> None:
    """Re-parse a changed file, raising ValueError if broken."""
    p = repo / relpath
    _parse(p)


def rename(repo: Path, target: dict) -> dict:
    """Rename function to name_v2 in all .py files."""
    old = target["name"]
    new = f"{old}_v2"
    pattern = re.compile(r"\b" + re.escape(old) + r"\b")
    changed_files: list[str] = []
    for p in _iter_py_files(repo):
        rel = p.relative_to(repo).as_posix()
        text = p.read_text(encoding="utf-8")
        new_text = pattern.sub(new, text)
        if new_text != text:
            p.write_text(new_text, encoding="utf-8")
            changed_files.append(rel)
    for rel in changed_files:
        _verify_parse(repo, rel)
    return {"kind": "rename", "files": changed_files, "detail": f"{old} -> {new}"}


def signature(repo: Path, target: dict) -> dict:
    """Add strict_mode=False parameter to function signature."""
    rel = target["path"]
    p = repo / rel
    tree = _parse(p)
    fn = None
    for node in _top_level_functions(tree):
        if node.name == target["name"]:
            fn = node
            break
    if fn is None:
        raise ValueError(f"function {target['name']} not found in {rel}")

    lines = _read_lines(p)
    args = fn.args
    if args.args:
        last_arg = args.args[-1]
        # Find the end position of the last parameter
        if args.defaults:
            # Check if last arg has a default
            n_args = len(args.args)
            n_defaults = len(args.defaults)
            if n_defaults > 0 and (n_args - n_defaults) <= (n_args - 1):
                # Last arg has a default
                last_default = args.defaults[-1]
                insert_line = last_default.end_lineno
                insert_col = last_default.end_col_offset
            else:
                insert_line = last_arg.end_lineno
                insert_col = last_arg.end_col_offset
        else:
            insert_line = last_arg.end_lineno
            insert_col = last_arg.end_col_offset

        # Check if def header spans lines
        if not lines[insert_line - 1].isascii():
            raise ValueError(f"non-ASCII header line in {rel}: ast offsets are byte offsets")
        if insert_line != fn.lineno:
            # The last param is on a different line than the def start
            # We need to insert after the last param on its line
            line_idx = insert_line - 1
            line = lines[line_idx]
            # Find the closing paren on this line or subsequent lines
            # Insert ", strict_mode=False" before the closing paren
            # Find the position after the last param
            insert_pos = insert_col
            # Check if there's a closing paren on this line after insert_pos
            rest = line[insert_pos:]
            if ")" in rest:
                lines[line_idx] = line[:insert_pos] + ", strict_mode=False" + line[insert_pos:]
            else:
                # Closing paren is on a later line
                raise ValueError(f"cannot place parameter in multi-line def in {rel}")
        else:
            # Single line def
            line_idx = fn.lineno - 1
            line = lines[line_idx]
            insert_pos = insert_col
            rest = line[insert_pos:]
            if ")" in rest:
                lines[line_idx] = line[:insert_pos] + ", strict_mode=False" + line[insert_pos:]
            else:
                raise ValueError(f"cannot place parameter in def in {rel}")
    else:
        # No parameters: insert between parentheses
        line_idx = fn.lineno - 1
        line = lines[line_idx]
        # Find the opening paren after "def name"
        paren_idx = line.find("(", fn.col_offset)
        if paren_idx == -1:
            raise ValueError(f"cannot find parens in def in {rel}")
        close_idx = line.find(")", paren_idx + 1)
        if close_idx == -1:
            raise ValueError(f"cannot find closing paren in def in {rel}")
        lines[line_idx] = line[:close_idx] + "strict_mode=False" + line[close_idx:]

    _write_lines(p, lines)
    _verify_parse(repo, rel)
    return {"kind": "signature", "files": [rel], "detail": f"added strict_mode=False to {target['name']}"}


def delete(repo: Path, target: dict) -> dict:
    """Remove the function definition from the file."""
    rel = target["path"]
    p = repo / rel
    lines = _read_lines(p)
    fn = _locate(p, target["name"])  # earlier edits in the same file move lines: relocate by name, never trust stored line numbers
    start = fn.lineno - 1
    end = fn.end_lineno - 1
    # Remove lines from start to end (inclusive)
    del lines[start : end + 1]
    # Remove one directly following blank line if present
    if start < len(lines) and lines[start].strip() == "":
        del lines[start]
    _write_lines(p, lines)
    _verify_parse(repo, rel)
    return {"kind": "delete", "files": [rel], "detail": f"deleted {target['name']}"}


def noop(repo: Path, target: dict) -> dict:
    """Formatting-only edit: add comment in body and ensure trailing blank line."""
    rel = target["path"]
    p = repo / rel
    tree = _parse(p)
    fn = None
    for node in _top_level_functions(tree):
        if node.name == target["name"]:
            fn = node
            break
    if fn is None:
        raise ValueError(f"function {target['name']} not found in {rel}")

    lines = _read_lines(p)
    # Find body indentation
    body = fn.body
    if not body:
        raise ValueError(f"function {target['name']} has no body")
    first_stmt = body[0]
    body_indent = " " * first_stmt.col_offset
    comment_line = body_indent + "# reviewed"

    # Insert comment as last line of function body
    # The function ends at end_lineno
    end_idx = fn.end_lineno - 1
    lines.insert(end_idx + 1, comment_line)

    # Ensure trailing blank line after def if none exists
    new_end_idx = end_idx + 2  # after inserting comment
    if new_end_idx < len(lines):
        if lines[new_end_idx].strip() != "":
            lines.insert(new_end_idx + 1, "")

    _write_lines(p, lines)
    _verify_parse(repo, rel)
    return {"kind": "noop", "files": [rel], "detail": f"noop on {target['name']}"}


def _locate(p: Path, name: str) -> ast.FunctionDef:
    """The one top-level function called name in the file's current text."""
    hit = [n for n in _top_level_functions(_parse(p)) if n.name == name]
    if len(hit) != 1:
        raise ValueError(f"function {name} not found exactly once in {p.name}")
    return hit[0]


def bystander(repo: Path, target: dict, avoid: frozenset = frozenset()) -> dict:
    """Edit a different top-level function in the same file, never one named in `avoid` (other tested targets)."""
    rel = target["path"]
    p = repo / rel
    tree = _parse(p)
    top_fns = _top_level_functions(tree)
    counts: dict[str, int] = {}
    for q in _iter_py_files(repo):                       # prefer a bystander whose name is unique in the repo, so Loom's symbol lookup can find it
        try:
            for n in _all_function_names(_parse(q)):
                counts[n] = counts.get(n, 0) + 1
        except (ValueError, SyntaxError):
            pass
    other = None
    for fn in top_fns:
        if fn.name != target["name"] and fn.name not in avoid and counts.get(fn.name, 0) == 1:
            other = fn
            break
    if other is None:
        raise ValueError(f"no other uniquely named top-level function in {rel}")

    _insert_marker(p, other, "_touched = 1")
    _verify_parse(repo, rel)
    return {"kind": "bystander", "files": [rel], "detail": f"edited {other.name}", "edited_name": other.name}


def _insert_marker(p: Path, fn: ast.FunctionDef, stmt: str) -> None:
    """Insert one statement as the first statement of fn (after a docstring). Uses the AST span, so a multi-line first statement is safe."""
    first = fn.body[0]
    at = first.lineno - 1
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        at = first.end_lineno
    lines = _read_lines(p)
    lines.insert(at, " " * first.col_offset + stmt)
    _write_lines(p, lines)


def body(repo: Path, target: dict) -> dict:
    """Behaviour-changing edit of the target itself (positive control): `_bl0211_marker = 0` as its first statement after any docstring."""
    rel = target["path"]
    _insert_marker(repo / rel, _locate(repo / rel, target["name"]), "_bl0211_marker = 0")
    _verify_parse(repo, rel)
    return {"kind": "body", "files": [rel], "detail": f"marker statement added to {target['name']}"}


def git(repo: Path, *args: str) -> str:
    """Run git command in repo with safe config."""
    import os
    env = os.environ.copy()
    env.pop("GIT_CONFIG_GLOBAL", None)
    env.pop("GIT_CONFIG_SYSTEM", None)
    cmd = [
        "git",
        "-C",
        str(repo),
        "-c",
        "user.name=loom-bl0211",
        "-c",
        "user.email=loom-bl0211@invalid",
        "-c",
        "commit.gpgsign=false",
    ] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True, check=True, env=env)
    return result.stdout.strip()


def commit_change(repo: Path, message: str) -> str:
    """Commit all changes and return new HEAD sha."""
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def supports_signature(repo: Path, target: dict) -> bool:
    """Dry run of signature() on a scratch copy of the one file, so a pick that cannot take the edit is replaced, not forced."""
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        dst = Path(d) / target["path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(repo / target["path"], dst)
        try:
            signature(Path(d), target)
        except ValueError:
            return False
    return True
