"""tools/: operator scripts compile on the Python 3 standard library."""

import py_compile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"


class ToolsTest(unittest.TestCase):
    def test_each_tool_compiles(self):
        files = sorted(TOOLS.glob("*.py"))
        self.assertTrue(files)
        for f in files:
            with self.subTest(f.name):
                py_compile.compile(str(f), cfile="/dev/null", doraise=True)


if __name__ == "__main__":
    unittest.main()
