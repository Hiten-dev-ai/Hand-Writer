# Hand Writer project map

## Context and coverage

Hand Writer converts DOCX, text based PDF, TXT, and Markdown source documents into handwritten A4 PDFs. Python owns the headless CLI, document extraction, Pillow rendering, and the local web studio. The root of this project is this directory. Repository setup uses the `main` branch and GitHub repository `Hiten-dev-ai/Hand-Writer`.

Coverage was broadly reviewed 2026-10-09 and renderer/CLI behavior was rechecked 2026-10-11. Coverage includes every accessible first party code, configuration, documentation, and font asset in this project. `Input/` and `Output/` are runtime folders; their contents are ignored and local. Python bytecode caches are generated and ignored. Font files are cataloged by filename and consumer; their binary internals were not reviewed. Added Bad Script, Ritviks Handwriting, Reenie Beanie, and Dawning of a New Day assets and licenses were checked against their upstream sources. No automated test suite is configured.

Read this map before the source files. Setup and usage commands are in [README.md](../README.md); runtime dependencies are declared in [requirements.txt](../requirements.txt).

## Behavior lookup

| Behavior / search terms | Owner | Caller / consumer | Verification |
| --- | --- | --- | --- |
| Convert all documents in `Input/` to `Output/` PDFs | [`cli.py`: `main`, `_run_batch`] | User runs `python cli.py`; calls [`engine/document_loader.py`](../engine/document_loader.py) and [`engine/renderer.py`](../engine/renderer.py) | Run `python cli.py` with source documents in `Input/` |
| Convert one DOCX, PDF, TXT, or Markdown file | [`engine/document_loader.py`: `load_document_blocks`, `load_document_text`, `_load_docx`, `_load_pdf`] | [`cli.py`: `_render_one`] | Run `python cli.py --input Input/name.docx` or use a supported input extension |
| Preserve DOCX tables and inline images; draw pipe tables and flow diagrams | [`engine/page_layout.py`](../engine/page_layout.py): `PageLayout`, `structure_blocks`; [`engine/document_loader.py`](../engine/document_loader.py): `load_document_blocks` | [`engine/renderer.py`](../engine/renderer.py): `render_document`, `render_assignment`; CLI and studio | Convert a DOCX with table cells and a bracketed arrow chain; inspect cell wrapping, boxes, arrows, and pagination |
| Render A4 pages with top-left guides, optional first-page header, font-scaled spacing, numbered margin tags, glyph fallback, and subtle line/repeated-word variation | [`engine/renderer.py`](../engine/renderer.py): `HandwritingRenderer`, `_font_for_text`, `_font_runs`, `create_paper_background`; [`engine/page_layout.py`](../engine/page_layout.py): `PageLayout.paragraph`, `word_shape_scale` | CLI and [`server.py`](../server.py) | Convert a Markdown assignment with mixed-case identifiers, non-ASCII symbols, student header fields, and numbered answers; inspect glyphs, A4 placement, baselines, and pagination |
| Collect a personal handwriting sample | [`tools/create_handwriting_capture_sheet.py`](../tools/create_handwriting_capture_sheet.py): `first_page`, `second_page`, `main` | User prints and fills the generated `Output/personal_handwriting_capture_sheet.pdf` | Run `python tools/create_handwriting_capture_sheet.py`; inspect both A4 pages |
| Generate assignment text from a topic | [`engine/ai_generator.py`: `generate_assignment_with_ai`] | CLI `--topic`; web `POST /api/generate-ai` | Optional Gemini request uses `GEMINI_API_KEY`; offline fallback is in the same module |
| Preview or export from the browser | [`server.py`: `AssignmentHandler`, `run_server`] | [`static/app.js`](../static/app.js) sends `/api/render`, `/api/generate-ai`, and `/api/export-pdf` | Run `python server.py`; open `http://localhost:5050` |

## Architecture and areas

```text
Input files -> cli.py -> engine/document_loader.py -> engine/renderer.py -> Output PDFs
Topic prompt -> cli.py or static/app.js -> engine/ai_generator.py -> renderer or browser editor
Browser -> server.py -> renderer -> browser preview / Output PDF
```

| Area | Purpose | Files | Relationships |
| --- | --- | --- | --- |
| Headless workflow | Selects a single source or batch input, reports per-file failures, and writes PDFs | [`cli.py`](../cli.py), [`engine/document_loader.py`](../engine/document_loader.py) | Uses renderer and AI generator; fixed folders are rooted beside `cli.py` |
| Rendering and fonts | Structured blocks become A4 raster pages and a 300 DPI PDF | [`engine/renderer.py`](../engine/renderer.py), [`engine/page_layout.py`](../engine/page_layout.py), [`fonts/`](../fonts/) | Renderer loads `FONT_MAP`; `PageLayout` handles default guide and blank pages plus DOCX blocks; legacy ruled text uses `_render_legacy_assignment`; PDF canvas is 2480 x 3508 pixels at 300 DPI |
| AI generation | Requests Gemini content when configured, otherwise returns a local fallback assignment | [`engine/ai_generator.py`](../engine/ai_generator.py) | Called by the CLI and local HTTP handler; reads `GEMINI_API_KEY` without storing it |
| Interactive studio | Serves static UI, preview images, AI responses, and exported PDFs | [`server.py`](../server.py), [`static/`](../static/) | Browser requests are handled by `AssignmentHandler`; server binds port 5050 |
| Project setup and sample capture | Documents runtime commands and excludes private/generated folder contents | [`README.md`](../README.md), [`requirements.txt`](../requirements.txt), [`.gitignore`](../.gitignore), [`run.bat`](../run.bat), [`tools/create_handwriting_capture_sheet.py`](../tools/create_handwriting_capture_sheet.py) | `run.bat` opens the local web server; capture sheet uses Pillow already declared in requirements |

## Runtime contracts

- Batch mode scans `Input/` recursively and mirrors source subfolders in `Output/`. Supported extensions are `.docx`, `.pdf`, `.txt`, `.md`, and `.markdown`.
- DOCX `load_document_blocks` keeps body paragraph order, heading styles, rectangular table cells, and inline raster images. Images become monochrome and retain their existing labels. Source fonts, colors, merged-cell geometry, Word shapes, and SmartArt are not reproduced. The legacy `load_document_text` API still flattens DOCX tables for text consumers. PDF input uses PDFium text content; PDF figures, scanned/image-only PDFs, and legacy `.doc` files remain unsupported.
- Each successful source writes the same relative path with a `.pdf` extension under `Output/`. Inputs that would map to the same output path are skipped to prevent collisions. Unreadable documents are reported and do not stop later conversions.
- CLI, web, and renderer defaults are white A4 pages with one black vertical guide on the left and one black horizontal guide near the top, black ink, large Reenie Beanie ballpoint handwriting, and small line-level variation (jitter 2.0) at 300 DPI. The legacy `double_border` paper value remains an alias. Words share a baseline within each line; scale, baseline, indent, word spacing, and paragraph line advance vary slightly between lines. Repeated words receive subtle deterministic width and height changes; other words keep their font shape, and uppercase words no longer receive per-letter width distortion. Numeric text uses regular-weight Ink Free handwritten glyphs, including answer numbers and first-page header digits. Table cells and flow diagrams keep their geometry aligned; table rows and interior columns vary by a few pixels, and shared row borders are drawn once. `HandwritingRenderer` uses a 2480 x 3508 pixel page canvas. Dawning of a New Day is a selectable cursive option whose capitals share a normalized cap height; its capital I uses a compact Ink Free glyph in mixed-case identifiers and acronyms. Missing glyphs try other bundled handwriting faces first, then installed symbol/script fonts; an unavailable code point raises a readable conversion error instead of rendering a tofu box.
- The CLI `--date`, `--student-name`, `--student-id`, and `--student-class` options draw an optional first-page header above the top guide. Header text is sized to use its available cell space; the date is centered in the left header cell and aligned above the horizontal guide, while student details form a vertically spaced stack at upper right, share a left edge, and sit 100 pixels from the page's right edge. The class precedes the roll number; both use matching regular-weight Ink Free print, smaller than the name. `--font-size` controls writing size and scales line spacing proportionally. For top-left guide pages, numbered Markdown lines such as `1) Answer` place the regular-weight number outside the vertical guide in the left gutter and the answer in the writing area.
- Bundled faces represent other handwriting styles, not the user's handwriting. The capture-sheet generator collects isolated glyphs plus connected writing. Personal font creation is an optional later workflow requiring filled sheets; it is not needed for the current human handwriting target.
- `reenie` is James Grieshaber's loose ballpoint handwriting font; `dawning` is Kimberly Geswein's cursive font based on a friend's handwriting. Their upstream SIL Open Font Licenses are bundled. `bad_script` is Roman Shchyukin's cursive handwriting font; `ritviks` is Ritvik Kar's rougher student font. All are selectable CLI and studio options.
- `python cli.py --input <path>` converts one file. `python cli.py --topic <text>` uses AI/fallback generation. `python cli.py` runs batch mode. `python server.py` serves the web studio on port 5050.
- HTTP endpoints are `POST /api/render`, `POST /api/generate-ai`, `POST /api/export-pdf`, and `GET /output/<filename>`. Local output is written under `Output/`.
- `GEMINI_API_KEY` is optional. Without a key or a successful API response, `engine/ai_generator.py` returns its fallback assignment.

## File inventory

| Path | Classification and role | Owner / key symbols |
| --- | --- | --- |
| `.gitignore` | First party configuration; ignores user documents, rendered output, Python caches, and local secrets | Project setup |
| `README.md` | First party usage guide | Setup and workflows |
| `requirements.txt` | First party dependency declarations: Pillow, PDFium, python-docx | Runtime setup |
| `run.bat` | First party Windows launcher for the local web server | Interactive studio |
| `tools/create_handwriting_capture_sheet.py` | First party Pillow utility; creates a two-page A4 form for isolated glyphs and connected handwriting | `first_page`, `second_page`, `main` |
| `cli.py` | First party headless entry point, single file and batch orchestration | `main`, `_run_batch`, `_render_one` |
| `server.py` | First party local HTTP server and API routes | `AssignmentHandler`, `run_server` |
| `engine/__init__.py` | First party engine package marker | Engine package |
| `engine/ai_generator.py` | First party Gemini integration and offline content fallback | `generate_assignment_with_ai`, `generate_fallback_assignment` |
| `engine/document_loader.py` | First party structured DOCX loading and PDF/TXT/Markdown text extraction | `load_document_blocks`, `load_document_text`, `_load_docx`, `_load_pdf` |
| `engine/renderer.py` | First party A4 layout, handwriting, pagination, and PDF output | `HandwritingRenderer` |
| `engine/page_layout.py` | First party structured layout, wrapped table cells, monochrome illustrations, and pen-drawn flow diagrams | `PageLayout`, `structure_blocks` |
| `static/app.js` | First party browser actions, payload settings, preview, and PDF export | `/api/*` calls |
| `static/index.html` | First party studio layout and default controls | `paper-select`, `ink-select`, `heading-ink-select` |
| `static/style.css` | First party browser studio styling | Static UI |
| `fonts/Caveat-Regular.ttf` | First party bundled font asset | `FONT_MAP.caveat` |
| `fonts/BadScript-Regular.ttf` | First party bundled cursive font asset, sourced from alexeiva/badscript | `FONT_MAP.bad_script` |
| `fonts/OFL-BadScript.txt` | Upstream SIL Open Font License for Bad Script | `fonts/BadScript-Regular.ttf` |
| `fonts/RitviksHandwriting.ttf` | First party bundled handwritten font asset, by student creator Ritvik Kar | `FONT_MAP.ritviks` |
| `fonts/ReadMe-RitviksHandwriting.txt` | Creator's free-use and redistribution terms, included with the font | `fonts/RitviksHandwriting.ttf` |
| `fonts/ReenieBeanie.ttf` | Upstream ballpoint handwriting font from google/fonts, designed by James Grieshaber | `FONT_MAP.reenie` |
| `fonts/OFL-ReenieBeanie.txt` | Upstream SIL Open Font License | `fonts/ReenieBeanie.ttf` |
| `fonts/DawningofaNewDay.ttf` | Upstream cursive font from google/fonts, designed by Kimberly Geswein | `FONT_MAP.dawning` |
| `fonts/OFL-DawningofaNewDay.txt` | Upstream SIL Open Font License | `fonts/DawningofaNewDay.ttf` |
| `fonts/Inkfree.ttf` | First party bundled font asset | `FONT_MAP.ink_free` |
| `fonts/Kalam-Regular.ttf` | First party bundled font asset | `FONT_MAP.kalam` |
| `fonts/LHANDW.TTF` | First party bundled font asset | `FONT_MAP.lucida` |
| `fonts/PatrickHand-Regular.ttf` | First party bundled font asset | `FONT_MAP.patrick_hand` |
| `fonts/segoepr.ttf` | First party bundled font asset | `FONT_MAP.segoe_print` |
| `fonts/segoesc.ttf` | First party bundled font asset | `FONT_MAP.segoe_script` |
| `Input/.gitkeep` | First party placeholder; keeps the ignored runtime input directory available after clone | Batch source directory |
| `Output/.gitkeep` | First party placeholder; keeps the ignored runtime output directory available after clone | Generated PDF directory |
| `docs/PROJECT_MAP.md` | First party navigation map | This document |
| `Input/*` except `.gitkeep` | Runtime user documents; ignored and not inspected or committed | `cli.py`, `engine/document_loader.py` |
| `Output/*` except `.gitkeep` | Generated PDFs and previews; ignored and preserved locally | `cli.py`, `server.py` |
| `**/__pycache__/*` | Generated Python bytecode cache; ignored | Python runtime |

## Verification record

On 2026-10-12, text was extracted from the three DBMS prompt PDFs and answer-only Markdown inputs were converted through the CLI into separate A4, 300-DPI PDFs: Assignment 3 (8 pages), Assignment 4 (5 pages), and Assignment 5 (6 pages). Page contact sheets and selected full-resolution pages were inspected for the black-ink header, margins, pagination, tables, and diagrams. The Assignment 3 answers state Department and Age as assumptions because those attributes are missing from the source schemas.

On 2026-10-12, the Dawning renderer stopped varying uppercase glyph widths individually, normalized capital height, switched mixed-case capital I to the accepted Ink Free print glyph, and added bundled/system glyph fallback with an explicit error for unavailable code points. Default line jitter is now 2.0; only repeated words receive a 1% deterministic size change. A mixed-script glyph preview rendered accented Latin, Greek, math symbols, Hindi, Arabic, and Japanese. The three DBMS PDFs were regenerated at A4/300 DPI with 8, 5, and 6 pages; a 19-page contact sheet and full-resolution samples were inspected for text, margins, tables, diagrams, and clipping.

Affected scope reviewed: DOCX block loading, CLI single-file conversion, structured page layout, renderer defaults, both HTTP font defaults, studio font selection, and the added Reenie Beanie/Dawning font assets and upstream licenses. The mixed-case DOCX paragraph, four-row/three-column table, and three-node flow were converted through the CLI with both new fonts. Both exported PDFs were one-page A4 at 300 DPI and their rasterized pages were visually inspected. Checks passed for retained table cells, flow nodes, repeatable rendering, monochrome output, and an image-only DOCX retaining its embedded diagram. On 2026-10-12, the COA Assignment 1 Markdown sample was re-rendered through the CLI as a three-page A4 PDF at 300 DPI and visually inspected; regular-weight numerals, answer numbers outside the vertical guide, centered date placement, enlarged and left-aligned header rows at the right edge, matching class/roll-number print, class-before-roll-number order, single-stroked shared table edges, subtle box-size variation, normalized Dawning capitals, the Ink Free acronym I in RISC/CISC, repeated-word width and height variation with fixed baselines, and keeping the third answer with its flow diagram were confirmed. The source assignment heading is `Assignment - 1`. Earlier capture-sheet and font-candidate checks remain recorded in their generated local artifacts. No configured automated suite, OCR pipeline, or external hosted service has been verified.
