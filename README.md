# Hand Writer

Hand Writer turns source documents into print ready, 300 DPI A4 PDFs with handwritten text. The headless workflow uses plain white pages and black ink by default.

## Headless conversion

1. Install Python 3.10+.
2. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Put `.docx`, text based `.pdf`, `.txt`, or `.md` files in `Input/` or its subfolders.
4. Run:

   ```powershell
   python cli.py
   ```

PDFs appear in `Output/` with the same relative folder and base filename. The command converts each supported document without opening the web studio. Conversion keeps text, not source formatting or embedded images. Legacy `.doc` files and scanned PDFs are unsupported; scanned PDFs need OCR before conversion. Unsupported or unreadable files are reported, while other documents continue.

Convert one document with:

```powershell
python cli.py --input Input/assignment.docx
```

The renderer also accepts a topic for AI generated text:

```powershell
python cli.py --topic "Laws of Thermodynamics" --subject Physics
```

Use `--font` to choose a handwriting style. `--paper` and `--ink` can override the blank A4 and black defaults for individual runs.

## Interactive studio

Run `run.bat` or start the web server:

```powershell
python server.py
```

Open <http://localhost:5050>. The studio supports live handwriting previews and PDF export. Its initial settings match headless output: blank white A4, black body ink, and one ink color throughout.

## Project map

See [docs/PROJECT_MAP.md](docs/PROJECT_MAP.md) for file ownership, conversion flow, and verification commands.
