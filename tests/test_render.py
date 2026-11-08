"""Tests for the render refusal path."""
import pathlib
import tempfile
import unittest
from unittest import mock

from reportlab.platypus import PageBreak, Paragraph

from onepager import pages, render, spec as spec_mod

STYLES = spec_mod.styles()


def one_page_story():
    return [Paragraph("a single short paragraph", STYLES["body"])]


def two_page_story():
    return [Paragraph("first page", STYLES["body"]), PageBreak(),
            Paragraph("second page", STYLES["body"])]


class RenderTests(unittest.TestCase):
    def test_one_page_renders_and_reports_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "ok.pdf"
            count, size = render.render_onepage(one_page_story(), target)
            self.assertEqual(count, 1)
            self.assertGreater(size, 500)
            self.assertTrue(target.read_bytes().startswith(b"%PDF-"))

    def test_two_pages_is_refused_and_the_draft_is_deleted(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "two.pdf"
            with self.assertRaises(render.RefusedToBuild) as ctx:
                render.render_onepage(two_page_story(), target)
            message = str(ctx.exception)
            self.assertIn("rendered 2 pages", message)
            self.assertIn("trim the copy", message)
            self.assertIn("frame", message)
            self.assertFalse(target.exists(), "a rejected draft must not be left on disk")

    def test_max_pages_two_allows_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "two.pdf"
            count, _ = render.render_onepage(two_page_story(), target, max_pages=2)
            self.assertEqual(count, 2)
            self.assertTrue(target.exists())

    def test_invalid_header_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "junk.pdf"

            def fake_write(story, path, page=None, marg=None):
                pathlib.Path(path).write_bytes(b"not a pdf")
                return 1

            with mock.patch.object(pages, "write", fake_write):
                with self.assertRaises(render.RefusedToBuild) as ctx:
                    render.render_onepage(one_page_story(), target)
            self.assertIn("valid PDF header", str(ctx.exception))
            self.assertFalse(target.exists())

    def test_refusal_can_be_asked_to_keep_the_draft(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "two.pdf"
            with self.assertRaises(render.RefusedToBuild):
                render.render_onepage(two_page_story(), target, delete_on_refusal=False)
            self.assertTrue(target.exists())


if __name__ == "__main__":
    unittest.main()
