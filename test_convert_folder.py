from pathlib import Path
import tempfile
import unittest

import fitz

import convert_folder


class ConvertFolderTests(unittest.TestCase):
    def test_sanitize_filename_replaces_windows_reserved_characters(self) -> None:
        self.assertEqual(
            convert_folder.sanitize_filename(' Hello: Bad/File*Name?. '),
            "Hello_ Bad_File_Name_",
        )

    def test_markdown_to_html_renders_common_book_markup(self) -> None:
        html = convert_folder.markdown_to_html(
            """---
title: Test
---
# Chapter One

First **bold** paragraph.

> Quoted text.

- One
- Two
"""
        )

        self.assertIn("<h1>Chapter One</h1>", html)
        self.assertIn("<strong>bold</strong>", html)
        self.assertIn("<blockquote>", html)
        self.assertIn("<ul><li>One</li><li>Two</li></ul>", html)
        self.assertNotIn("title: Test", html)

    def test_convert_markdown_writes_pdf_with_text(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            md_path = root / "Sample.md"
            output_folder = root / "out"
            output_folder.mkdir()
            md_path.write_text(
                "# Sample Chapter\n\nHello from md2pdf.\n\n## Section\n\nSecond paragraph.",
                encoding="utf-8",
            )

            success, message = convert_folder.convert_markdown(md_path, output_folder)

            self.assertTrue(success, message)
            pdf_path = output_folder / "Sample Chapter.pdf"
            self.assertTrue(pdf_path.exists())
            with fitz.open(pdf_path) as document:
                text = "\n".join(page.get_text("text") for page in document)
            self.assertIn("Sample Chapter", text)
            self.assertIn("Hello from md2pdf.", text)

    def test_write_log_uses_runtime_folders(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            log_path = root / convert_folder.LOG_FILE_NAME
            input_folder = root / "input"
            output_folder = root / "output"

            convert_folder.write_log(log_path, ["No Markdown files found."], input_folder, output_folder)

            log_text = log_path.read_text(encoding="utf-8")
            self.assertIn("md2pdf conversion log", log_text)
            self.assertIn(f"Input folder: {input_folder}", log_text)
            self.assertIn(f"Output folder: {output_folder}", log_text)


if __name__ == "__main__":
    unittest.main()
