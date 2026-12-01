import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

# accessibility.py imports pyatspi at module load. Tests patch the traversal
# function, so a minimal import shim is sufficient on non-GUI test runners.
try:
    import pyatspi as _pyatspi  # noqa: F401
except Exception:
    sys.modules.setdefault("pyatspi", SimpleNamespace())

from modules.automation.accessibility import get_browser_address_bar_value_in_frame


class FakeText:
    def __init__(self, value):
        self.value = value
    def getText(self, _start, _end):
        return self.value


class FakeNode:
    def __init__(self, value="math", *, element_id="urlbar-input", tag="input",
                 class_name="urlbar-input textbox-input", editable_error=None,
                 text_error=None, text_value=None):
        self.value = value
        self.element_id = element_id
        self.tag = tag
        self.class_name = class_name
        self.editable_error = editable_error
        self.text_error = text_error
        self.text_value = value if text_value is None else text_value
    def get_attributes(self):
        return {"id": self.element_id, "tag": self.tag, "class": self.class_name}
    def queryEditableText(self):
        if self.editable_error:
            raise self.editable_error
        return FakeText(self.value)
    def queryText(self):
        if self.text_error:
            raise self.text_error
        return FakeText(self.text_value)


def item(node):
    return {"role": "combo box", "node": node, "name": "not-used"}


class TestFirefoxAddressBarReader(unittest.TestCase):
    def test_reads_exact_urlbar_value(self):
        node = FakeNode("math")
        with patch("modules.automation.accessibility.get_ui_elements", return_value=[item(node)]):
            self.assertEqual(get_browser_address_bar_value_in_frame(object()), "math")

    def test_uses_text_interface_when_editable_text_fails(self):
        node = FakeNode("math", editable_error=NotImplementedError())
        with patch("modules.automation.accessibility.get_ui_elements", return_value=[item(node)]):
            self.assertEqual(get_browser_address_bar_value_in_frame(object()), "math")

    def test_rejects_conflicting_interfaces(self):
        node = FakeNode("math", text_value="physics")
        with patch("modules.automation.accessibility.get_ui_elements", return_value=[item(node)]):
            self.assertIsNone(get_browser_address_bar_value_in_frame(object()))

    def test_rejects_ambiguous_address_bars(self):
        with patch("modules.automation.accessibility.get_ui_elements",
                   return_value=[item(FakeNode()), item(FakeNode())]):
            self.assertIsNone(get_browser_address_bar_value_in_frame(object()))

    def test_rejects_non_urlbar_combo_box(self):
        node = FakeNode(element_id="google-search-input")
        with patch("modules.automation.accessibility.get_ui_elements", return_value=[item(node)]):
            self.assertIsNone(get_browser_address_bar_value_in_frame(object()))

    def test_rejects_missing_frame(self):
        self.assertIsNone(get_browser_address_bar_value_in_frame(None))


if __name__ == "__main__":
    unittest.main()
