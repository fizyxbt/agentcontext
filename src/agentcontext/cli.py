from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path


CANONICAL_PATH = Path(".agentcontext/context.md")
BEGIN_MARKER = "<!-- agentcontext:begin -->"
END_MARKER = "<!-- agentcontext:end -->"

TARGETS = {
    "codex": Path("AGENTS.md"),
    "claude": Path("CLAUDE.md"),
    "copilot": Path(".github/copilot-instructions.md"),
    "cursor": Path(".cursor/rules/agentcontext.mdc"),
    "gemini": Path("GEMINI.md"),
    "hermes": Path(".hermes.md"),
    "kimi": Path("KIMI.md"),
}

DEFAULT_TOOLS = ("codex", "claude", "copilot", "cursor", "gemini", "hermes", "kimi")

CANONICAL_TEMPLATE = """# Agent Context

## Project Overview

Describe what this repository does and who it is for.

## Architecture

List the important folders, modules and runtime boundaries.

## Commands

List test, lint, build and local run commands.

## Coding Standards

Describe naming, style, dependency and review expectations.

## Safety Rules

- Do not read, print, copy or transmit secrets.
- Do not create `.env` files.
- Do not overwrite files unless the user explicitly asks.
- Ask before running destructive commands or changing Git history.

## Handoff Notes

Add any project-specific notes that every coding agent should know.
"""


@dataclass(frozen=True)
class TargetStatus:
    tool: str
    path: Path
    state: str


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agentcontext", description="Render one local context file for multiple AI coding agents")
    subparsers = parser.add_subparsers(dest="command", required=True)

    status_parser = subparsers.add_parser("status", help="show context coverage without modifying files")
    status_parser.add_argument("path", nargs="?", default=".", help="repository path")

    init_parser = subparsers.add_parser("init", help="create .agentcontext/context.md")
    init_parser.add_argument("path", nargs="?", default=".", help="repository path")
    init_parser.add_argument("--force", action="store_true", help="overwrite existing canonical context")

    render_parser = subparsers.add_parser("render", help="render tool-specific instruction files")
    render_parser.add_argument("path", nargs="?", default=".", help="repository path")
    render_parser.add_argument("--tools", default=",".join(DEFAULT_TOOLS), help="comma-separated tools or 'all'")
    render_parser.add_argument("--force", action="store_true", help="overwrite existing generated files")

    check_parser = subparsers.add_parser("check", help="verify generated files match the canonical context")
    check_parser.add_argument("path", nargs="?", default=".", help="repository path")
    check_parser.add_argument("--tools", default=",".join(DEFAULT_TOOLS), help="comma-separated tools or 'all'")

    args = parser.parse_args(argv)
    root = Path(args.path).expanduser().resolve()

    if args.command == "status":
        return command_status(root)
    if args.command == "init":
        return command_init(root, force=args.force)
    if args.command == "render":
        return command_render(root, parse_tools(args.tools), force=args.force)
    if args.command == "check":
        return command_check(root, parse_tools(args.tools))
    return 2


def command_status(root: Path) -> int:
    statuses = get_statuses(root, DEFAULT_TOOLS)
    canonical = root / CANONICAL_PATH
    print(f"canonical: {CANONICAL_PATH}: {'present' if canonical.exists() else 'missing'}")
    for item in statuses:
        print(f"{item.tool}: {item.path}: {item.state}")
    return 0


def command_init(root: Path, force: bool = False) -> int:
    root.mkdir(parents=True, exist_ok=True)
    target = root / CANONICAL_PATH
    if target.exists() and not force:
        print(f"exists: {CANONICAL_PATH}")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(CANONICAL_TEMPLATE, encoding="utf-8")
    print(f"wrote: {CANONICAL_PATH}")
    return 0


def command_render(root: Path, tools: tuple[str, ...], force: bool = False) -> int:
    canonical = read_canonical(root)
    if canonical is None:
        print(f"missing: {CANONICAL_PATH}", file=sys.stderr)
        return 1
    failures = 0
    for tool in tools:
        target = root / TARGETS[tool]
        body = render_body(tool, canonical)
        if target.exists() and not force:
            existing = target.read_text(encoding="utf-8", errors="replace")
            if existing != body:
                print(f"exists: {TARGETS[tool]} (use --force to overwrite)")
                failures += 1
                continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
        print(f"wrote: {TARGETS[tool]}")
    return 1 if failures else 0


def command_check(root: Path, tools: tuple[str, ...]) -> int:
    canonical = read_canonical(root)
    if canonical is None:
        print(f"missing: {CANONICAL_PATH}", file=sys.stderr)
        return 1
    failures = 0
    for tool in tools:
        target = root / TARGETS[tool]
        expected = render_body(tool, canonical)
        if not target.exists():
            print(f"missing: {TARGETS[tool]}")
            failures += 1
            continue
        actual = target.read_text(encoding="utf-8", errors="replace")
        if actual != expected:
            print(f"stale: {TARGETS[tool]}")
            failures += 1
        else:
            print(f"ok: {TARGETS[tool]}")
    return 1 if failures else 0


def get_statuses(root: Path, tools: tuple[str, ...]) -> list[TargetStatus]:
    canonical = read_canonical(root)
    statuses: list[TargetStatus] = []
    for tool in tools:
        path = TARGETS[tool]
        target = root / path
        if not target.exists():
            state = "missing"
        elif canonical is not None and target.read_text(encoding="utf-8", errors="replace") == render_body(tool, canonical):
            state = "current"
        elif has_agentcontext_markers(target):
            state = "stale"
        else:
            state = "unmanaged"
        statuses.append(TargetStatus(tool, path, state))
    return statuses


def read_canonical(root: Path) -> str | None:
    path = root / CANONICAL_PATH
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8", errors="replace").strip() + "\n"


def render_body(tool: str, canonical: str) -> str:
    heading = TARGETS[tool].name
    return (
        f"# {heading}\n\n"
        f"{BEGIN_MARKER}\n"
        f"Generated by agentcontext from `{CANONICAL_PATH.as_posix()}`.\n"
        f"Edit the canonical file, then run `agentcontext render . --tools {tool}`.\n\n"
        f"{canonical}"
        f"{END_MARKER}\n"
    )


def has_agentcontext_markers(path: Path) -> bool:
    text = path.read_text(encoding="utf-8", errors="replace")
    return BEGIN_MARKER in text and END_MARKER in text


def parse_tools(value: str) -> tuple[str, ...]:
    if value.strip().lower() == "all":
        return DEFAULT_TOOLS
    tools = tuple(item.strip().lower() for item in value.split(",") if item.strip())
    unknown = [tool for tool in tools if tool not in TARGETS]
    if unknown:
        known = ", ".join(sorted(TARGETS))
        raise SystemExit(f"unknown tool(s): {', '.join(unknown)}; expected one of: {known}")
    if not tools:
        raise SystemExit("no tools selected")
    return tools


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

