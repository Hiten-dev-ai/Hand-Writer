# Hand Writer project map

## Context and coverage

Hand Writer converts DOCX, text based PDF, TXT, and Markdown source documents into handwritten A4 PDFs. Python owns the headless CLI, document extraction, Pillow rendering, and the local web studio. The root of this project is this directory. Repository setup uses the `main` branch and GitHub repository `Hiten-dev-ai/Hand-Writer`.

Reviewed 2026-10-09. Coverage includes every accessible first party code, configuration, documentation, and font asset in this project. `Input/` and `Output/` are runtime folders; their contents are ignored. Existing output files are local generated artifacts and remain untouched. Python bytecode caches are generated and ignored. Font files are cataloged by filename and consumer; their binary contents were not reviewed. No automated test suite is configured.

Read this map before the source files. Setup and usage commands are in [README.md](../README.md); runtime dependencies are declared in [requirements.txt](../requirements.txt).

## Behavior lookup

| Behavior / search terms | Owner | Caller / consumer | Verification |
| --- | --- | --- | --- |
| Convert all documents in `Input/` to `Output/` PDFs | [`cli.py`: `main`, `_run_batch`] | User runs `python cli.py`; calls [`engine/document_loader.py`](../engine/document_loader.py) and [`engine/renderer.py`](../engine/renderer.py) | Run `python cli.py` with source documents in `Input/` |
| Convert one DOCX, PDF, TXT, or Markdown file | [`engine/document_loader.py`: `load_document_text`, `_load_docx`, `_load_pdf`] | [`cli.py`: `_render_one`] | Run `python cli.py --input Input/name.docx` or use a supported input extension |
| Render black handwriting on blank A4 pages | [`engine/renderer.py`: `HandwritingRenderer`, `create_paper_background`, `_get_ink_rgb`, `export_pdf`] | CLI and [`server.py`](../server.py) | Inspect generated PDF page size and rendered page |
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
| Rendering and fonts | Extracted text becomes multi-page A4 raster pages and a 300 DPI PDF | [`engine/renderer.py`](../engine/renderer.py), [`fonts/`](../fonts/) | Renderer loads font paths from `FONT_MAP`; PDF dimensions are based on 2480 x 3508 pixels at 300 DPI |
| AI generation | Requests Gemini content when configured, otherwise returns a local fallback assignment | [`engine/ai_generator.py`](../engine/ai_generator.py) | Called by the CLI and local HTTP handler; reads `GEMINI_API_KEY` without storing it |
| Interactive studio | Serves static UI, preview images, AI responses, and exported PDFs | [`server.py`](../server.py), [`static/`](../static/) | Browser requests are handled by `AssignmentHandler`; server binds port 5050 |
| Project setup | Documents runtime commands and excludes private/generated folder contents | [`README.md`](../README.md), [`requirements.txt`](../requirements.txt), [`.gitignore`](../.gitignore), [`run.bat`](../run.bat) | `run.bat` opens the local web server; Python packages are installed from requirements |

## Runtime contracts

- Batch mode scans `Input/` recursively and mirrors source subfolders in `Output/`. Supported extensions are `.docx`, `.pdf`, `.txt`, `.md`, and `.markdown`.
- DOCX extraction preserves body paragraph order and table rows. PDF extraction uses PDFium text content. Source formatting and embedded images are not preserved; scanned/image-only PDFs and legacy `.doc` files are reported as unsupported.
- Each successful source writes the same relative path with a `.pdf` extension under `Output/`. Inputs that would map to the same output path are skipped to prevent collisions. Unreadable documents are reported and do not stop later conversions.
- CLI and web defaults are plain white pages, black ink, same ink for headings/body, and 300 DPI. `HandwritingRenderer` uses a 2480 x 3508 pixel page canvas.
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
| `cli.py` | First party headless entry point, single file and batch orchestration | `main`, `_run_batch`, `_render_one` |
| `server.py` | First party local HTTP server and API routes | `AssignmentHandler`, `run_server` |
| `engine/__init__.py` | First party engine package marker | Engine package |
| `engine/ai_generator.py` | First party Gemini integration and offline content fallback | `generate_assignment_with_ai`, `generate_fallback_assignment` |
| `engine/document_loader.py` | First party DOCX/PDF/TXT/Markdown text extraction | `load_document_text`, `_load_docx`, `_load_pdf` |
| `engine/renderer.py` | First party A4 layout, handwriting, pagination, and PDF output | `HandwritingRenderer` |
| `static/app.js` | First party browser actions, payload settings, preview, and PDF export | `/api/*` calls |
| `static/index.html` | First party studio layout and default controls | `paper-select`, `ink-select`, `heading-ink-select` |
| `static/style.css` | First party browser studio styling | Static UI |
| `fonts/Caveat-Regular.ttf` | First party bundled font asset | `FONT_MAP.caveat` |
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

Map scope reviewed: all first party files listed above, the CLI and HTTP entry points, dependency declarations, renderer defaults, document readers, static controls, and font consumers. Commands are documented from source; the batch conversion and generated PDF are verified separately in the task report. No configured automated tests, OCR pipeline, or external hosted service has been verified.
