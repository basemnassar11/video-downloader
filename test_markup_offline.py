"""Text the app shows is plain text: libadwaita reads row, toast and banner text as Pango markup by default.

Markup parsing blanks any text with a stray "&" or "<" (most links, "Tom & Jerry"), so every such widget is made
with use_markup=False, and an Adw.StatusPage description (always markup) goes through GLib.markup_escape_text.
"""
import ast
import glob
import os
import pathlib
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
MARKUP_BY_DEFAULT = {"ActionRow", "SwitchRow", "ExpanderRow", "ComboRow", "SpinRow", "Toast", "Banner"}


def calls(path):
    for node in ast.walk(ast.parse(pathlib.Path(path).read_text(), path)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            yield node


def escaped(arg):
    """A constant, or an expression whose every non-None branch escapes its text."""
    if isinstance(arg, ast.Constant):
        return True
    if isinstance(arg, ast.IfExp):
        return escaped(arg.body) and escaped(arg.orelse)
    return isinstance(arg, ast.Call) and getattr(arg.func, "attr", None) == "markup_escape_text"


class PlainText(unittest.TestCase):
    def test_presentation_modules(self):
        bad = []
        for path in sorted(glob.glob(os.path.join(ROOT, "*.py")) + glob.glob(os.path.join(ROOT, "tools", "*.py"))):
            if os.path.basename(path).startswith("test_"):
                continue
            for call in calls(path):
                where = f"{os.path.relpath(path, ROOT)}:{call.lineno}"
                f = call.func
                if isinstance(f.value, ast.Name) and f.value.id == "Adw" and f.attr in MARKUP_BY_DEFAULT:
                    plain = any(k.arg == "use_markup" and isinstance(k.value, ast.Constant) and k.value.value is False
                                for k in call.keywords)
                    if not plain:
                        bad.append(f"{where}: Adw.{f.attr}(...) needs use_markup=False")
                elif f.attr == "set_description" and call.args and not escaped(call.args[0]):
                    bad.append(f"{where}: set_description(...) needs GLib.markup_escape_text")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
