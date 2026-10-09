"""
Handwritten Assignment Rendering Engine
Generates realistic handwritten notebook pages and printable multi-page PDFs.
"""

import os
import random
import math
from typing import List, Dict, Tuple, Optional
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# Base font lookup mapping
FONTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")

FONT_MAP = {
    "ink_free": os.path.join(FONTS_DIR, "Inkfree.ttf"),
    "kalam": os.path.join(FONTS_DIR, "Kalam-Regular.ttf"),
    "caveat": os.path.join(FONTS_DIR, "Caveat-Regular.ttf"),
    "patrick_hand": os.path.join(FONTS_DIR, "PatrickHand-Regular.ttf"),
    "segoe_print": os.path.join(FONTS_DIR, "segoepr.ttf"),
    "segoe_script": os.path.join(FONTS_DIR, "segoesc.ttf"),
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
        font_key: str = "kalam",
        paper_style: str = "blank",
        ink_style: str = "classic_black",
        heading_ink: str = "same",
        font_size: int = 50,
        jitter_level: float = 1.0,
        dpi: int = 300,
        date_text: str = "",
        subject_text: str = "",
    ):
        self.font_key = font_key if font_key in FONT_MAP else "kalam"
        self.font_path = FONT_MAP.get(self.font_key, FONT_MAP["kalam"])
        self.paper_style = paper_style
        self.ink_style = ink_style
        self.heading_ink = heading_ink
        self.font_size = font_size
        self.jitter_level = max(0.0, float(jitter_level))
        self.dpi = dpi
        self.date_text = date_text
        self.subject_text = subject_text

        # Base A4 dimensions at 300 DPI: 2480 x 3508
        self.width = 2480
        self.height = 3508
        
        # Notebook layout metrics (at 300 DPI)
        self.top_margin_y = 430
        self.line_spacing = 96
        self.left_margin_x = 380
        self.right_margin_x = self.width - 200
        self.bottom_margin_y = self.height - 180

        # Max lines per page
        self.max_lines = int((self.bottom_margin_y - self.top_margin_y) // self.line_spacing)

        # Preload font instances
        self.font_main = ImageFont.truetype(self.font_path, self.font_size)
        self.font_heading = ImageFont.truetype(self.font_path, int(self.font_size * 1.15))
        self.font_margin = ImageFont.truetype(self.font_path, int(self.font_size * 0.95))
        self.font_small = ImageFont.truetype(self.font_path, int(self.font_size * 0.72))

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

    def create_paper_background(self, page_num: int, total_pages: int = 1) -> Image.Image:
        """Draws realistic notebook paper with ruled lines, margin, and top header box."""
        if self.paper_style == "transparent_notebook":
            # Pure white/transparent for printing directly on physical ruled paper sheets
            return Image.new("RGBA", (self.width, self.height), (255, 255, 255, 0))

        # Paper base color: warm soft ivory / cream
        bg_color = (252, 251, 248) if self.paper_style != "blank" else (255, 255, 255)
        paper = Image.new("RGB", (self.width, self.height), bg_color)
        draw = ImageDraw.Draw(paper)

        if self.paper_style == "blank":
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
            draw.text((box_x + 230, box_y + box_h // 2 + 16), page_str, fill=ink_hdr, font=self.font_margin)

            if self.date_text:
                draw.text((box_x + 190, box_y + 16), self.date_text, fill=ink_hdr, font=self.font_margin)

            if self.subject_text and self.paper_style == "ruled_margin":
                subj_ink = self._get_ink_rgb("heading")
                draw.text((self.left_margin_x + 40, 240), f"Subject: {self.subject_text}", fill=subj_ink, font=self.font_heading)

        return paper

    def _render_word(
        self,
        word: str,
        font: ImageFont.FreeTypeFont,
        ink_color: Tuple[int, int, int],
        is_strikethrough: bool = False,
        scale_factor: float = 1.0,
        extra_rot: float = 0.0
    ) -> Image.Image:
        """Renders an individual word with organic scale, rotation, and ink pressure variation."""
        bbox = font.getbbox(word)
        pad_x, pad_y = 16, 16
        w = max(1, bbox[2] - bbox[0] + pad_x * 2)
        h = max(1, bbox[3] - bbox[1] + pad_y * 2)

        patch = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        p_draw = ImageDraw.Draw(patch)

        # Baseline alignment
        draw_x = pad_x - bbox[0]
        draw_y = pad_y - bbox[1]
        
        # Subtle alpha variation simulating pen pressure / dry spots
        alpha = random.randint(235, 255) if self.jitter_level > 0.5 else 255
        p_draw.text((draw_x, draw_y), word, font=font, fill=ink_color + (alpha,))

        if is_strikethrough:
            # Draw realistic single line strike-through (simulating student crossing out a mistake)
            mid_y = pad_y + (bbox[3] - bbox[1]) * 0.55
            strike_color = ink_color + (random.randint(220, 250),)
            y_wobble = random.uniform(-3, 3)
            p_draw.line(
                [(pad_x - 6, mid_y + y_wobble), (w - pad_x + 6, mid_y - y_wobble * 0.5)],
                fill=strike_color,
                width=int(3 * max(1.0, self.jitter_level))
            )

        # Apply scale variation if requested (some words written slightly smaller or larger)
        if abs(scale_factor - 1.0) > 0.01:
            new_w = max(1, int(w * scale_factor))
            new_h = max(1, int(h * scale_factor))
            patch = patch.resize((new_w, new_h), resample=Image.Resampling.BILINEAR)

        # Organic rotation (random word tilt)
        total_angle = (random.uniform(-1.8, 1.8) * self.jitter_level) + extra_rot
        if abs(total_angle) > 0.1:
            patch = patch.rotate(total_angle, resample=Image.Resampling.BICUBIC, expand=True)

        return patch

    def _measure_word_width(self, word: str, font: ImageFont.FreeTypeFont) -> int:
        bbox = font.getbbox(word)
        return bbox[2] - bbox[0]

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

    def render_assignment(self, raw_text: str) -> List[Image.Image]:
        """
        Renders complete assignment into a list of PIL Images (one image per page).
        Supports automatic pagination, word wrapping, baseline matching, and human jitter.
        """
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
                # Render centered or bold heading across the top
                heading_text = block["text"]
                font = self.font_heading
                ink_color = self._get_ink_rgb("heading")
                y_baseline = self.top_margin_y + curr_line_idx * self.line_spacing - 6

                # Measure full heading width
                words = heading_text.split()
                line_w = sum(self._measure_word_width(w, font) for w in words) + (len(words) - 1) * space_base_width
                start_x = max(self.left_margin_x + 30, (self.width - line_w) // 2)

                cur_x = start_x
                for w in words:
                    patch = self._render_word(w, font, ink_color)
                    patch_y = int(y_baseline - (patch.height * 0.72) + random.uniform(-1.5, 1.5) * self.jitter_level)
                    pages[curr_page_idx].alpha_composite(patch, (int(cur_x), patch_y))
                    cur_x += self._measure_word_width(w, font) + space_base_width

                # Draw subtle hand-drawn underline for title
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
                y_baseline = self.top_margin_y + curr_line_idx * self.line_spacing - 6

                cur_x = self.left_margin_x + 40
                words = heading_text.split()
                for w in words:
                    patch = self._render_word(w, font, ink_color)
                    patch_y = int(y_baseline - (patch.height * 0.72) + random.uniform(-1.2, 1.2) * self.jitter_level)
                    pages[curr_page_idx].alpha_composite(patch, (int(cur_x), patch_y))
                    cur_x += self._measure_word_width(w, font) + space_base_width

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
                    y_baseline = self.top_margin_y + curr_line_idx * self.line_spacing - 4
                    tag_w = self._measure_word_width(margin_tag, margin_font)
                    tag_x = max(80, self.left_margin_x - tag_w - 40)

                    patch = self._render_word(margin_tag, margin_font, m_ink)
                    patch_y = int(y_baseline - (patch.height * 0.7) + random.uniform(-1.0, 1.0) * self.jitter_level)
                    pages[curr_page_idx].alpha_composite(patch, (int(tag_x), patch_y))

                # Now wrap and render body words across lines
                words = text.split()
                font = self.font_main
                ink_role = "heading" if (b_type == "margin_item" and margin_tag.startswith("Q")) else "body"

                start_x = self.left_margin_x + 35
                if is_bullet:
                    start_x += 40

                cur_x = start_x
                # Margin drift: hand naturally drifts slightly as it writes down the page
                drift_x = 0

                # If bullet point, draw the bullet dot on first line
                if is_bullet:
                    b_dot_y = self.top_margin_y + curr_line_idx * self.line_spacing - 24
                    b_dot_x = self.left_margin_x + 45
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

                    # Calculate word scale variation (some words slightly bigger/smaller)
                    scale_factor = 1.0
                    if self.jitter_level > 0.3:
                        scale_factor = 1.0 + random.uniform(-0.06, 0.06) * min(2.0, self.jitter_level)

                    w_width = int(self._measure_word_width(clean_w, font) * scale_factor)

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

                        cur_x = start_x + drift_x

                    y_baseline = self.top_margin_y + curr_line_idx * self.line_spacing - 4
                    ink_color = self._get_ink_rgb(ink_role)

                    # Natural wavy baseline (hand swoops slightly up/down across line)
                    wave_y = math.sin((cur_x - start_x) / 320.0) * (2.4 * self.jitter_level)
                    jitter_y = (random.uniform(-2.2, 2.2) * self.jitter_level) + wave_y

                    patch = self._render_word(
                        clean_w,
                        font,
                        ink_color,
                        is_strikethrough=is_strike,
                        scale_factor=scale_factor
                    )

                    patch_y = int(y_baseline - (patch.height * 0.72) + jitter_y)
                    pages[curr_page_idx].alpha_composite(patch, (int(cur_x), patch_y))

                    # High spacing variance between words
                    sp_jitter = 1.0 + (random.uniform(-0.25, 0.28) * min(1.8, self.jitter_level)) if self.jitter_level > 0 else 1.0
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
            append_images=other_pages
        )
        return output_path
