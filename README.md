# md2pdf

A local Python converter that turns Markdown files into neatly formatted PDFs.

The converter:

- Finds `.md` files in `MDs2Convert`.
- Writes one book-styled PDF per Markdown file.
- Can also create one combined book PDF from all Markdown files in filename order.
- Uses readable serif typography, page margins, heading hierarchy, block quotes, lists, code blocks, and page numbers.
- Creates a `ConvertedPDFs` output folder.
- Writes a simple conversion log.

## Install

From PowerShell in this project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Run

On Windows, double-click:

```text
run_md2pdf.bat
```

The batch file creates `.venv` if needed, installs dependencies, creates `MDs2Convert` and `ConvertedPDFs`, then runs the converter with `--combine`.

Put Markdown files in:

```text
MDs2Convert
```

Finished PDFs are written to:

```text
ConvertedPDFs
```

## Command Line

With the virtual environment activated:

```powershell
python convert_folder.py
```

Create individual PDFs plus one combined book:

```powershell
python convert_folder.py --combine
```

Use custom folders:

```powershell
python convert_folder.py --input ".\MDs2Convert" --output ".\ConvertedPDFs" --combine
```

Choose the combined book filename:

```powershell
python convert_folder.py --combine --book-name "My Book.pdf"
```

## Markdown Support

The built-in formatter supports common book manuscript markup:

- YAML frontmatter is skipped.
- `#`, `##`, and lower headings become book headings.
- Paragraphs are justified and indented.
- `**bold**`, `*italic*`, and inline code are styled.
- Bullet lists, numbered lists, block quotes, fenced code blocks, and horizontal rules are rendered.

## Test

```powershell
.\.venv\Scripts\python.exe -m unittest
```

## License

MIT License. See `LICENSE` for details.
