"""Every page script parses as the module it is served as: a name declared twice stops the whole page, and the tests
that import the pure modules never load app.js, which needs a document."""
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
NODE = shutil.which("node")


def syntax_error(text: str) -> str:
    """Node's complaint about `text` as an ES module, "" where it parses."""
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "script.mjs"
        p.write_text(text, encoding="utf-8")
        r = subprocess.run([NODE, "--check", str(p)], capture_output=True, text=True, encoding="utf-8")
        return "" if r.returncode == 0 else r.stderr


@unittest.skipUnless(NODE, "needs Node")
class ScriptsParse(unittest.TestCase):
    def test_every_script(self):
        files = sorted((ROOT / "site_src").glob("*.js"))
        self.assertIn("app.js", [f.name for f in files])
        for f in files:
            with self.subTest(f.name):
                self.assertEqual(syntax_error(f.read_text(encoding="utf-8")), "")

    def test_a_name_declared_twice_is_caught(self):
        self.assertIn("already been declared", syntax_error("const a = 1;\nfunction a() {}\n"))


if __name__ == "__main__":
    unittest.main()
