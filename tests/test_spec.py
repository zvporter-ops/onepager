"""Tests for the JSON spec builder and the CLI."""
import contextlib
import io
import json
import pathlib
import tempfile
import unittest

from onepager import cli, guard, spec as spec_mod

HERE = pathlib.Path(__file__).resolve().parent.parent


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


def write_spec(directory, **overrides):
    spec = json.loads((HERE / "examples/brief.json").read_text())
    spec.update(overrides)
    path = pathlib.Path(directory) / "spec.json"
    path.write_text(json.dumps(spec))
    return path


class StoryTests(unittest.TestCase):
    def test_example_spec_builds_a_story(self):
        spec = json.loads((HERE / "examples/brief.json").read_text())
        story = spec_mod.build_story(spec)
        self.assertGreater(len(story), 5)
        text = guard.authored_text(story)
        self.assertIn("Q3 Delivery Review", text)
        self.assertGreater(len(text), 400)

    def test_table_cells_reach_the_collector(self):
        spec = json.loads((HERE / "examples/brief.json").read_text())
        text = guard.authored_text(spec_mod.build_story(spec))
        self.assertIn("Pilot duration", text)
        self.assertIn("six weeks", text)

    def test_bullets_are_rendered(self):
        spec = {"sections": [{"heading": "h", "bullets": ["one item"]}]}
        text = guard.authored_text(spec_mod.build_story(spec))
        self.assertIn("one item", text)

    def test_empty_table_raises(self):
        spec = {"sections": [{"heading": "h", "table": {"header": [], "rows": []}}]}
        with self.assertRaises(ValueError):
            spec_mod.build_story(spec)

    def test_style_override_applies(self):
        st = spec_mod.styles({"body": {"fontSize": 11}})
        self.assertEqual(st["body"].fontSize, 11)
        self.assertEqual(st["title"].fontName, "Helvetica-Bold")


class CliTests(unittest.TestCase):
    def test_calibrate_exits_zero(self):
        code, out, _ = run(["calibrate"])
        self.assertEqual(code, 0)
        self.assertIn("OK", out)

    def test_build_writes_a_one_page_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "brief.pdf"
            code, out, _ = run(["build", "--spec", str(HERE / "examples/brief.json"),
                                "--out", str(target)])
            self.assertEqual(code, 0)
            self.assertIn("1 page", out)
            self.assertTrue(target.read_bytes().startswith(b"%PDF-"))

    def test_pages_command_counts_the_built_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "brief.pdf"
            run(["build", "--spec", str(HERE / "examples/brief.json"), "--out", str(target)])
            code, out, _ = run(["pages", "--pdf", str(target)])
            self.assertEqual(code, 0)
            self.assertIn("1 page(s)", out)

    def test_banned_claim_stops_the_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = write_spec(tmp, banned=[{"pattern": "reversible", "reason": "test ban"}])
            target = pathlib.Path(tmp) / "brief.pdf"
            code, out, _ = run(["build", "--spec", str(spec), "--out", str(target)])
            self.assertEqual(code, 1)
            self.assertIn("REFUSING TO BUILD", out)
            self.assertIn("test ban", out)
            self.assertFalse(target.exists())

    def test_missing_required_figure_stops_the_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = write_spec(tmp, required=["a figure that is not there"])
            target = pathlib.Path(tmp) / "brief.pdf"
            code, out, _ = run(["build", "--spec", str(spec), "--out", str(target)])
            self.assertEqual(code, 1)
            self.assertIn("missing load-bearing items", out)

    def test_overlong_copy_is_refused_and_leaves_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            filler = {"sections": [{"heading": f"section {i}",
                                    "paragraphs": ["A long sentence of ordinary copy. " * 6]}
                                   for i in range(60)]}
            spec = write_spec(tmp, required=[], banned=[], **filler)
            target = pathlib.Path(tmp) / "brief.pdf"
            code, out, _ = run(["build", "--spec", str(spec), "--out", str(target)])
            self.assertEqual(code, 1)
            self.assertIn("trim the copy", out)
            self.assertFalse(target.exists())

    def test_missing_spec_file_exits_two(self):
        code, _, err = run(["build", "--spec", "/nope/spec.json", "--out", "/tmp/x.pdf"])
        self.assertEqual(code, 2)
        self.assertIn("no such spec", err)

    def test_missing_pdf_exits_two(self):
        code, _, err = run(["pages", "--pdf", "/nope/x.pdf"])
        self.assertEqual(code, 2)
        self.assertIn("no such file", err)


if __name__ == "__main__":
    unittest.main()
