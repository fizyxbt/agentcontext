from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agentcontext.cli import CANONICAL_PATH, command_check, command_init, command_render, get_statuses, parse_tools


class AgentcontextTests(unittest.TestCase):
    def test_init_does_not_overwrite_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / CANONICAL_PATH
            path.parent.mkdir(parents=True)
            path.write_text("keep me", encoding="utf-8")

            result = command_init(root, force=False)

            self.assertEqual(0, result)
            self.assertEqual("keep me", path.read_text(encoding="utf-8"))

    def test_init_overwrites_with_force(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / CANONICAL_PATH
            path.parent.mkdir(parents=True)
            path.write_text("replace me", encoding="utf-8")

            result = command_init(root, force=True)

            self.assertEqual(0, result)
            self.assertIn("Project Overview", path.read_text(encoding="utf-8"))

    def test_render_requires_canonical_context(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = command_render(Path(directory), ("codex",), force=False)

            self.assertEqual(1, result)

    def test_render_does_not_overwrite_unmanaged_file_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            command_init(root)
            target = root / "AGENTS.md"
            target.write_text("custom", encoding="utf-8")

            result = command_render(root, ("codex",), force=False)

            self.assertEqual(1, result)
            self.assertEqual("custom", target.read_text(encoding="utf-8"))

    def test_render_and_check_selected_tools(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            command_init(root)

            render_result = command_render(root, ("codex", "claude"), force=False)
            check_result = command_check(root, ("codex", "claude"))
            states = {item.tool: item.state for item in get_statuses(root, ("codex", "claude"))}

            self.assertEqual(0, render_result)
            self.assertEqual(0, check_result)
            self.assertEqual({"codex": "current", "claude": "current"}, states)

    def test_parse_tools_all(self) -> None:
        tools = parse_tools("all")

        self.assertIn("codex", tools)
        self.assertIn("kimi", tools)


if __name__ == "__main__":
    unittest.main()

