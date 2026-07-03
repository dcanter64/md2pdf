from __future__ import annotations

import argparse
import html
import re
from datetime import date
from pathlib import Path

import fitz


SCRIPT_FOLDER = Path(__file__).resolve().parent
INPUT_FOLDER = SCRIPT_FOLDER / "MDs2Convert"
OUTPUT_FOLDER = SCRIPT_FOLDER / "ConvertedPDFs"

LOG_FILE_NAME = "_conversion_log.md"
BOOK_FILE_NAME = "Combined Book.pdf"
MAX_FILE_SIZE_MB = 50

PAGE_SIZE = fitz.paper_rect("letter")
BODY_RECT = fitz.Rect(78, 72, PAGE_SIZE.width - 78, PAGE_SIZE.height - 78)
FOOTER_Y = PAGE_SIZE.height - 42

BOOK_CSS = """
body {
  color: #1d1a17;
  font-family: Georgia, "Times New Roman", serif;
  font-size: 11.4pt;
  line-height: 1.45;
  text-align: justify;
}
h1 {
  break-before: page;
  color: #161412;
  font-size: 26pt;
  font-weight: 700;
  line-height: 1.12;
  margin: 0 0 28pt;
  text-align: center;
}
h2 {
  color: #201c18;
  font-size: 17pt;
  font-weight: 700;
  line-height: 1.18;
  margin: 28pt 0 12pt;
  text-align: left;
}
h3 {
  color: #2a2520;
  font-size: 13.5pt;
  font-weight: 700;
  margin: 20pt 0 8pt;
}
p {
  margin: 0 0 9pt;
  text-indent: 18pt;
}
h1 + p, h2 + p, h3 + p, blockquote p, li p {
  text-indent: 0;
}
ul, ol {
  margin: 0 0 10pt 22pt;
}
li {
  margin: 0 0 5pt;
}
blockquote {
  border-left: 2pt solid #8f7d63;
  color: #3f3932;
  font-style: italic;
  margin: 12pt 18pt;
  padding: 0 0 0 12pt;
}
code {
  background-color: #f4f0ea;
  font-family: "Courier New", monospace;
  font-size: 9.5pt;
}
pre {
  background-color: #f4f0ea;
  margin: 10pt 0;
  padding: 8pt;
}
hr {
  color: #8f7d63;
  margin: 20pt 40pt;
}
"""


def sanitize_filename(name: str) -> str:
    """Return a Windows-safe filename stem."""
    sanitized = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    sanitized = sanitized.strip(" .")
    sanitized = re.sub(r"\s+", " ", sanitized)
    return sanitized or "untitled"


def strip_frontmatter(markdown: str) -> str:
    lines = markdown.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                return "\n".join(lines[index + 1 :]).lstrip()
    return "\n".join(lines)


def title_from_markdown(markdown: str, fallback: str) -> str:
    for line in strip_frontmatter(markdown).splitlines():
        match = re.match(r"^\s*#\s+(.+?)\s*$", line)
        if match:
            return re.sub(r"[*_`]+", "", match.group(1)).strip()
    return fallback


def render_inline(text: str) -> str:
    placeholders: list[str] = []

    def stash_code(match: re.Match[str]) -> str:
        placeholders.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00{len(placeholders) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash_code, text)
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"__(.+?)__", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"(?<!_)_(?!_)(.+?)(?<!_)_(?!_)", r"<em>\1</em>", text)
    for index, value in enumerate(placeholders):
        text = text.replace(f"\x00{index}\x00", value)
    return text


def paragraph_html(lines: list[str]) -> str:
    text = " ".join(line.strip() for line in lines if line.strip())
    return f"<p>{render_inline(text)}</p>"


def list_html(lines: list[str], ordered: bool) -> str:
    tag = "ol" if ordered else "ul"
    items = []
    pattern = r"^\s*\d+[.)]\s+(.+)$" if ordered else r"^\s*[-*+]\s+(.+)$"
    for line in lines:
        match = re.match(pattern, line)
        if match:
            items.append(f"<li>{render_inline(match.group(1).strip())}</li>")
    return f"<{tag}>" + "".join(items) + f"</{tag}>"


def blockquote_html(lines: list[str]) -> str:
    stripped = [re.sub(r"^\s*>\s?", "", line) for line in lines]
    blocks = markdown_to_html("\n".join(stripped))
    return f"<blockquote>{blocks}</blockquote>"


def markdown_to_html(markdown: str) -> str:
    markdown = strip_frontmatter(markdown)
    lines = markdown.splitlines()
    blocks: list[str] = []
    buffer: list[str] = []
    index = 0

    def flush_paragraph() -> None:
        if buffer:
            blocks.append(paragraph_html(buffer))
            buffer.clear()

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_paragraph()
            code_lines: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            blocks.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
        elif not stripped:
            flush_paragraph()
        elif re.match(r"^\s*#{1,6}\s+", line):
            flush_paragraph()
            hashes, heading = re.match(r"^\s*(#{1,6})\s+(.+?)\s*$", line).groups()
            level = min(len(hashes), 3)
            blocks.append(f"<h{level}>{render_inline(heading)}</h{level}>")
        elif re.match(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", line):
            flush_paragraph()
            blocks.append("<hr />")
        elif re.match(r"^\s*>\s?", line):
            flush_paragraph()
            quote_lines = []
            while index < len(lines) and re.match(r"^\s*>\s?", lines[index]):
                quote_lines.append(lines[index])
                index += 1
            blocks.append(blockquote_html(quote_lines))
            continue
        elif re.match(r"^\s*[-*+]\s+", line):
            flush_paragraph()
            list_lines = []
            while index < len(lines) and re.match(r"^\s*[-*+]\s+", lines[index]):
                list_lines.append(lines[index])
                index += 1
            blocks.append(list_html(list_lines, ordered=False))
            continue
        elif re.match(r"^\s*\d+[.)]\s+", line):
            flush_paragraph()
            list_lines = []
            while index < len(lines) and re.match(r"^\s*\d+[.)]\s+", lines[index]):
                list_lines.append(lines[index])
                index += 1
            blocks.append(list_html(list_lines, ordered=True))
            continue
        else:
            buffer.append(line)

        index += 1

    flush_paragraph()
    return "\n".join(blocks)


def unique_output_path(output_folder: Path, stem: str) -> Path:
    candidate = output_folder / f"{stem}.pdf"
    counter = 2
    while candidate.exists():
        candidate = output_folder / f"{stem} ({counter}).pdf"
        counter += 1
    return candidate


def rectfn(rect_num: int, filled: bool) -> tuple[fitz.Rect, fitz.Rect, fitz.Matrix]:
    return PAGE_SIZE, BODY_RECT, fitz.Matrix(1, 1)


def add_page_numbers(pdf_path: Path) -> None:
    with fitz.open(pdf_path) as document:
        for page_index, page in enumerate(document, start=1):
            page.insert_text(
                (PAGE_SIZE.width / 2 - 10, FOOTER_Y),
                str(page_index),
                fontsize=9,
                fontname="times-roman",
                color=(0.35, 0.32, 0.28),
            )
        document.saveIncr()


def write_pdf(html_body: str, output_path: Path) -> None:
    story = fitz.Story(f"<main>{html_body}</main>", user_css=BOOK_CSS, em=12)
    writer = fitz.DocumentWriter(str(output_path))
    try:
        story.write(writer, rectfn)
    finally:
        writer.close()
    add_page_numbers(output_path)


def convert_markdown(md_path: Path, output_folder: Path) -> tuple[bool, str]:
    file_size_mb = md_path.stat().st_size / (1024 * 1024)
    if file_size_mb > MAX_FILE_SIZE_MB:
        return False, f"Skipped: file is {file_size_mb:.1f} MB, above {MAX_FILE_SIZE_MB} MB limit"

    try:
        markdown = md_path.read_text(encoding="utf-8-sig")
        title = sanitize_filename(title_from_markdown(markdown, md_path.stem))
        output_path = unique_output_path(output_folder, title)
        write_pdf(markdown_to_html(markdown), output_path)
        return True, f"Converted: {output_path.name}"
    except UnicodeDecodeError:
        return False, "Skipped: file is not valid UTF-8 text"
    except Exception as exc:
        return False, f"Skipped: {type(exc).__name__}: {exc}"


def convert_combined_book(md_files: list[Path], output_folder: Path, book_name: str) -> tuple[bool, str]:
    try:
        html_parts = []
        for md_path in md_files:
            markdown = md_path.read_text(encoding="utf-8-sig")
            html_parts.append(markdown_to_html(markdown))

        book_path = output_folder / sanitize_filename(Path(book_name).stem)
        output_path = unique_output_path(output_folder, book_path.stem)
        write_pdf("\n".join(html_parts), output_path)
        return True, f"Combined book: {output_path.name}"
    except Exception as exc:
        return False, f"Combined book skipped: {type(exc).__name__}: {exc}"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert Markdown files in a folder to book-styled PDFs.")
    parser.add_argument(
        "--input",
        type=Path,
        default=INPUT_FOLDER,
        help=f"Folder containing Markdown files. Defaults to {INPUT_FOLDER}",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_FOLDER,
        help=f"Folder for PDF output. Defaults to {OUTPUT_FOLDER}",
    )
    parser.add_argument(
        "--combine",
        action="store_true",
        help="Also create one combined PDF from all Markdown files in filename order.",
    )
    parser.add_argument(
        "--book-name",
        default=BOOK_FILE_NAME,
        help=f"Filename for --combine output. Defaults to {BOOK_FILE_NAME}",
    )
    return parser.parse_args()


def write_log(log_path: Path, log_entries: list[str], input_folder: Path, output_folder: Path) -> None:
    header = [
        "md2pdf conversion log",
        f"Converted on: {date.today().isoformat()}",
        f"Input folder: {input_folder}",
        f"Output folder: {output_folder}",
        "",
    ]
    log_path.write_text("\n".join(header + log_entries) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    input_folder = args.input.expanduser().resolve()
    output_folder = args.output.expanduser().resolve()

    print("md2pdf book-style converter")
    print(f"Input folder: {input_folder}")
    print(f"Output folder: {output_folder}")

    if not input_folder.exists() or not input_folder.is_dir():
        print("Input folder does not exist. Create it or pass a folder with --input.")
        return

    output_folder.mkdir(parents=True, exist_ok=True)
    md_files = sorted(input_folder.rglob("*.md"))

    if not md_files:
        print("No Markdown files found.")
        write_log(output_folder / LOG_FILE_NAME, ["No Markdown files found."], input_folder, output_folder)
        return

    print(f"Found {len(md_files)} Markdown file(s).")
    log_entries: list[str] = []
    converted_count = 0
    skipped_count = 0

    for index, md_path in enumerate(md_files, start=1):
        print(f"[{index}/{len(md_files)}] Processing {md_path.name}...")
        success, message = convert_markdown(md_path, output_folder)
        if success:
            converted_count += 1
        else:
            skipped_count += 1

        log_line = f"{md_path}: {message}"
        log_entries.append(log_line)
        print(f"  {message}")

    if args.combine:
        success, message = convert_combined_book(md_files, output_folder, args.book_name)
        log_entries.append("")
        log_entries.append(message)
        print(f"  {message}")
        if success:
            converted_count += 1
        else:
            skipped_count += 1

    summary = f"Done. Converted {converted_count}; skipped {skipped_count}."
    print(summary)
    log_entries.append("")
    log_entries.append(summary)
    write_log(output_folder / LOG_FILE_NAME, log_entries, input_folder, output_folder)
    print(f"Log written to {output_folder / LOG_FILE_NAME}")


if __name__ == "__main__":
    main()
