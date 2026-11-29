#!/usr/bin/env python3
"""Fix focus-state normalization for real AT-SPI enum representations."""
from __future__ import annotations

import ast
import shutil
import sys
from datetime import datetime
from pathlib import Path

MARKER = "FOCUS_ENUM_NORMALIZATION_V1"

METHOD = '''    @staticmethod  # FOCUS_ENUM_NORMALIZATION_V1
    def _focused_input(observation):
        """Return True only when raw accessibility evidence marks an input focused.

        AT-SPI commonly stringifies a focused state as
        "<enum ATSPI_STATE_FOCUSED of type Atspi.StateType>", not "focused".
        Accept both forms, while keeping the check limited to input roles and
        explicit positive focus states.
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
                states = [states]
            if not isinstance(states, (list, tuple, set)):
                continue

            for state in states:
                raw = str(state).strip().casefold()
                # Plain values are used by some accessibility providers/tests.
                if raw == "focused":
                    return True

                # PyAtspi's enum string form includes this exact enum name.
                # The NOT_FOCUSED spelling cannot match this token.
                upper = raw.upper()
                if "ATSPI_STATE_FOCUSED" in upper:
                    return True

                # Also accept common dotted enum renderings, e.g.
                # Atspi.StateType.FOCUSED, without accepting NOT_FOCUSED.
                if upper.endswith(".FOCUSED"):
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
        print("AT-SPI focus-enum normalization is already installed.")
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
        target.name + ".before_focus_enum_fix_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".bak"
    )
    shutil.copy2(target, backup)

    updated = "".join(lines[: start - 1]) + METHOD + "\n" + "".join(lines[end:])
    try:
        ast.parse(updated)
    except SyntaxError as exc:
        shutil.copy2(backup, target)
        print(f"ERROR: patched source did not parse; original restored: {exc}", file=sys.stderr)
        return 2

    target.write_text(updated, encoding="utf-8")
    print(f"Backup: {backup}")
    print("Installed: BrowserStepVerifier now recognizes AT-SPI FOCUSED enum strings.")
    print("Click behavior, input-role checks, controller flow, and fail-closed behavior remain intact.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
