from __future__ import annotations

from datetime import datetime
from pathlib import Path
import shutil
import sys


OLD = '''        if target == "click_element":
            if "|" not in query:
                return {
                    "decision": "unsupported",
                    "reason": "Browser click query must use role|accessible label.",
                }
            role, label = query.split("|", 1)
            if role.strip() not in {"text_input", "link", "push button"} or not label.strip():
                return {
                    "decision": "unsupported",
                    "reason": "Browser click target role or label is invalid.",
                }
'''

NEW = '''        if target == "click_element":
            if "|" not in query:
                return {
                    "decision": "unsupported",
                    "reason": "Browser click query must use role|accessible label.",
                }

            raw_role, raw_label = query.split("|", 1)
            role_key = raw_role.strip().casefold()
            if role_key.startswith("role="):
                role_key = role_key[len("role="):].strip()
            role_key = " ".join(role_key.replace("_", " ").replace("-", " ").split())

            role_aliases = {
                "text input": "text_input",
                "textbox": "text_input",
                "text box": "text_input",
                "searchbox": "text_input",
                "search box": "text_input",
                "entry": "text_input",
                "input": "text_input",
                "combo box": "text_input",
                "combobox": "text_input",
                "link": "link",
                "hyperlink": "link",
                "anchor": "link",
                "push button": "push button",
                "pushbutton": "push button",
                "button": "push button",
            }
            role = role_aliases.get(role_key, "")
            label = raw_label.strip().strip('"').strip("'").strip()

            # Log only the schema, not the label or page content.
            print(
                "[Iterative GUI] Click schema: "
                f"received_role={raw_role.strip()!r}, "
                f"normalized_role={role or 'unsupported'!r}, "
                f"label_present={bool(label)}"
            )

            if role not in {"text_input", "link", "push button"}:
                return {
                    "decision": "unsupported",
                    "reason": (
                        "Unsupported browser click role: "
                        f"{raw_role.strip()!r}. Use text_input, link, or push button."
                    ),
                }
            if not label:
                return {
                    "decision": "unsupported",
                    "reason": "Browser click label is empty; refusing to guess a target.",
                }
            query = f"{role}|{label}"
'''

PROMPT_OLD = '''- For browser/click_element, query MUST be "role|exact accessible label".
  Use role text_input for the YouTube search field, link for a video result,
  and push button for a Play control.
'''
PROMPT_NEW = '''- For browser/click_element, query MUST be "role|exact accessible label".
  Use exactly one of these role tokens: text_input, link, push button.
  For the YouTube search field use text_input|Search when Search is the exact
  accessible label in the latest observation. For a video use link|<exact label>.
  For a Play control use push button|<exact label>. Do not invent a label.
'''


def main() -> int:
    root = Path(sys.argv[1]).expanduser().resolve() if len(sys.argv) > 1 else Path.cwd().resolve()
    module = root / "modules/agents/iterative_gui.py"
    test_source = Path(__file__).parent / "tests/unit/test_iterative_gui_click_roles.py"
    test_target = root / "tests/unit/test_iterative_gui_click_roles.py"

    if not module.is_file():
        print(f"Ruby iterative GUI module not found: {module}")
        return 2
    if not test_source.is_file():
        print(f"Hotfix test file missing: {test_source}")
        return 2

    source = module.read_text(encoding="utf-8")
    if NEW in source:
        print("Click-role hotfix is already installed; no changes made.")
        return 0
    if OLD not in source:
        print("Could not locate the exact click-role validation block. No changes made.")
        return 3
    if PROMPT_OLD not in source:
        print("Could not locate the expected planner prompt block. No changes made.")
        return 3

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = module.with_name(module.name + f".before_click_role_fix_{stamp}.bak")
    shutil.copy2(module, backup)

    updated = source.replace(OLD, NEW, 1).replace(PROMPT_OLD, PROMPT_NEW, 1)
    module.write_text(updated, encoding="utf-8")

    test_target.parent.mkdir(parents=True, exist_ok=True)
    if test_target.exists():
        test_backup = test_target.with_name(test_target.name + f".before_click_role_fix_{stamp}.bak")
        shutil.copy2(test_target, test_backup)
        print(f"Test backup: {test_backup}")
    shutil.copy2(test_source, test_target)

    print(f"Backup: {backup}")
    print("Click-role normalization and safe schema diagnostics installed.")
    print("Empty labels and unknown roles still fail closed; no target is guessed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
