# Hand Writer

Hand Writer turns source documents into print ready, 300 DPI A4 PDFs with large English handwriting. The default is Reenie Beanie, a loose ballpoint style; `--font dawning` selects a flowing cursive style based on a person's handwriting. Words share a baseline and line size, with subtle variation between lines. The white page has one black vertical guide on the left and one black horizontal guide near the top, with writing inset from both. DOCX tables keep their cells, and simple flow diagrams use drawn boxes and arrows.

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

PDFs appear in `Output/` with the same relative folder and base filename. The command converts each supported document without opening the web studio. DOCX conversion keeps paragraph order, headings, simple tables, and inline raster images. Images become black line art; their existing labels are preserved rather than rewritten. Source fonts, colors, merged table geometry, Word shapes, and SmartArt are not reproduced. PDF input currently supplies text only. Legacy `.doc` files and scanned PDFs are unsupported; scanned PDFs need OCR before conversion. Unsupported or unreadable files are reported, while other documents continue.

Convert one document with:

```powershell
python cli.py --input Input/assignment.docx
```

The renderer also accepts a topic for AI generated text:

```powershell
python cli.py --topic "Laws of Thermodynamics" --subject Physics
```

Use `--font` to choose a handwriting style and `--font-size` to change writing size and line spacing together. Missing characters fall back through bundled handwriting fonts and installed system fonts; conversion reports a code point if no available face can draw it. `--paper` and `--ink` can override the top-and-left guide and black defaults for individual runs. `--paper double_border` remains as a compatibility alias for the same guide layout. `--jitter` controls line-to-line variation from 0 (uniform) to 4 (strong); the default is 2 for small natural shifts. For the first-page header, `--date` uses `dd|mm|yy` by default; `--student-name`, `--student-id`, and `--student-class` place optional details above the top guide.

## Tables and flow diagrams

DOCX tables are rendered as handwritten cells with slightly uneven pen rules. Text and Markdown inputs can use pipe tables. Explicit bracketed arrow chains become flow diagrams, including when written in a DOCX paragraph:

```text
| Part | Input | Result |
| --- | --- | --- |
| Leaf | Light + CO2 | Glucose |

[Sunlight + Water + CO2] -> [Green leaf] -> [Glucose + Oxygen]
```

The sample `Input/human_handwriting_sample.docx` was converted to one-page A4 PDFs in `Output/human_handwriting_reenie.pdf` and `Output/human_handwriting_dawning.pdf`. Runtime samples stay local and are not included in clones.

Reenie Beanie is designed by James Grieshaber and [based on ballpoint handwriting](https://github.com/google/fonts/blob/main/ofl/reeniebeanie/DESCRIPTION.en_us.html). Dawning of a New Day is designed by Kimberly Geswein and [based on a friend's handwriting](https://github.com/google/fonts/blob/main/ofl/dawningofanewday/DESCRIPTION.en_us.html). Their SIL Open Font Licenses are included in `fonts/OFL-ReenieBeanie.txt` and `fonts/OFL-DawningofaNewDay.txt`.

## Create a personal handwriting asset

`Bad Script` and `Ritviks Handwriting` are now available as human-designed options. Bad Script's SIL Open Font License is in `fonts/OFL-BadScript.txt`; Ritvik Kar's use and redistribution terms are in `fonts/ReadMe-RitviksHandwriting.txt`. They are other people's handwriting, not yours. To collect your letter shapes and connected cursive samples, run:

```powershell
python tools/create_handwriting_capture_sheet.py
```

Print `Output/personal_handwriting_capture_sheet.pdf`, fill both pages in your usual writing, then send a clear, flat scan or photo. `Input/` and `Output/` are ignored by Git, so the filled sample stays local unless you share it.

## Interactive studio

Run `run.bat` or start the web server:

```powershell
python server.py
```

Open <http://localhost:5050>. The studio supports live handwriting previews and PDF export. Its initial settings match headless output: white A4, left and top black guides, generous writing inset, loose ballpoint handwriting, subtle variation between lines, and black ink. Pipe tables and bracketed arrow chains work in the text editor.

## Project map

See [docs/PROJECT_MAP.md](docs/PROJECT_MAP.md) for file ownership, conversion flow, and verification commands.
