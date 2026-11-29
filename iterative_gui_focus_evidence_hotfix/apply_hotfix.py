#!/usr/bin/env python3
"""Install the focused-input evidence fix for Ruby's iterative GUI verifier."""
from __future__ import annotations

import ast
import shutil
import sys
from datetime import datetime
from pathlib import Path

MARKER = "FOCUS_EVIDENCE_FIX_V1"

METHOD = '''    @staticmethod
    def _focused_input(observation):
        """Return True only when raw accessibility evidence marks an input focused.

        ObservationBuilder.inputs contains display-name strings. The original
        role/state records are preserved in accessibility_tree, so focus
        verification must inspect those records instead of the display list.
        """
        if not isinstance(observation, dict):
            return False

        input_roles = {
            "entry",
            "text_input",
            "text input",
            "combo box",
            "searchbox",
            "search box",
            "textbox",
            "text box",
        }

        elements = []
        for field in ("accessibility_tree", "accessibility_elements"):
            value = observation.get(field)
            if isinstance(value, dict):
                elements.append(value)
            elif isinstance(value, (list, tuple)):
                elements.extend(value)

        for element in elements:
            if not isinstance(element, dict):
                continue

            role = str(element.get("role", "")).strip().casefold()
            role = role.replace("_", " ")
            if role not in input_roles:
                continue

            states = element.get("states") or []
            if isinstance(states, str):
                states = states.replace(",", " ").split()
            if not isinstance(states, (list, tuple, set)):
                continue

            normalized_states = {
                str(state).strip().casefold().replace("_", " ")
                for state in states
            }
            if "focused" in normalized_states:
                return True

        return False
'''


def main() -> int:
    root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else Path.cwd().resolve()
    target = root / "modules/agents/iterative_gui.py"
    if not target.is_file():
        print(f"ERROR: expected Ruby file not found: {target}", file=sys.stderr)
        return 2

    source = target.read_text(encoding="utf-8")
    if MARKER in source:
        print("Focus-evidence hotfix is already installed.")
        return 0

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        print(f"ERROR: cannot parse {target}: {exc}", file=sys.stderr)
        return 2

    matches = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "BrowserStepVerifier":
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == "_focused_input":
                    start = min([d.lineno for d in child.decorator_list] + [child.lineno])
                    matches.append((start, child.end_lineno))

    if len(matches) != 1:
        print(
            "ERROR: expected exactly one BrowserStepVerifier._focused_input method; "
            f"found {len(matches)}. No files changed.",
            file=sys.stderr,
        )
        return 2

    start, end = matches[0]
    lines = source.splitlines(keepends=True)
    backup = target.with_name(
        target.name + ".before_focus_evidence_fix_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".bak"
    )
    shutil.copy2(target, backup)

    replacement = METHOD.replace(
        '    @staticmethod\n    def _focused_input',
        f'    @staticmethod  # {MARKER}\n    def _focused_input',
        1,
    )
    # AST line numbers are one-based and end_lineno is inclusive.
    updated = "".join(lines[: start - 1]) + replacement + "\n" + "".join(lines[end:])
    try:
        ast.parse(updated)
    except SyntaxError as exc:
        shutil.copy2(backup, target)
        print(f"ERROR: patched source did not parse; original restored: {exc}", file=sys.stderr)
        return 2

    target.write_text(updated, encoding="utf-8")

    # Install the regression test into Ruby's own test tree so the README
    # command works directly from the project root after extraction.
    bundled_test = Path(__file__).resolve().parent / "tests/unit/test_iterative_gui_focus_evidence.py"
    test_target = root / "tests/unit/test_iterative_gui_focus_evidence.py"
    if bundled_test.is_file():
        test_target.parent.mkdir(parents=True, exist_ok=True)
        if test_target.exists():
            print(f"Regression test already exists; left unchanged: {test_target}")
        else:
            shutil.copy2(bundled_test, test_target)
            print(f"Installed regression test: {test_target}")
    else:
        print(f"WARNING: bundled regression test not found: {bundled_test}")

    print(f"Backup: {backup}")
    print("Installed: BrowserStepVerifier now reads focused state from raw accessibility records.")
    print("No click, typing, or verification safety checks have been disabled.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
