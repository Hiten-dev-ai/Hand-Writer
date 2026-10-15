"""Render large handwritten text with natural line-to-line variation."""

import math
import os
import random
import re
import unicodedata
from typing import List, Dict, Tuple, Optional
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# Base font lookup mapping
FONTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")

FONT_MAP = {
    "student_cursive": os.path.join(FONTS_DIR, "DawningofaNewDay.ttf"),
    "playwrite_cursive": os.path.join(FONTS_DIR, "PlaywriteIN-Ballpoint.ttf"),
    "ink_free": os.path.join(FONTS_DIR, "Inkfree.ttf"),
    "kalam": os.path.join(FONTS_DIR, "Kalam-Regular.ttf"),
    "caveat": os.path.join(FONTS_DIR, "Caveat-Regular.ttf"),
    "patrick_hand": os.path.join(FONTS_DIR, "PatrickHand-Regular.ttf"),
    "segoe_print": os.path.join(FONTS_DIR, "segoepr.ttf"),
    "segoe_script": os.path.join(FONTS_DIR, "segoesc.ttf"),
    "bad_script": os.path.join(FONTS_DIR, "BadScript-Regular.ttf"),
    "indie_flower": os.path.join(FONTS_DIR, "IndieFlower.ttf"),
    "dekko": os.path.join(FONTS_DIR, "Dekko.ttf"),
    "architects": os.path.join(FONTS_DIR, "ArchitectsDaughter.ttf"),
    "ritviks": os.path.join(FONTS_DIR, "RitviksHandwriting.ttf"),
    "reenie": os.path.join(FONTS_DIR, "ReenieBeanie.ttf"),
    "dawning": os.path.join(FONTS_DIR, "DawningofaNewDay.ttf"),
    "lucida": os.path.join(FONTS_DIR, "LHANDW.TTF"),
}

INK_PRESETS = {
    "royal_blue": (24, 62, 148),       # Classic school ballpoint blue
    "gel_navy": (12, 34, 92),          # Dark navy gel pen
    "classic_black": (0, 0, 0),        # Black ballpoint pen
    "blue_black": (20, 44, 88),        # Fountain pen blue-black
    "dark_red": (180, 36, 42),         # Correction / teacher / note red
}

class HandwritingRenderer:
    def __init__(
        self,
        font_key: str = "student_cursive",
        paper_style: str = "top_left_guides",
        ink_style: str = "classic_black",
        heading_ink: str = "same",
        font_size: int = 72,
        jitter_level: float = 2.5,
        dpi: int = 300,
        date_text: str = "",
        subject_text: str = "",
        student_name: str = "",
        student_id: str = "",
        student_class: str = "",
        header_font_size: int = 52,
    ):
        self.font_key = font_key if font_key in FONT_MAP else "student_cursive"
        self.font_path = FONT_MAP.get(self.font_key, FONT_MAP["student_cursive"])
        self.header_font_size = header_font_size
        self.paper_style = paper_style
        self.has_top_left_guides = paper_style in {"top_left_guides", "double_border"}
        self.left_guide_x = 240
        self.top_guide_y = 260
        self.ink_style = ink_style
        self.heading_ink = heading_ink
        self.font_size = font_size
        self.jitter_level = max(0.0, min(4.0, float(jitter_level)))
        self.dpi = dpi
        self.date_text = date_text
        self.subject_text = subject_text
        self.student_name = student_name
        self.student_id = student_id
        self.student_class = student_class
        self._line_styles: Dict[Tuple[int, int], Dict[str, float]] = {}
        self._line_style_seed = 0
        self._font_cache: Dict[Tuple[str, int], ImageFont.FreeTypeFont] = {}
        self._font_candidates_cache: Dict[Tuple[str, int], List[ImageFont.FreeTypeFont]] = {}
        self._glyph_support_cache: Dict[Tuple[str, int, str], bool] = {}
        self._missing_glyph_cache: Dict[Tuple[str, int], Tuple[Tuple[int, int], bytes]] = {}

        # Base A4 dimensions at 300 DPI: 2480 x 3508
        self.width = 2480
        self.height = 3508
        
        # Page layout metrics (at 300 DPI)
        base_line_spacing = 152 if self.has_top_left_guides else 126
        self.line_spacing = max(96, round(base_line_spacing * font_size / 98))
        if self.has_top_left_guides:
            self.top_margin_y = 380
            self.left_margin_x = 350
            self.right_margin_x = self.width - 180
            self.bottom_margin_y = self.height - 200
        else:
            self.top_margin_y = 430
            self.left_margin_x = 380
            self.right_margin_x = self.width - 200
            self.bottom_margin_y = self.height - 180

        # Max lines per page
        self.max_lines = int((self.bottom_margin_y - self.top_margin_y) // self.line_spacing)

        # Preload font instances
        self.font_main = self._font_at(self.font_path, self.font_size)
        self.font_heading = self._font_at(self.font_path, int(self.font_size * 1.15))
        self.font_margin = self._font_at(self.font_path, int(self.font_size * 0.95))
        self.font_small = self._font_at(self.font_path, int(self.font_size * 0.72))
        self.font_bad_script = self._font_at(FONT_MAP["bad_script"], self.font_size)
        self.font_ink_free = self._font_at(FONT_MAP["ink_free"], self.font_size)
        self._number_fonts: Dict[int, ImageFont.FreeTypeFont] = {}

    def _font_path_key(self, path: str) -> str:
        return os.path.normcase(os.path.abspath(path))

    def _font_at(self, path: str, size: int) -> ImageFont.FreeTypeFont:
        size = max(1, int(size))
        key = (self._font_path_key(path), size)
        if key not in self._font_cache:
            self._font_cache[key] = ImageFont.truetype(path, size)
        return self._font_cache[key]

    def _number_font(self, size: int) -> ImageFont.FreeTypeFont:
        """Use clear, regular handwritten numerals at the requested text size."""
        if self._is_student_cursive():
            return self._font_at(FONT_MAP["student_cursive"], size)
        if self._is_reenie():
            return self._font_at(FONT_MAP["reenie"], size)
        if size not in self._number_fonts:
            self._number_fonts[size] = self._font_at(FONT_MAP["ink_free"], size)
        return self._number_fonts[size]

    def _upright_number_font(self, reference_font: ImageFont.FreeTypeFont) -> ImageFont.FreeTypeFont:
        return self._number_font(reference_font.size)

    def _font_for_text(self, text: str, font: ImageFont.FreeTypeFont) -> ImageFont.FreeTypeFont:
        number = text.strip("([{<").rstrip(".,;:!?)]}>")
        if number.isdigit():
            return self._number_font(max(1, font.size))
        if self._font_supports_text(font, text):
            return font
        return next(
            (candidate for candidate in self._font_candidates(font)
             if self._font_supports_text(candidate, text)),
            font,
        )

    def _font_for_char(
        self,
        char: str,
        font: ImageFont.FreeTypeFont,
        occurrence: int = 0,
        char_index: int = 0,
        is_dup: bool = False,
    ) -> ImageFont.FreeTypeFont:
        if self._is_student_cursive(font) or self._is_dawning(font):
            if char.isupper():
                cap_size = int(round(font.size * 0.74))
                return self._font_at(FONT_MAP["caveat"], cap_size)
            if char.isdigit():
                num_size = int(round(font.size * 0.74))
                return self._font_at(FONT_MAP["caveat"], num_size)
            if char in "{}[];":
                return self._font_at(FONT_MAP["kalam"], int(font.size * 0.85))
            if char == "|":
                sym_path = "C:/Windows/Fonts/seguisym.ttf"
                if os.path.isfile(sym_path):
                    return self._font_at(sym_path, font.size)
                return self._font_at(FONT_MAP["segoe_print"], font.size)
            if char in "∩∪⋈∃":
                sym_path = "C:/Windows/Fonts/seguisym.ttf"
                if os.path.isfile(sym_path):
                    return self._font_at(sym_path, font.size)
                return self._font_at(FONT_MAP["segoe_print"], font.size)
            if char in "σπθ÷×→←":
                return self._font_at(FONT_MAP["segoe_print"], font.size)
            if self._font_supports_character(font, char):
                return font
            for candidate in self._font_candidates(font):
                if self._font_supports_character(candidate, char):
                    return candidate
            return font

        if self._font_supports_character(font, char):
            return font
        for candidate in self._font_candidates(font):
            if self._font_supports_character(candidate, char):
                return candidate
        return font

    def _font_candidates(self, font: ImageFont.FreeTypeFont) -> List[ImageFont.FreeTypeFont]:
        cache_key = (self._font_path_key(font.path), font.size)
        if cache_key in self._font_candidates_cache:
            return self._font_candidates_cache[cache_key]
        paths = [font.path]
        paths.extend(FONT_MAP[key] for key in (
            "ink_free", "kalam", "patrick_hand", "caveat", "reenie", "dawning",
            "bad_script", "ritviks", "lucida", "segoe_script", "segoe_print",
        ))
        if os.name == "nt":
            windows_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
            paths.extend(os.path.join(windows_fonts, name) for name in (
                "seguisym.ttf", "cambria.ttc", "symbol.ttf", "arial.ttf", "Nirmala.ttc", "Nirmala.ttf",
                "mangal.ttf", "msyh.ttc", "simhei.ttf", "meiryo.ttc", "malgun.ttf",
                "gulim.ttc", "mingliu.ttc", "batang.ttc", "LeelawUI.ttf", "tahoma.ttf",
                "YuGothM.ttc", "arabtype.ttf",
            ))
        else:
            paths.extend((
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/noto/NotoSansSymbols2-Regular.ttf",
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
            ))

        candidates = []
        seen = set()
        for path in paths:
            key = self._font_path_key(path)
            if key in seen or not os.path.isfile(path):
                continue
            seen.add(key)
            candidates.append(font if key == self._font_path_key(font.path) else self._font_at(path, font.size))
        self._font_candidates_cache[cache_key] = candidates
        return candidates

    def _font_supports_character(self, font: ImageFont.FreeTypeFont, char: str) -> bool:
        if unicodedata.category(char) == "Cf" or char in ("\ufe0e", "\ufe0f"):
            return True
        key = (self._font_path_key(font.path), font.size, char)
        if key not in self._glyph_support_cache:
            try:
                glyph = font.getmask(char)
                font_key = (key[0], font.size)
                if font_key not in self._missing_glyph_cache:
                    # FreeType maps absent characters to the same glyph as unassigned U+0378.
                    missing = font.getmask("\u0378")
                    self._missing_glyph_cache[font_key] = (missing.size, bytes(missing))
                missing_size, missing_bytes = self._missing_glyph_cache[font_key]
                self._glyph_support_cache[key] = (
                    glyph.size != missing_size or bytes(glyph) != missing_bytes
                )
            except (OSError, UnicodeError, ValueError):
                self._glyph_support_cache[key] = False
        return self._glyph_support_cache[key]

    def _font_supports_text(self, font: ImageFont.FreeTypeFont, text: str) -> bool:
        return all(self._font_supports_character(font, char) for char in text)

    def _text_clusters(self, text: str) -> List[str]:
        clusters = []
        join_next = False
        for char in text:
            if clusters and (
                unicodedata.category(char) in {"Mn", "Mc", "Me"}
                or char in ("\u200c", "\u200d", "\ufe0e", "\ufe0f")
                or join_next
            ):
                clusters[-1] += char
            else:
                clusters.append(char)
            join_next = char == "\u200d"
        return clusters

    def _font_runs(
        self, text: str, font: ImageFont.FreeTypeFont
    ) -> List[Tuple[ImageFont.FreeTypeFont, str]]:
        if self._font_supports_text(font, text):
            return [(font, text)]
        candidates = self._font_candidates(font)
        runs: List[Tuple[ImageFont.FreeTypeFont, str]] = []
        for cluster in self._text_clusters(text):
            cluster_font = next(
                (candidate for candidate in candidates if self._font_supports_text(candidate, cluster)),
                None,
            )
            if cluster_font is None:
                for char in cluster:
                    char_font = next(
                        (candidate for candidate in candidates if self._font_supports_character(candidate, char)),
                        None,
                    )
                    if char_font is None:
                        raise ValueError(
                            f"No available font can render {char!r} (U+{ord(char):04X})."
                        )
                    self._append_font_run(runs, char_font, char)
            else:
                self._append_font_run(runs, cluster_font, cluster)
        return runs

    def _append_font_run(
        self, runs: List[Tuple[ImageFont.FreeTypeFont, str]], font: ImageFont.FreeTypeFont, text: str
    ) -> None:
        if runs and self._font_path_key(runs[-1][0].path) == self._font_path_key(font.path):
            runs[-1] = (runs[-1][0], runs[-1][1] + text)
        else:
            runs.append((font, text))

    def _text_bbox(self, text: str, font: ImageFont.FreeTypeFont) -> Tuple[int, int, int, int]:
        cursor = 0.0
        left = top = float("inf")
        right = bottom = float("-inf")
        for run_font, run in self._font_runs(text, font):
            bounds = run_font.getbbox(run)
            left = min(left, cursor + bounds[0])
            top = min(top, bounds[1])
            right = max(right, cursor + bounds[2])
            bottom = max(bottom, bounds[3])
            cursor += run_font.getlength(run)
        if left == float("inf"):
            return (0, 0, 0, 0)
        return (round(left), round(top), round(right), round(bottom))

    def _text_ascent(self, text: str, font: ImageFont.FreeTypeFont) -> int:
        return max((run_font.getmetrics()[0] for run_font, _ in self._font_runs(text, font)), default=font.getmetrics()[0])

    def _draw_text_with_fallback(
        self,
        draw: ImageDraw.ImageDraw,
        text: str,
        font: ImageFont.FreeTypeFont,
        fill,
        origin: Tuple[int, int],
        text_bounds: Optional[Tuple[int, int, int, int]] = None,
    ) -> None:
        bounds = text_bounds or self._text_bbox(text, font)
        cursor = float(origin[0])
        for run_font, run in self._font_runs(text, font):
            run_bounds = run_font.getbbox(run)
            y = origin[1] + bounds[1] - run_bounds[1]
            draw.text((round(cursor), round(y)), run, font=run_font, fill=fill)
            cursor += run_font.getlength(run)

    def _get_ink_rgb(self, role: str = "body") -> Tuple[int, int, int]:
        """Return ink RGB, keeping black ink pure while varying colored ink subtly."""
        if role == "heading" and self.heading_ink == "auto_black":
            base_rgb = INK_PRESETS["classic_black"]
        elif role == "margin" and self.heading_ink == "auto_black":
            base_rgb = INK_PRESETS["classic_black"]
        else:
            base_rgb = INK_PRESETS.get(self.ink_style, INK_PRESETS["royal_blue"])

        if base_rgb == (0, 0, 0):
            return base_rgb

        if self.jitter_level > 0:
            var = int(12 * min(2.5, self.jitter_level))
            r = max(0, min(255, base_rgb[0] + random.randint(-var, var)))
            g = max(0, min(255, base_rgb[1] + random.randint(-var, var)))
            b = max(0, min(255, base_rgb[2] + random.randint(-int(var * 1.2), int(var * 1.2))))
            return (r, g, b)
        return base_rgb

    def _get_line_style(self, page_idx: int, line_idx: int) -> Dict[str, float]:
        """Keep letters steady within a line while varying each line naturally."""
        key = (page_idx, line_idx)
        if key not in self._line_styles:
            rng = random.Random(self._line_style_seed + page_idx * 1_000_003 + line_idx * 7_919)
            amount = min(1.0, self.jitter_level / 4.0)
            # Inconsistent line spacing: human lines vary in vertical distance
            line_gap = rng.uniform(-6.0, 14.0) * amount
            # Line angle offset: 1, 2, 3 degrees max natural tilt across the line
            angle = rng.uniform(-1.2, 1.8) * amount
            self._line_styles[key] = {
                "scale": 1.0,
                "spacing": 1.0 + rng.uniform(-0.025, 0.025) * amount,
                "baseline": rng.uniform(-4.0, 4.0) * amount,
                "line_gap": line_gap,
                "indent": rng.uniform(-8.0, 12.0) * amount,
                "slant": (
                    0.12 + rng.uniform(-0.035, 0.035) * amount
                    if self.font_key == "ink_free" else 0.0
                ),
                "angle": angle,
            }
        return self._line_styles[key]

    def _is_student_cursive(self, font: Optional[ImageFont.FreeTypeFont] = None) -> bool:
        if font is None:
            return self.font_key == "student_cursive"
        return self.font_key == "student_cursive" and self._font_path_key(font.path) == self._font_path_key(self.font_path)

    def _is_dawning(self, font: Optional[ImageFont.FreeTypeFont] = None) -> bool:
        if font is None:
            return self.font_key == "dawning"
        return self.font_key == "dawning" and self._font_path_key(font.path) == self._font_path_key(self.font_path)

    def _is_reenie(self, font: Optional[ImageFont.FreeTypeFont] = None) -> bool:
        if font is None:
            return self.font_key == "reenie"
        return self.font_key == "reenie" and self._font_path_key(font.path) == self._font_path_key(self.font_path)

    def _should_use_print_word(self, word: str) -> bool:
        """Determines if a word should switch to quick print ('less cursive sometimes')."""
        clean = re.sub(r'^[^\w]+|[^\w]+$', '', word)
        if not clean:
            return False
        if clean.isupper() and len(clean) > 1:
            return True
        if any(c.isdigit() for c in clean):
            return True
        if len(clean) == 1 and clean.isupper():
            return True
        # Natural student inconsistency: ~22% of normal body words switch to print
        h = sum(ord(c) for c in clean)
        return (h % 9) in (0, 4)

    def _segment_dawning_word(self, word: str) -> List[Tuple[str, str]]:
        """
        Splits a word into uppercase/digits/symbols vs lowercase runs.
        Uppercase letters, numbers, and symbols use clear handwriting print (Bad Script),
        while lowercase runs connect in Dawning script, ensuring 100% legibility.
        """
        if self._should_use_print_word(word):
            return [("bad", word)]
        parts: List[Tuple[str, str]] = []
        i = 0
        while i < len(word):
            c = word[i]
            if c.isupper() or c.isdigit() or not c.isalpha():
                start = i
                while i < len(word) and (word[i].isupper() or word[i].isdigit() or not word[i].isalpha()):
                    i += 1
                parts.append(("bad", word[start:i]))
            else:
                start = i
                while i < len(word) and word[i].islower():
                    i += 1
                parts.append(("daw", word[start:i]))
        return parts or [("daw", word)]

    def _word_baseline_offset(
        self,
        word: str,
        font: ImageFont.FreeTypeFont,
        scale_factor: float,
    ) -> float:
        """Return a word patch's baseline so every word can share its line baseline."""
        if self._is_student_cursive(font):
            pad = 24
            ascent = int(font.size * 0.82)
            return (pad + ascent) * scale_factor

        if self._is_dawning(font):
            pad = 24
            parts = self._segment_dawning_word(word)
            f_bad = self._font_at(FONT_MAP["bad_script"], font.size)
            ascent = 0
            for font_type, seg in parts:
                f = f_bad if font_type == "bad" else font
                ascent = max(ascent, -f.getbbox(seg, anchor="ls")[1])
            return (pad + ascent) * scale_factor

        if self._is_reenie(font):
            pad = 24
            ascent = 0
            for c in word:
                f = self._font_for_char(c, font)
                b = f.getbbox(c, anchor="ls")
                if b:
                    ascent = max(ascent, -b[1])
            if ascent <= 0:
                ascent = int(font.size * 0.72)
            return (pad + ascent) * scale_factor

        font = self._font_for_text(word, font)
        bbox = self._text_bbox(word, font)
        ascent = self._text_ascent(word, font)
        return (16 - bbox[1] + ascent) * scale_factor

    def create_paper_background(self, page_num: int, total_pages: int = 1) -> Image.Image:
        """Draw printable paper, including the default top and left writing guides."""
        if self.paper_style == "transparent_notebook":
            # Pure white/transparent for printing directly on physical ruled paper sheets
            return Image.new("RGBA", (self.width, self.height), (255, 255, 255, 0))

        # The default page is pure white for black-ink printing.
        bg_color = (255, 255, 255) if self.paper_style == "blank" or self.has_top_left_guides else (252, 251, 248)
        paper = Image.new("RGB", (self.width, self.height), bg_color)
        draw = ImageDraw.Draw(paper)

        if self.paper_style == "blank" or self.has_top_left_guides:
            if self.has_top_left_guides:
                draw.line([(self.left_guide_x, 0), (self.left_guide_x, self.height)], fill=(0, 0, 0), width=2)
                draw.line([(0, self.top_guide_y), (self.width, self.top_guide_y)], fill=(0, 0, 0), width=2)
                if page_num == 1:
                    header_size = max(1, int(getattr(self, "header_font_size", 52)))
                    header_font = ImageFont.truetype(
                        FONT_MAP.get("indie_flower", self.font_path), header_size
                    )
                    header_ink = self._get_ink_rgb("body")
                    if self.date_text:
                        date_size = max(1, int(getattr(self, "header_font_size", 52)))
                        date_font = ImageFont.truetype(
                            FONT_MAP.get("indie_flower", self.font_path), date_size
                        )
                        date_bounds = self._text_bbox(self.date_text, date_font)
                        date_width = date_bounds[2] - date_bounds[0]
                        date_height = date_bounds[3] - date_bounds[1]
                        date_x = (self.left_guide_x - date_width) / 2 - date_bounds[0]
                        date_y = (self.top_guide_y - date_height) / 2 - date_bounds[1]
                        self._draw_text_with_fallback(
                            draw, self.date_text, date_font, header_ink,
                            (round(date_x), round(date_y)), date_bounds,
                        )
                    header_entries = []
                    for line in (self.student_name, self.student_class, self.student_id):
                        if not line:
                            continue
                        line_font = header_font
                        bounds = self._text_bbox(line, line_font)
                        header_entries.append((line, line_font, bounds))

                    header_width = max((bounds[2] - bounds[0] for _, _, bounds in header_entries), default=0)
                    header_left = self.width - 120 - header_width
                    row_spacing = max(65, round(header_font.size * 1.22))
                    total_header_h = len(header_entries) * row_spacing
                    visible_top = max(25, (self.top_guide_y - total_header_h) // 2)
                    for line, line_font, bounds in header_entries:
                        x = header_left - bounds[0]
                        self._draw_text_with_fallback(
                            draw, line, line_font, header_ink, (x, visible_top - bounds[1]), bounds
                        )
                        visible_top += row_spacing
            return paper

        line_color = (195, 213, 233)     # Faint soft blue ruled lines
        top_rule_color = (180, 202, 226) # Slightly deeper blue for top double header line
        red_margin = (232, 126, 126)     # Soft red margin line

        # 1. Ruled Horizontal Lines
        # Top double boundary line
        draw.line([(0, self.top_margin_y), (self.width, self.top_margin_y)], fill=top_rule_color, width=3)
        draw.line([(0, self.top_margin_y + 8), (self.width, self.top_margin_y + 8)], fill=top_rule_color, width=2)

        # Body ruled lines
        for i in range(1, self.max_lines + 1):
            y = self.top_margin_y + i * self.line_spacing
            draw.line([(0, y), (self.width, y)], fill=line_color, width=2)

        # 2. Vertical Margin Line (if notebook_ruled)
        if self.paper_style == "ruled_margin":
            draw.line([(self.left_margin_x, 0), (self.left_margin_x, self.height)], fill=red_margin, width=2)
            draw.line([(self.left_margin_x + 6, 0), (self.left_margin_x + 6, self.height)], fill=red_margin, width=1)

        # 3. Grid style (if selected)
        if self.paper_style == "grid":
            grid_spacing = 60
            grid_color = (215, 228, 240)
            for x in range(grid_spacing, self.width, grid_spacing):
                draw.line([(x, 0), (x, self.height)], fill=grid_color, width=1)
            for y in range(grid_spacing, self.height, grid_spacing):
                draw.line([(0, y), (self.width, y)], fill=grid_color, width=1)

        # 4. Top Header Box: "DATE: ____" & "PAGE NO: ____"
        if self.paper_style in ["ruled_margin", "ruled_plain"]:
            box_w, box_h = 560, 190
            box_x = self.width - box_w - 180
            box_y = 150
            # Outer box
            draw.rectangle(
                [(box_x, box_y), (box_x + box_w, box_y + box_h)],
                outline=red_margin,
                width=2
            )
            # Divider line inside header box
            draw.line(
                [(box_x, box_y + box_h // 2), (box_x + box_w, box_y + box_h // 2)],
                fill=red_margin,
                width=1
            )

            # Printed label headers
            draw.text((box_x + 20, box_y + 24), "DATE:", fill=red_margin, font=self.font_small)
            draw.text((box_x + 20, box_y + box_h // 2 + 24), "PAGE NO:", fill=red_margin, font=self.font_small)

            # Handwritten Date and Page Number
            ink_hdr = self._get_ink_rgb("heading")
            page_str = f"{page_num:02d}"
            draw.text(
                (box_x + 230, box_y + box_h // 2 + 16), page_str, fill=ink_hdr,
                font=self._font_for_text(page_str, self.font_margin),
            )

            if self.date_text:
                self._draw_text_with_fallback(
                    draw, self.date_text, self._upright_number_font(self.font_margin),
                    ink_hdr, (box_x + 190, box_y + 16),
                )

            if self.subject_text and self.paper_style == "ruled_margin":
                subj_ink = self._get_ink_rgb("heading")
                subject = f"Subject: {self.subject_text}"
                subject_bounds = self._text_bbox(subject, self.font_heading)
                self._draw_text_with_fallback(
                    draw, subject, self.font_heading, subj_ink,
                    (self.left_margin_x + 40, 240), subject_bounds,
                )

        return paper

    def _synthesize_word_connected(
        self,
        word: str,
        font: ImageFont.FreeTypeFont,
        ink_color: Tuple[int, int, int],
        is_strikethrough: bool = False,
        scale_factor: float = 1.0,
        slant: float = 0.0,
        word_shape_scale: Tuple[float, float] = (1.0, 1.0),
        rotation: float = 0.0,
        occurrence: int = 0,
    ) -> Image.Image:
        """
        Synthesize authentic student handwriting matching casual cursive-print penmanship:
        - 2x Supersampled Anti-Aliasing (SSAA) downsampled via Lanczos for silky-smooth curves
        - Pure solid core density boost without threshold clipping or stroke fattening
        - Non-rigid 2D elastic coordinate displacement per character (high temperature)
        - Ballpoint pen ink pressure variation and micro-fiber absorption
        - Contextual tracking and micro-baseline wandering
        - Universal math and symbol fallback (relational algebra, calculus, Greek)
        """
        char_list = list(word)
        if not char_list:
            blank = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
            blank.info["baseline_offset"] = 0
            return blank

        scale_sub = 2
        f2_size = int(round(font.size * scale_sub))
        f2_font = self._font_at(font.path, f2_size)

        pad = 24 * scale_sub
        jitter_mult = self.jitter_level / 2.2

        if ink_color in ((0, 0, 0), (10, 10, 10)):
            base_r, base_g, base_b = (0, 0, 0)
        else:
            base_r, base_g, base_b = ink_color

        ascent = int(f2_size * 0.82)
        descent = int(f2_size * 0.38)
        base_y = pad + ascent

        char_data = []
        tracking_var = ((occurrence % 3) - 1) * 0.008
        overlap = -int(round(f2_size * (0.03 + tracking_var)))

        for i, c in enumerate(char_list):
            is_consecutive_dup = (i > 0 and c.lower() == char_list[i - 1].lower())
            f = self._font_for_char(c, f2_font, occurrence=occurrence, char_index=i, is_dup=is_consecutive_dup)
            b = f.getbbox(c, anchor="ls")
            if not b:
                adv = int(f.getlength(c)) or (16 * scale_sub)
                char_data.append((None, adv, 0.0, 0.0, 0.0))
                continue

            adv = int(f.getlength(c))
            tile_pad = 16 * scale_sub
            cw = max(1, b[2] - b[0] + tile_pad * 2)
            ch = max(1, b[3] - b[1] + tile_pad * 2)
            patch_base_x = float(tile_pad - b[0])
            patch_base_y = float(tile_pad - b[1])

            tile = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            tdraw = ImageDraw.Draw(tile)
            tdraw.text((round(patch_base_x), round(patch_base_y)), c, font=f, fill=(base_r, base_g, base_b, 255), anchor="ls")

            alpha = np.array(tile.split()[3], dtype=np.float32)
            if alpha.max() > 10:
                H, W = alpha.shape
                gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)

                freq_x = random.uniform(0.04, 0.08) / scale_sub
                freq_y = random.uniform(0.04, 0.08) / scale_sub
                if is_consecutive_dup:
                    amp_x = random.uniform(0.6, 1.2) * jitter_mult * scale_sub
                    amp_y = random.uniform(0.4, 0.9) * jitter_mult * scale_sub
                    c_rot_base = random.uniform(-1.2, 1.2) * jitter_mult
                    c_drift_base = random.uniform(-1.0, 1.0) * jitter_mult * scale_sub
                else:
                    amp_x = random.uniform(0.3, 0.7) * jitter_mult * scale_sub
                    amp_y = random.uniform(0.2, 0.5) * jitter_mult * scale_sub
                    c_rot_base = random.uniform(-0.8, 0.8) * jitter_mult
                    c_drift_base = random.uniform(-0.6, 0.6) * jitter_mult * scale_sub
                phase_x = random.uniform(0, 6.28)
                phase_y = random.uniform(0, 6.28)

                dx = amp_x * np.sin(gy * freq_y + phase_y)
                dy = amp_y * np.cos(gx * freq_x + phase_x)

                slant_shear = random.uniform(-0.015, 0.020) * jitter_mult
                dx += (gy - H / 2.0) * slant_shear

                map_x = np.clip(gx - dx, 0, W - 1).astype(np.float32)
                map_y = np.clip(gy - dy, 0, H - 1).astype(np.float32)

                x0 = map_x.astype(np.int32)
                y0 = map_y.astype(np.int32)
                x1 = np.clip(x0 + 1, 0, W - 1)
                y1 = np.clip(y0 + 1, 0, H - 1)

                wx = map_x - x0
                wy = map_y - y0

                Ia = alpha[y0, x0]
                Ib = alpha[y1, x0]
                Ic = alpha[y0, x1]
                Id = alpha[y1, x1]

                p_alpha = (
                    Ia * (1 - wx) * (1 - wy)
                    + Ib * (1 - wx) * wy
                    + Ic * wx * (1 - wy)
                    + Id * wx * wy
                )

                # Pure solid ink density boost: preserves silky-smooth anti-aliased edge gradient
                # while enriching ink saturation without any harsh clipping or stroke fattening.
                norm_a = np.clip(p_alpha / 255.0, 0.0, 1.0)
                boosted = norm_a ** 0.85
                final_alpha = np.clip(boosted * 255.0, 0, 255).astype(np.uint8)

                if (base_r, base_g, base_b) == (0, 0, 0):
                    cr, cg, cb = 0, 0, 0
                else:
                    cr = int(np.clip(base_r + random.randint(-2, 2), 0, 255))
                    cg = int(np.clip(base_g + random.randint(-2, 2), 0, 255))
                    cb = int(np.clip(base_b + random.randint(-2, 2), 0, 255))

                c_im = Image.new("RGBA", (W, H), (cr, cg, cb, 0))
                c_im.putalpha(Image.fromarray(final_alpha))
                tile = c_im

            c_rot = c_rot_base if 'c_rot_base' in locals() else random.uniform(-0.8, 0.8) * jitter_mult
            if abs(c_rot) > 0.05:
                orig_w, orig_h = tile.size
                tile = tile.rotate(c_rot, resample=Image.Resampling.BICUBIC, expand=True)
                patch_base_x += (tile.width - orig_w) / 2.0
                patch_base_y += (tile.height - orig_h) / 2.0

            c_drift = c_drift_base if 'c_drift_base' in locals() else random.uniform(-0.6, 0.6) * jitter_mult * scale_sub

            if c.islower() and i < len(char_list) - 1 and char_list[i + 1].islower():
                step = adv + overlap
            elif c in "(){}[];,.:=+-/*":
                step = adv + int(round(2 * scale_sub))
            else:
                step = adv
            step = max(int(round(4 * scale_sub)), step)

            char_data.append((tile, step, patch_base_x, patch_base_y, c_drift))

        total_w = pad * 2 + sum(item[1] for item in char_data) + int(round(24 * scale_sub))
        total_h = pad * 2 + ascent + descent
        word_strip = Image.new("RGBA", (max(1, total_w), max(1, total_h)), (0, 0, 0, 0))

        cur_x = pad
        for tile, step, pbx, pby, c_drift in char_data:
            if tile is not None:
                paste_x = int(round(cur_x - pbx))
                paste_y = int(round(base_y - pby + c_drift))
                word_strip.alpha_composite(tile, (paste_x, paste_y))
            cur_x += step

        real_w = max(1, cur_x + pad)
        word_strip = word_strip.crop((0, 0, real_w, word_strip.height))

        if is_strikethrough:
            mid_y = base_y - ascent * 0.35
            y_wobble = random.uniform(-2, 2) * scale_sub
            pdraw = ImageDraw.Draw(word_strip)
            pdraw.line(
                [(pad - int(round(6 * scale_sub)), mid_y + y_wobble),
                 (word_strip.width - pad + int(round(6 * scale_sub)), mid_y - y_wobble * 0.5)],
                fill=(base_r, base_g, base_b, 255),
                width=max(1, int(round(3 * max(1.0, self.jitter_level) * scale_sub))),
            )

        if (
            abs(scale_factor - 1.0) > 0.01
            or abs(word_shape_scale[0] - 1.0) > 0.001
            or abs(word_shape_scale[1] - 1.0) > 0.001
        ):
            new_w = max(1, int(word_strip.width * scale_factor * word_shape_scale[0]))
            new_h = max(1, int(word_strip.height * scale_factor * word_shape_scale[1]))
            word_strip = word_strip.resize((new_w, new_h), resample=Image.Resampling.BICUBIC)
            base_y = base_y * scale_factor * word_shape_scale[1]

        if abs(rotation) > 0.05:
            rot_patch = word_strip.rotate(rotation, resample=Image.Resampling.BICUBIC, expand=True)
            diff_y = base_y - word_strip.height / 2.0
            rot_base_y = rot_patch.height / 2.0 + diff_y
            word_strip = rot_patch
            base_y = rot_base_y

        # Supersampled Anti-Aliasing (SSAA): Downsample 2x strip to target 1x using high-fidelity Lanczos
        target_w = max(1, int(round(word_strip.width / float(scale_sub))))
        target_h = max(1, int(round(word_strip.height / float(scale_sub))))
        word_strip = word_strip.resize((target_w, target_h), resample=Image.Resampling.LANCZOS)
        base_y = base_y / float(scale_sub)

        word_strip.info["baseline_offset"] = base_y
        return word_strip

    def _synthesize_word_reenie(
        self,
        word: str,
        font: ImageFont.FreeTypeFont,
        ink_color: Tuple[int, int, int],
        is_strikethrough: bool = False,
        scale_factor: float = 1.0,
        slant: float = 0.0,
        word_shape_scale: Tuple[float, float] = (1.0, 1.0),
        rotation: float = 0.0,
    ) -> Image.Image:
        """
        Synthesize organic, living student handwriting character-by-character:
        - 2x Supersampled Anti-Aliasing (SSAA) downsampled via Lanczos for smooth curves
        - Per-character elastic contour tremor (neuromuscular hand dynamics)
        - Per-character micro-rotation and aspect ratio fluctuation
        - Per-character baseline drift (natural human baseline wobble)
        - Ballpoint pen pressure variations and ink depth
        - Seamless glyph fallback for math and syntax symbols
        """
        scale_sub = 2
        f2_size = int(round(font.size * scale_sub))
        f2_font = self._font_at(font.path, f2_size)

        pad = 24 * scale_sub
        jitter_mult = self.jitter_level / 2.2

        if ink_color in ((0, 0, 0), (10, 10, 10)):
            base_r, base_g, base_b = (0, 0, 0)
        else:
            base_r, base_g, base_b = ink_color

        char_list = list(word)
        ascent = 0
        descent = 0

        for c in char_list:
            f = self._font_for_char(c, f2_font)
            b = f.getbbox(c, anchor="ls")
            if b:
                ascent = max(ascent, -b[1])
                descent = max(descent, max(0, b[3]))

        if ascent <= 0:
            ascent = int(f2_size * 0.72)
        if descent <= 0:
            descent = int(f2_size * 0.28)

        base_y = pad + ascent

        char_data = []
        for c in char_list:
            f = self._font_for_char(c, f2_font)
            b = f.getbbox(c, anchor="ls")
            if not b:
                adv = int(f.getlength(c)) or (16 * scale_sub)
                char_data.append((None, adv, 0, 0))
                continue

            gw = max(1, b[2] - b[0] + pad * 2)
            gh = max(1, b[3] - b[1] + pad * 2)
            patch_base_x = pad - b[0]
            patch_base_y = pad - b[1]

            raw_im = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
            draw = ImageDraw.Draw(raw_im)
            draw.text((patch_base_x, patch_base_y), c, font=f, anchor="ls", fill=(0, 0, 0, 255))

            alpha = np.array(raw_im.split()[3], dtype=np.float32)
            if alpha.max() < 10:
                adv = int(f.getlength(c)) or (16 * scale_sub)
                char_data.append((None, adv, 0, 0))
                continue

            H, W = alpha.shape
            gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
            freq_x = random.uniform(0.04, 0.08) / scale_sub
            freq_y = random.uniform(0.04, 0.08) / scale_sub
            phase_x = random.uniform(0, math.pi * 2)
            phase_y = random.uniform(0, math.pi * 2)
            amp = random.uniform(0.25, 0.55) * jitter_mult * scale_sub

            dx = np.sin(gy * freq_y + phase_y) * amp
            dy = np.cos(gx * freq_x + phase_x) * (amp * 0.65)
            map_x = np.clip(gx - dx, 0, W - 1).astype(np.float32)
            map_y = np.clip(gy - dy, 0, H - 1).astype(np.float32)

            x0 = map_x.astype(np.int32)
            y0 = map_y.astype(np.int32)
            x1 = np.clip(x0 + 1, 0, W - 1)
            y1 = np.clip(y0 + 1, 0, H - 1)

            wx = map_x - x0
            wy = map_y - y0

            p_alpha = (
                alpha[y0, x0] * (1 - wx) * (1 - wy)
                + alpha[y1, x0] * (1 - wx) * wy
                + alpha[y0, x1] * wx * (1 - wy)
                + alpha[y1, x1] * wx * wy
            )

            norm_a = np.clip(p_alpha / 255.0, 0.0, 1.0)
            boosted = norm_a ** 0.85
            final_alpha = np.clip(boosted * 255.0, 0, 255).astype(np.uint8)

            if (base_r, base_g, base_b) == (0, 0, 0):
                cr, cg, cb = 0, 0, 0
            else:
                cr = int(np.clip(base_r + random.randint(-2, 2), 0, 255))
                cg = int(np.clip(base_g + random.randint(-2, 2), 0, 255))
                cb = int(np.clip(base_b + random.randint(-2, 2), 0, 255))

            c_im = Image.new("RGBA", (W, H), (cr, cg, cb, 0))
            c_im.putalpha(Image.fromarray(final_alpha))

            crot = random.uniform(-0.8, 0.8) * jitter_mult
            if abs(crot) > 0.05:
                c_im = c_im.rotate(crot, resample=Image.Resampling.BICUBIC, expand=True)

            tight_b = c_im.getbbox()
            if not tight_b:
                adv = int(f.getlength(c)) or (16 * scale_sub)
                char_data.append((None, adv, 0, 0))
                continue

            tight_patch = c_im.crop(tight_b)

            c_scale_w = random.uniform(0.97, 1.03)
            c_scale_h = random.uniform(0.97, 1.03)
            if c_scale_w != 1.0 or c_scale_h != 1.0:
                nw = max(1, round(tight_patch.width * c_scale_w))
                nh = max(1, round(tight_patch.height * c_scale_h))
                tight_patch = tight_patch.resize((nw, nh), resample=Image.Resampling.BICUBIC)

            advance = max(1, round(f.getlength(c) * c_scale_w))
            char_y_drift = random.uniform(-1.2, 1.2) * jitter_mult * scale_sub
            char_base_in_patch = (patch_base_y - tight_b[1]) * c_scale_h
            char_data.append((tight_patch, advance, char_base_in_patch, char_y_drift))

        tot_w = pad * 2 + sum(item[1] for item in char_data) + int(round(24 * scale_sub))
        tot_h = int(ascent + descent + pad * 2)

        word_patch = Image.new("RGBA", (max(1, tot_w), max(1, tot_h)), (0, 0, 0, 0))

        cur_x = pad
        for patch, advance, char_base_in_patch, char_y_drift in char_data:
            if patch is not None:
                paste_y = round(base_y + char_y_drift - char_base_in_patch)
                word_patch.alpha_composite(patch, (round(cur_x), paste_y))
            kerning = random.uniform(-1.0, 1.5) * jitter_mult * scale_sub
            cur_x += advance + kerning

        real_w = max(1, round(cur_x + pad))
        word_patch = word_patch.crop((0, 0, real_w, word_patch.height))

        if is_strikethrough:
            mid_y = base_y - ascent * 0.35
            y_wobble = random.uniform(-2, 2) * scale_sub
            pdraw = ImageDraw.Draw(word_patch)
            pdraw.line(
                [(pad - int(round(6 * scale_sub)), mid_y + y_wobble),
                 (word_patch.width - pad + int(round(6 * scale_sub)), mid_y - y_wobble * 0.5)],
                fill=(base_r, base_g, base_b, 255),
                width=max(1, int(round(3 * max(1.0, self.jitter_level) * scale_sub))),
            )

        if (
            abs(scale_factor - 1.0) > 0.01
            or abs(word_shape_scale[0] - 1.0) > 0.001
            or abs(word_shape_scale[1] - 1.0) > 0.001
        ):
            new_w = max(1, int(word_patch.width * scale_factor * word_shape_scale[0]))
            new_h = max(1, int(word_patch.height * scale_factor * word_shape_scale[1]))
            word_patch = word_patch.resize((new_w, new_h), resample=Image.Resampling.BICUBIC)
            base_y = base_y * scale_factor * word_shape_scale[1]

        if abs(rotation) > 0.05:
            rot_patch = word_patch.rotate(rotation, resample=Image.Resampling.BICUBIC, expand=True)
            diff_y = base_y - word_patch.height / 2.0
            rot_base_y = rot_patch.height / 2.0 + diff_y
            word_patch = rot_patch
            base_y = rot_base_y

        # Supersampled Anti-Aliasing (SSAA): Downsample 2x strip to target 1x using high-fidelity Lanczos
        target_w = max(1, int(round(word_patch.width / float(scale_sub))))
        target_h = max(1, int(round(word_patch.height / float(scale_sub))))
        word_patch = word_patch.resize((target_w, target_h), resample=Image.Resampling.LANCZOS)
        base_y = base_y / float(scale_sub)

        word_patch.info["baseline_offset"] = base_y
        return word_patch

    def _render_word(
        self,
        word: str,
        font: ImageFont.FreeTypeFont,
        ink_color: Tuple[int, int, int],
        is_strikethrough: bool = False,
        scale_factor: float = 1.0,
        slant: float = 0.0,
        word_shape_scale: Tuple[float, float] = (1.0, 1.0),
        rotation: float = 0.0,
        occurrence: int = 0,
    ) -> Image.Image:
        """Render a word with organic handwriting variation, hybrid lettering, and micro-rotation."""
        if self._is_student_cursive(font):
            return self._synthesize_word_connected(
                word, font, ink_color, is_strikethrough, scale_factor, slant, word_shape_scale, rotation, occurrence
            )

        if self._is_reenie(font):
            return self._synthesize_word_reenie(
                word, font, ink_color, is_strikethrough, scale_factor, slant, word_shape_scale, rotation
            )

        if self._is_dawning(font):
            scale_sub = 2
            f_bad = self._font_at(FONT_MAP["bad_script"], font.size * scale_sub)
            f_daw = self._font_at(font.path, font.size * scale_sub)
            pad = 24 * scale_sub
            if ink_color in ((0, 0, 0), (10, 10, 10)):
                fill_color = (0, 0, 0, 255)
            else:
                fill_color = ink_color + (255,)

            parts = self._segment_dawning_word(word)
            ascent = 0
            descent = 0
            pw = pad * 2
            for font_type, seg in parts:
                f = f_bad if font_type == "bad" else f_daw
                b = f.getbbox(seg, anchor="ls")
                ascent = max(ascent, -b[1])
                descent = max(descent, max(0, b[3]))
                pw += int(f.getlength(seg))

            ph = int(ascent + descent + pad * 2)
            patch = Image.new("RGBA", (max(1, pw), max(1, ph)), (0, 0, 0, 0))
            pdraw = ImageDraw.Draw(patch)
            base_y = pad + ascent

            cur_px = pad
            for font_type, seg in parts:
                f = f_bad if font_type == "bad" else f_daw
                pdraw.text((cur_px, base_y), seg, font=f, anchor="ls", fill=fill_color)
                cur_px += int(f.getlength(seg))

            if is_strikethrough:
                mid_y = base_y - ascent * 0.4
                y_wobble = random.uniform(-2, 2) * scale_sub
                pdraw = ImageDraw.Draw(patch)
                pdraw.line(
                    [(pad - 6 * scale_sub, mid_y + y_wobble), (patch.width - pad + 6 * scale_sub, mid_y - y_wobble * 0.5)],
                    fill=fill_color,
                    width=int(3 * max(1.0, self.jitter_level) * scale_sub),
                )

            if (
                abs(scale_factor - 1.0) > 0.01
                or abs(word_shape_scale[0] - 1.0) > 0.001
                or abs(word_shape_scale[1] - 1.0) > 0.001
            ):
                new_w = max(1, int(patch.width * scale_factor * word_shape_scale[0]))
                new_h = max(1, int(patch.height * scale_factor * word_shape_scale[1]))
                patch = patch.resize((new_w, new_h), resample=Image.Resampling.BICUBIC)
                base_y = base_y * scale_factor * word_shape_scale[1]

            if abs(rotation) > 0.05:
                rot_patch = patch.rotate(rotation, resample=Image.Resampling.BICUBIC, expand=True)
                diff_y = base_y - patch.height / 2.0
                rot_base_y = rot_patch.height / 2.0 + diff_y
                patch = rot_patch
                base_y = rot_base_y

            target_w = max(1, int(round(patch.width / float(scale_sub))))
            target_h = max(1, int(round(patch.height / float(scale_sub))))
            patch = patch.resize((target_w, target_h), resample=Image.Resampling.LANCZOS)
            base_y = base_y / float(scale_sub)

            patch.info["baseline_offset"] = base_y
            return patch

        scale_sub = 2
        f2 = self._font_for_text(word, self._font_at(font.path, font.size * scale_sub))
        bbox = self._text_bbox(word, f2)
        pad_x, pad_y = 16 * scale_sub, 16 * scale_sub
        w = max(1, bbox[2] - bbox[0] + pad_x * 2)
        h = max(1, bbox[3] - bbox[1] + pad_y * 2)

        patch = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        p_draw = ImageDraw.Draw(patch)
        draw_x = pad_x - bbox[0]
        draw_y = pad_y - bbox[1]
        raw_fill = (0, 0, 0, 255) if ink_color in ((0, 0, 0), (10, 10, 10)) else ink_color + (255,)
        self._draw_text_with_fallback(
            p_draw, word, f2, raw_fill, (draw_x, draw_y), bbox
        )

        if is_strikethrough:
            mid_y = pad_y + (bbox[3] - bbox[1]) * 0.55
            strike_color = raw_fill
            y_wobble = random.uniform(-2, 2) * scale_sub
            p_draw.line(
                [(pad_x - 6 * scale_sub, mid_y + y_wobble), (w - pad_x + 6 * scale_sub, mid_y - y_wobble * 0.5)],
                fill=strike_color,
                width=int(3 * max(1.0, self.jitter_level) * scale_sub),
            )

        base_y = (pad_y - bbox[1] + self._text_ascent(word, f2)) * scale_factor
        if (
            abs(scale_factor - 1.0) > 0.01
            or abs(word_shape_scale[0] - 1.0) > 0.001
            or abs(word_shape_scale[1] - 1.0) > 0.001
        ):
            new_w = max(1, int(w * scale_factor * word_shape_scale[0]))
            new_h = max(1, int(h * scale_factor * word_shape_scale[1]))
            patch = patch.resize((new_w, new_h), resample=Image.Resampling.BICUBIC)

        if slant > 0.001:
            shear_width = int(round(slant * patch.height))
            patch = patch.transform(
                (patch.width + shear_width, patch.height),
                Image.Transform.AFFINE,
                (1, slant, -slant * patch.height, 0, 1, 0),
                resample=Image.Resampling.BICUBIC,
            )

        if abs(rotation) > 0.05:
            rot_patch = patch.rotate(rotation, resample=Image.Resampling.BICUBIC, expand=True)
            diff_y = base_y - patch.height / 2.0
            rot_base_y = rot_patch.height / 2.0 + diff_y
            patch = rot_patch
            base_y = rot_base_y

        target_w = max(1, int(round(patch.width / float(scale_sub))))
        target_h = max(1, int(round(patch.height / float(scale_sub))))
        patch = patch.resize((target_w, target_h), resample=Image.Resampling.LANCZOS)
        base_y = base_y / float(scale_sub)

        patch.info["baseline_offset"] = base_y
        return patch

    def _measure_word_width(
        self,
        word: str,
        font: ImageFont.FreeTypeFont,
        slant: float = 0.0,
    ) -> int:
        if self._is_student_cursive(font):
            overlap = -int(round(font.size * 0.03))
            cur_x = 0
            for i, c in enumerate(word):
                f = self._font_for_char(c, font)
                adv = int(f.getlength(c))
                if c.islower() and i < len(word) - 1 and word[i + 1].islower():
                    cur_x += max(4, adv + overlap)
                elif c in "(){}[];,.:=+-/*":
                    cur_x += adv + 2
                else:
                    cur_x += adv
            return max(1, cur_x)

        if self._is_dawning(font):
            parts = self._segment_dawning_word(word)
            f_bad = self._font_at(FONT_MAP["bad_script"], font.size)
            total_w = 0.0
            for font_type, seg in parts:
                f = f_bad if font_type == "bad" else font
                total_w += f.getlength(seg)
            return int(round(total_w))
        if self._is_reenie(font):
            total_w = 0.0
            for char in word:
                f = self._font_for_char(char, font)
                total_w += f.getlength(char)
            return max(1, int(round(total_w)))
        font = self._font_for_text(word, font)
        bbox = self._text_bbox(word, font)
        return int(round((bbox[2] - bbox[0]) + max(0.0, slant) * (bbox[3] - bbox[1] + 32)))

    def _parse_text_into_tokens(self, raw_text: str) -> List[Dict]:
        """
        Parses assignment text into structured blocks:
        - Headings (# Title, ## Subheading)
        - Margin items (Q1., 1., Ans:, etc.)
        - Paragraphs and bullet points
        - Strikethroughs (~~word~~)
        """
        lines = raw_text.split("\n")
        blocks = []

        for line in lines:
            line = line.strip()
            if not line:
                blocks.append({"type": "empty_line"})
                continue

            # Heading 1: e.g. # Assignment 1: Electromagnetic Induction
            if line.startswith("# "):
                blocks.append({
                    "type": "heading1",
                    "text": line[2:].strip()
                })
                continue

            # Heading 2 / Subheading: e.g. ## Working Principle
            if line.startswith("## "):
                blocks.append({
                    "type": "heading2",
                    "text": line[3:].strip()
                })
                continue

            # Margin item detection: e.g. "Q1.", "Q.1)", "1.", "Ans:", "Solution:", "(a)"
            margin_tag = ""
            body_text = line

            # Check question markers
            markers = ["Q.", "Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8", "Q9", "Ans:", "Ans.", "Solution:"]
            matched_marker = False
            for m in markers:
                if line.startswith(m):
                    parts = line.split(" ", 1)
                    margin_tag = parts[0]
                    body_text = parts[1] if len(parts) > 1 else ""
                    matched_marker = True
                    break

            if not matched_marker:
                # Check numbered lists: "1. ", "2. ", "a) ", "i) "
                for prefix_len in [2, 3, 4]:
                    prefix = line[:prefix_len]
                    if (prefix.endswith(". ") or prefix.endswith(") ")) and prefix[:-2].isalnum():
                        margin_tag = prefix.strip()
                        body_text = line[prefix_len:].strip()
                        matched_marker = True
                        break

            # Bullet points: "* ", "- ", "• "
            if not matched_marker and (line.startswith("* ") or line.startswith("- ") or line.startswith("• ")):
                blocks.append({
                    "type": "bullet",
                    "text": line[2:].strip()
                })
                continue

            if matched_marker:
                blocks.append({
                    "type": "margin_item",
                    "margin_tag": margin_tag,
                    "text": body_text
                })
            else:
                blocks.append({
                    "type": "body",
                    "text": line
                })

        return blocks

    def render_document(self, blocks: List[Dict]) -> List[Image.Image]:
        """Preserve structured document blocks in a handwritten page layout."""
        from engine.page_layout import PageLayout
        self._line_styles = {}
        # Keep preview and export reproducible while retaining line variation.
        self._line_style_seed = 7419
        return PageLayout(self).render(blocks)

    def render_assignment(self, raw_text: str) -> List[Image.Image]:
        if self.has_top_left_guides or self.paper_style == "blank":
            return self.render_document(self._parse_text_into_tokens(raw_text))
        return self._render_legacy_assignment(raw_text)

    def _render_legacy_assignment(self, raw_text: str) -> List[Image.Image]:
        """
        Renders complete assignment into a list of PIL Images (one image per page).
        Supports automatic pagination, word wrapping, baseline matching, and human jitter.
        """
        self._line_styles = {}
        self._line_style_seed = random.randrange(1 << 30)
        blocks = self._parse_text_into_tokens(raw_text)
        pages: List[Image.Image] = []
        page_draws: List[ImageDraw.Draw] = []

        def add_new_page() -> int:
            p_idx = len(pages) + 1
            paper = self.create_paper_background(p_idx)
            # Convert to RGBA for blending handwritten patches
            paper_rgba = paper.convert("RGBA")
            pages.append(paper_rgba)
            return len(pages) - 1

        curr_page_idx = add_new_page()
        # Line index ranges from 1 to max_lines
        curr_line_idx = 1

        space_base_width = self._measure_word_width(" ", self.font_main)

        for block in blocks:
            b_type = block.get("type")

            # Page overflow check
            if curr_line_idx > self.max_lines:
                curr_page_idx = add_new_page()
                curr_line_idx = 1

            if b_type == "empty_line":
                curr_line_idx += 1
                continue

            elif b_type == "heading1":
                # Render centered headings across the top
                heading_text = block["text"]
                font = self.font_heading
                ink_color = self._get_ink_rgb("heading")
                line_style = self._get_line_style(curr_page_idx, curr_line_idx)
                scale_factor = line_style["scale"]
                space_width = self._measure_word_width(" ", font)
                y_baseline = self.top_margin_y + curr_line_idx * self.line_spacing - 6 + line_style["baseline"]

                # Measure full heading width
                words = heading_text.split()
                line_w = (
                    sum(self._measure_word_width(w, font, line_style["slant"]) * scale_factor for w in words)
                    + max(0, len(words) - 1) * space_width * line_style["spacing"]
                )
                if self.has_top_left_guides:
                    start_x = self.left_margin_x + 8 + line_style["indent"]
                else:
                    start_x = max(self.left_margin_x + 30, (self.width - line_w) // 2)

                cur_x = start_x
                for w in words:
                    patch = self._render_word(
                        w, font, ink_color, scale_factor=scale_factor, slant=line_style["slant"]
                    )
                    patch_y = int(y_baseline - self._word_baseline_offset(w, font, scale_factor))
                    pages[curr_page_idx].alpha_composite(patch, (int(cur_x), patch_y))
                    cur_x += self._measure_word_width(w, font, line_style["slant"]) * scale_factor + space_width * line_style["spacing"]

                # Keep the default guide page free of decorative or ruled lines.
                if not self.has_top_left_guides:
                    draw = ImageDraw.Draw(pages[curr_page_idx])
                    und_y = y_baseline + 8
                    draw.line(
                        [(start_x - 10, und_y), (cur_x + 10, und_y + random.uniform(-1, 1))],
                        fill=ink_color + (220,),
                        width=2
                    )

                curr_line_idx += 2  # Leave space after heading
                continue

            elif b_type == "heading2":
                heading_text = block["text"]
                font = self.font_heading
                ink_color = self._get_ink_rgb("heading")
                line_style = self._get_line_style(curr_page_idx, curr_line_idx)
                scale_factor = line_style["scale"]
                space_width = self._measure_word_width(" ", font)
                y_baseline = self.top_margin_y + curr_line_idx * self.line_spacing - 6 + line_style["baseline"]

                line_style = self._get_line_style(curr_page_idx, curr_line_idx)
                cur_x = self.left_margin_x + (8 if self.has_top_left_guides else 40) + line_style["indent"]
                words = heading_text.split()
                for w in words:
                    patch = self._render_word(
                        w, font, ink_color, scale_factor=scale_factor, slant=line_style["slant"]
                    )
                    patch_y = int(y_baseline - patch.info.get("baseline_offset", self._word_baseline_offset(w, font, scale_factor)))
                    pages[curr_page_idx].alpha_composite(patch, (int(cur_x), patch_y))
                    cur_x += self._measure_word_width(w, font, line_style["slant"]) * scale_factor + space_width * line_style["spacing"]

                curr_line_idx += 1
                continue

            elif b_type in ["body", "margin_item", "bullet"]:
                margin_tag = block.get("margin_tag", "")
                text = block.get("text", "")
                is_bullet = (b_type == "bullet")

                # If there is a margin tag (e.g. "Q.1)", "Ans:"), render it inside the left margin!
                if margin_tag and self.paper_style == "ruled_margin":
                    margin_font = self.font_margin
                    m_ink = self._get_ink_rgb("margin")
                    line_style = self._get_line_style(curr_page_idx, curr_line_idx)
                    y_baseline = self.top_margin_y + curr_line_idx * self.line_spacing - 4 + line_style["baseline"]
                    tag_w = self._measure_word_width(margin_tag, margin_font, line_style["slant"])
                    tag_x = max(80, self.left_margin_x - tag_w - 40)

                    patch = self._render_word(
                        margin_tag,
                        margin_font,
                        m_ink,
                        scale_factor=line_style["scale"],
                        slant=line_style["slant"],
                    )
                    patch_y = int(
                        y_baseline - self._word_baseline_offset(
                            margin_tag, margin_font, line_style["scale"]
                        )
                    )
                    pages[curr_page_idx].alpha_composite(patch, (int(tag_x), patch_y))

                # Now wrap and render body words across lines
                words = text.split()
                font = self.font_main
                ink_role = "heading" if (b_type == "margin_item" and margin_tag.startswith("Q")) else "body"

                start_x = self.left_margin_x + (8 if self.has_top_left_guides else 35)
                if is_bullet:
                    start_x += 18 if self.has_top_left_guides else 40

                line_style = self._get_line_style(curr_page_idx, curr_line_idx)
                cur_x = start_x + line_style["indent"]
                # Margin drift: hand naturally drifts slightly as it writes down the page
                drift_x = 0

                # If bullet point, draw the bullet dot on first line
                if is_bullet:
                    line_style = self._get_line_style(curr_page_idx, curr_line_idx)
                    b_dot_y = self.top_margin_y + curr_line_idx * self.line_spacing - 24 + line_style["baseline"]
                    b_dot_x = self.left_margin_x + (12 if self.has_top_left_guides else 45) + line_style["indent"]
                    draw = ImageDraw.Draw(pages[curr_page_idx])
                    b_ink = self._get_ink_rgb("body")
                    draw.ellipse([(b_dot_x, b_dot_y), (b_dot_x + 8, b_dot_y + 8)], fill=b_ink + (240,))

                for w in words:
                    # Check for markdown strikethrough (~~word~~)
                    is_strike = False
                    clean_w = w
                    if w.startswith("~~") and w.endswith("~~") and len(w) > 4:
                        is_strike = True
                        clean_w = w[2:-2]

                    line_style = self._get_line_style(curr_page_idx, curr_line_idx)
                    scale_factor = line_style["scale"]

                    w_width = int(self._measure_word_width(clean_w, font, line_style["slant"]) * scale_factor)

                    # Check word wrap
                    if cur_x + w_width > self.right_margin_x:
                        # Advance to next ruled line
                        curr_line_idx += 1
                        if curr_line_idx > self.max_lines:
                            curr_page_idx = add_new_page()
                            curr_line_idx = 1
                            drift_x = 0

                        if self.jitter_level > 0:
                            drift_x += random.uniform(-1.8, 1.8) * self.jitter_level
                            drift_x = max(-25, min(35, drift_x))

                        line_style = self._get_line_style(curr_page_idx, curr_line_idx)
                        cur_x = start_x + line_style["indent"] + drift_x
                        scale_factor = line_style["scale"]
                        w_width = int(self._measure_word_width(clean_w, font, line_style["slant"]) * scale_factor)

                    y_baseline = self.top_margin_y + curr_line_idx * self.line_spacing - 4
                    ink_color = self._get_ink_rgb(ink_role)

                    jitter_y = line_style["baseline"]
                    patch = self._render_word(
                        clean_w,
                        font,
                        ink_color,
                        is_strikethrough=is_strike,
                        scale_factor=scale_factor,
                        slant=line_style["slant"],
                    )

                    patch_y = int(y_baseline + jitter_y - patch.info.get("baseline_offset", self._word_baseline_offset(clean_w, font, scale_factor)))
                    pages[curr_page_idx].alpha_composite(patch, (int(cur_x), patch_y))

                    # Keep word spacing steady inside a line; vary it between lines.
                    sp_jitter = line_style["spacing"]
                    cur_x += w_width + max(8, int(space_base_width * sp_jitter))

                curr_line_idx += 1

        # Convert all pages back to RGB for crisp saving and printing
        final_pages = [p.convert("RGB") for p in pages]
        return final_pages

    def export_pdf(self, pages: List[Image.Image], output_path: str):
        """Saves pages as a high-resolution, print-ready multi-page PDF."""
        if not pages:
            raise ValueError("No pages to export.")
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        # Pillow multi-page PDF save at 300 DPI
        first_page = pages[0]
        other_pages = pages[1:] if len(pages) > 1 else []
        first_page.save(
            output_path,
            "PDF",
            resolution=float(self.dpi),
            save_all=True,
            append_images=other_pages,
            quality=100,
            subsampling=0,
        )
        return output_path
