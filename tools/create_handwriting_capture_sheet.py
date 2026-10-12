"""Create printable sheets for collecting a personal handwriting sample."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Output" / "personal_handwriting_capture_sheet.pdf"
DPI = 300
PAGE = (2480, 3508)  # A4 at 300 DPI
INK = (20, 20, 20)
GUIDE = (190, 190, 190)
LABEL = (128, 128, 128)
FAINT = (225, 225, 225)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(ROOT / "fonts" / name), size)


def centered(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str,
             selected_font: ImageFont.FreeTypeFont, fill: tuple[int, int, int]) -> None:
    bounds = draw.textbbox((0, 0), text, font=selected_font)
    draw.text((xy[0] - (bounds[2] - bounds[0]) / 2,
               xy[1] - (bounds[3] - bounds[1]) / 2 - bounds[1]),
              text, font=selected_font, fill=fill)


def first_page() -> Image.Image:
    page = Image.new("RGB", PAGE, "white")
    draw = ImageDraw.Draw(page)
    title = font("segoepr.ttf", 56)
    body = font("segoepr.ttf", 31)
    guide_label = font("segoepr.ttf", 27)
    prompt = font("segoepr.ttf", 29)

    draw.text((110, 92), "Your handwriting — letter samples", font=title, fill=INK)
    draw.text((112, 172), "Write one large sample in each box. Use the natural cursive style you want on the pages.",
              font=body, fill=LABEL)
    draw.text((112, 218), "Keep letters familiar; do not copy the faint printed labels as handwriting.",
              font=body, fill=LABEL)

    left, right = 110, PAGE[0] - 110
    columns = 7
    cell_w = (right - left) // columns
    cell_h = 218
    y = 380
    sections = [
        ("Lowercase", list("abcdefghijklmnopqrstuvwxyz")),
        ("Uppercase", list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")),
        ("Digits", list("0123456789")),
        ("Punctuation and symbols", [".", ",", "?", "!", ":", ";", "'", '"', "-", "(", ")", "/", "&", "+"]),
    ]

    for section_name, characters in sections:
        draw.text((left + 2, y), section_name, font=prompt, fill=LABEL)
        y += 47
        for start in range(0, len(characters), columns):
            row = characters[start:start + columns]
            for column, character in enumerate(row):
                x0 = left + column * cell_w
                x1 = x0 + cell_w - 7
                y1 = y + cell_h - 10
                draw.rectangle((x0, y, x1, y1), outline=GUIDE, width=2)
                centered(draw, (x0 + 28, y + 30), character, guide_label, FAINT)
            y += cell_h
        y += 19

    draw.text((left, PAGE[1] - 122),
              "A phone scan is fine. Keep the page flat, in focus, and evenly lit; send the completed pages.",
              font=body, fill=LABEL)
    return page


def second_page() -> Image.Image:
    page = Image.new("RGB", PAGE, "white")
    draw = ImageDraw.Draw(page)
    title = font("segoepr.ttf", 56)
    body = font("segoepr.ttf", 30)
    prompt_font = font("segoepr.ttf", 32)

    draw.text((110, 92), "Your handwriting — connected writing", font=title, fill=INK)
    draw.text((112, 172), "Copy each sentence twice in your usual writing. Keep your natural joins and spacing.",
              font=body, fill=LABEL)
    draw.text((112, 216), "Do not try to make it neat or match the printed prompt's shape.",
              font=body, fill=LABEL)

    prompts = [
        "The quick brown fox jumps over the lazy dog.",
        "Sphinx of black quartz, judge my vow.",
        "Pack my box with five dozen liquor jugs.",
        "How vexingly quick daft zebras jump!",
        "The five boxing wizards jump quickly.",
    ]
    left = 112
    y = 315
    section_h = 365
    write_h = 126
    for index, prompt in enumerate(prompts, start=1):
        draw.text((left, y), f"{index}.", font=body, fill=LABEL)
        draw.text((left + 54, y), prompt, font=prompt_font, fill=LABEL)
        for repeat in range(2):
            box_y = y + 48 + repeat * (write_h + 10)
            draw.rounded_rectangle((left, box_y, PAGE[0] - left, box_y + write_h),
                                   radius=7, outline=GUIDE, width=2)
        y += section_h

    draw.text((left, y + 4), "Free writing", font=prompt_font, fill=LABEL)
    draw.text((left, y + 50), "Write a few natural lines. Include capitals, numbers, commas, and full stops.",
              font=body, fill=LABEL)
    draw.rounded_rectangle((left, y + 99, PAGE[0] - left, PAGE[1] - 105),
                           radius=8, outline=GUIDE, width=2)
    return page


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pages = [first_page(), second_page()]
    pages[0].save(OUTPUT, "PDF", resolution=DPI, save_all=True, append_images=pages[1:])
    print(f"Created {OUTPUT} (2 pages, A4, {DPI} DPI).")


if __name__ == "__main__":
    main()
