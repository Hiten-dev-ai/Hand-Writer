"""Headless CLI for converting documents into handwritten A4 PDFs."""

import argparse
from datetime import datetime
from pathlib import Path

from engine.ai_generator import generate_assignment_with_ai
from engine.document_loader import SUPPORTED_EXTENSIONS, load_document_blocks
from engine.renderer import FONT_MAP, INK_PRESETS, HandwritingRenderer

PROJECT_DIR = Path(__file__).resolve().parent
INPUT_DIR = PROJECT_DIR / "Input"
OUTPUT_DIR = PROJECT_DIR / "Output"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Convert documents to large handwritten A4 PDFs with natural line variation")
    parser.add_argument(
        "--input", "-i", type=str,
        help="Convert one DOCX, text-based PDF, TXT, or Markdown file",
    )
    parser.add_argument("--topic", "-t", type=str, help="Generate assignment content from a topic")
    parser.add_argument("--subject", "-s", type=str, default="", help="Optional subject name")
    parser.add_argument(
        "--output", "-o", type=str, default=None,
        help="Output PDF path; single inputs default to Output/<input-name>.pdf",
    )
    parser.add_argument(
        "--font", "-f", type=str, default="student_cursive", choices=list(FONT_MAP.keys()),
        help="Handwriting font style (default: student_cursive)",
    )
    parser.add_argument("--font-size", type=int, default=72, help="Handwriting size (default: 72 pt); line spacing scales with it")
    parser.add_argument(
        "--paper", "-p", type=str, default="top_left_guides",
        choices=["ruled_margin", "ruled_plain", "grid", "blank", "top_left_guides", "double_border", "transparent_notebook"],
        help="Paper style (default: white A4 with black top and left guides)",
    )
    parser.add_argument(
        "--ink", type=str, default="classic_black", choices=list(INK_PRESETS.keys()),
        help="Pen ink color (default: black)",
    )
    parser.add_argument(
        "--heading-ink", type=str, default="same", choices=["auto_black", "same"],
        help="Heading ink mode (default: same as body)",
    )
    parser.add_argument("--jitter", type=float, default=2.5, help="Line-to-line variation (0.0 to 4.0; default: 2.5)")
    parser.add_argument(
        "--date", type=str, default=datetime.today().strftime("%d|%m|%y"),
        help="Date text for paper styles that include a header",
    )
    parser.add_argument("--student-name", type=str, default="", help="First-page student name in the top header")
    parser.add_argument("--student-id", type=str, default="", help="First-page student ID in the top header")
    parser.add_argument("--student-class", type=str, default="", help="First-page class in the top header")
    parser.add_argument(
        "--header-font-size", type=int, default=52,
        help="Header font size for student name/date/roll no (default: 52 pt, fixed from body scaling)",
    )
    return parser


def _render_pdf(text: str | list[dict], output_path: Path, args: argparse.Namespace) -> int:
    renderer = HandwritingRenderer(
        font_key=args.font,
        paper_style=args.paper,
        ink_style=args.ink,
        heading_ink=args.heading_ink,
        font_size=args.font_size,
        header_font_size=args.header_font_size,
        jitter_level=args.jitter,
        date_text=args.date,
        subject_text=args.subject,
        student_name=args.student_name,
        student_id=args.student_id,
        student_class=args.student_class,
        dpi=300,
    )
    pages = renderer.render_document(text) if isinstance(text, list) else renderer.render_assignment(text)
    renderer.export_pdf(pages, str(output_path))
    print(f"Created {output_path} ({len(pages)} page(s), A4, 300 DPI).")
    return len(pages)


def _resolve_input(value: str) -> Path | None:
    path = Path(value)
    if path.is_file():
        return path.resolve()
    candidate = INPUT_DIR / path.name
    if candidate.is_file():
        return candidate
    return None


def _resolve_output(value: str | None, default_name: str) -> Path:
    if not value:
        return OUTPUT_DIR / default_name
    path = Path(value)
    if not path.is_absolute() and path.parent == Path("."):
        return OUTPUT_DIR / path
    return path


def _render_one(source: Path, output_path: Path, args: argparse.Namespace) -> bool:
    try:
        text = load_document_blocks(source)
        _render_pdf(text, output_path, args)
        return True
    except Exception as exc:
        print(f"Could not convert {source.name}: {exc}")
        return False


def _run_batch(args: argparse.Namespace) -> int:
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(
        (path for path in INPUT_DIR.rglob("*") if path.is_file()),
        key=lambda path: path.relative_to(INPUT_DIR).as_posix().casefold(),
    )
    documents = [path for path in files if path.suffix.lower() in SUPPORTED_EXTENSIONS]
    unsupported = [
        path for path in files
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS
        and not path.name.startswith(".")
        and not path.name.startswith("~$")
        and path.name.lower() != "desktop.ini"
    ]

    errors = 0
    for path in unsupported:
        print(f"Unsupported input format: {path.relative_to(INPUT_DIR)}")
        errors += 1

    counts = {}
    for path in documents:
        key = path.relative_to(INPUT_DIR).with_suffix(".pdf").as_posix().casefold()
        counts[key] = counts.get(key, 0) + 1

    converted = 0
    for source in documents:
        relative_output = source.relative_to(INPUT_DIR).with_suffix(".pdf")
        key = relative_output.as_posix().casefold()
        if counts[key] > 1:
            print(f"Skipped {source.relative_to(INPUT_DIR)}: another input has the same output name.")
            errors += 1
            continue
        output_path = OUTPUT_DIR / relative_output
        if _render_one(source, output_path, args):
            converted += 1
        else:
            errors += 1

    if not documents and not unsupported:
        print(f"No supported documents found in {INPUT_DIR}.")
    print(f"Batch complete: {converted} converted, {errors} issue(s).")
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.input:
        source = _resolve_input(args.input)
        if source is None:
            print(f"Input file not found: {args.input} (also checked {INPUT_DIR}).")
            return 1
        output_path = _resolve_output(args.output, f"{source.stem}.pdf")
        return 0 if _render_one(source, output_path, args) else 1

    if args.topic:
        print(f"Generating assignment content for: {args.topic}")
        text = generate_assignment_with_ai(args.topic, args.subject)
        output_path = _resolve_output(args.output, "handwritten_assignment.pdf")
        try:
            _render_pdf(text, output_path, args)
            return 0
        except (OSError, ValueError) as exc:
            print(f"Could not create PDF: {exc}")
            return 1

    if args.output:
        print("--output requires --input or --topic; batch output goes to Output/.")
        return 2
    return _run_batch(args)


if __name__ == "__main__":
    raise SystemExit(main())
