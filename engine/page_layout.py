"""Lay out handwritten paragraphs, real table cells, and hand-sketched diagrams."""

import io
import math
import random
import re
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


def structure_blocks(blocks):
    """Recognize pipe tables, arrow flows, and diagram blocks without changing prose."""
    result = []
    index = 0
    while index < len(blocks):
        block = blocks[index]
        text = block.get('text', '').strip()

        # Diagram code block: ```diagram ... ```
        if block['type'] == 'body' and text.startswith('```diagram'):
            lines = []
            index += 1
            while index < len(blocks) and not blocks[index].get('text', '').strip().startswith('```'):
                lines.append(blocks[index].get('text', '').strip())
                index += 1
            if index < len(blocks):
                index += 1  # Skip closing ```
            diag_dict = {'type': 'venn'}
            for line in lines:
                if ':' in line:
                    k, v = line.split(':', 1)
                    k_clean = k.strip()
                    v_clean = v.strip()
                    if k_clean == 'type':
                        diag_dict['diag_type'] = v_clean
                    else:
                        diag_dict[k_clean] = v_clean
                elif '->' in line or '<-' in line or '→' in line or '←' in line:
                    diag_dict['flow_str'] = line.strip()
            result.append(diag_dict)
            continue

        # Markdown pipe table
        if block['type'] == 'body' and text.startswith('|') and text.endswith('|'):
            rows = []
            while index < len(blocks) and blocks[index].get('text', '').strip().startswith('|'):
                cells = [cell.strip() for cell in blocks[index]['text'].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-{2,}:?', cell) for cell in cells):
                    rows.append(cells)
                index += 1
            result.append({'type': 'table', 'rows': rows})
            continue

        # Directional flow chains: [A] -> [B] <- [C] or [A] -> [B] -> [C]
        flow_match = re.search(r'\[.+?\]\s*(?:->|<-|<->|→|←|↔)\s*\[.+?\]', text)
        if block['type'] == 'body' and flow_match and ('->' in text or '<-' in text or '<->' in text or '→' in text or '←' in text or '↔' in text):
            tokens = re.findall(r'(\[.+?\]|->|<-|<->|→|←|↔)', text)
            nodes = []
            arrows = []
            for token in tokens:
                token = token.strip()
                if token.startswith('[') and token.endswith(']'):
                    nodes.append(token[1:-1].strip())
                else:
                    norm_arrow = 'forward' if token in ('->', '→') else 'backward' if token in ('<-', '←') else 'both'
                    arrows.append(norm_arrow)
            if len(nodes) >= 2:
                result.append({'type': 'flow', 'nodes': nodes, 'arrows': arrows, 'raw_text': text})
                index += 1
                continue

        # Vertical ASCII arrow flow
        if block['type'] == 'body' and index + 2 < len(blocks) and blocks[index + 1].get('text', '').strip() == '|':
            nodes = [text.strip('[]')]
            end = index + 1
            while end + 2 < len(blocks) and blocks[end].get('text', '').strip() == '|' and blocks[end + 1].get('text', '').strip() in {'v', 'V', '↓'}:
                node = blocks[end + 2]
                if node['type'] != 'body':
                    break
                nodes.append(node.get('text', '').strip().strip('[]'))
                end += 3
            if len(nodes) > 1:
                result.append({'type': 'flow', 'nodes': nodes, 'arrows': ['forward'] * (len(nodes) - 1)})
                index = end
                continue

        result.append(block)
        index += 1
    return result


class PageLayout:
    def __init__(self, renderer):
        self.r = renderer
        self.pages = []
        self.y = renderer.top_margin_y
        self.line = 0
        self.rng = random.Random(927)
        self.geometry_rng = random.Random(1229)
        self.repeated_words = set()
        self.word_occurrences = {}
        self.new_page()

    @property
    def page(self):
        return self.pages[-1]

    @property
    def available_width(self):
        return self.r.right_margin_x - self.r.left_margin_x

    def new_page(self):
        self.pages.append(self.r.create_paper_background(len(self.pages) + 1).convert('RGBA'))
        self.y = self.r.top_margin_y
        self.line = 0

    def reserve(self, height):
        if self.y + height > self.r.bottom_margin_y and self.y > self.r.top_margin_y:
            self.new_page()

    def width(self, text, font, scale=1):
        return self.r._measure_word_width(text, font) * scale

    def ink_metrics(self, font):
        bounds = font.getbbox('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789', anchor='ls')
        return max(1, -bounds[1]), max(0, bounds[3])

    def wrap(self, text, font, width, scale=1):
        """Wrap words by accumulating actual rendered word widths and spaces accurately."""
        lines = []
        current = []
        current_w = 0.0
        space_w = max(18.0, self.width(' ', font, scale)) * 1.05

        for word in text.split():
            w_len = self.width(word, font, scale)
            needed = w_len if not current else (current_w + space_w + w_len)
            if needed > width:
                if current:
                    lines.append(' '.join(current))
                    current = [word]
                    current_w = w_len
                else:
                    lines.append(word)
                    current = []
                    current_w = 0.0
            else:
                current.append(word)
                current_w = needed

        if current:
            # Prevent orphan closing brackets/punctuation from sitting alone on a final line
            if lines and len(current) == 1 and current[0] in {'}', ')', ']', '>', '.', ',', ';', ':'}:
                lines[-1] = lines[-1] + ' ' + current[0]
            else:
                lines.append(' '.join(current))
        return lines or ['']

    # Hand-drawn geometry primitives for authentic student diagrams
    def draw_aa_polyline(self, points, width=1.5, color=(0, 0, 0, 255)):
        """Rasterize a smooth, anti-aliased polyline onto the current page to eliminate pixelation."""
        if len(points) < 2:
            return

        scale = 4
        pad = max(12, int(width * 2) + 6)
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        min_x = max(0, int(min(xs)) - pad)
        min_y = max(0, int(min(ys)) - pad)
        max_x = min(self.page.width, int(max(xs)) + pad + 1)
        max_y = min(self.page.height, int(max(ys)) + pad + 1)

        w = max_x - min_x
        h = max_y - min_y
        if w <= 0 or h <= 0:
            return

        mask = Image.new('L', (w * scale, h * scale), 0)
        mdraw = ImageDraw.Draw(mask)
        scaled_pts = [((px - min_x) * scale, (py - min_y) * scale) for px, py in points]
        swidth = max(1, int(round(width * scale)))
        mdraw.line(scaled_pts, fill=255, width=swidth)

        # Smooth round caps at the endpoints
        cap_r = swidth / 2.0
        mdraw.ellipse((scaled_pts[0][0] - cap_r, scaled_pts[0][1] - cap_r,
                       scaled_pts[0][0] + cap_r, scaled_pts[0][1] + cap_r), fill=255)
        mdraw.ellipse((scaled_pts[-1][0] - cap_r, scaled_pts[-1][1] - cap_r,
                       scaled_pts[-1][0] + cap_r, scaled_pts[-1][1] + cap_r), fill=255)

        smooth_mask = mask.resize((w, h), Image.Resampling.LANCZOS)

        r_col, g_col, b_col = color[:3]
        alpha = color[3] if len(color) > 3 else 255
        if alpha < 255:
            m_arr = np.array(smooth_mask, dtype=np.float32) * (alpha / 255.0)
            smooth_mask = Image.fromarray(m_arr.astype(np.uint8))

        stroke_layer = Image.new('RGBA', (w, h), (r_col, g_col, b_col, 0))
        stroke_layer.putalpha(smooth_mask)
        self.page.alpha_composite(stroke_layer, (min_x, min_y))

    def draw_aa_circle(self, cx, cy, radius, color=(0, 0, 0, 255)):
        """Rasterize a smooth, anti-aliased solid circle onto the current page."""
        r_int = int(math.ceil(radius))
        pad = 6
        box_w = (r_int + pad) * 2
        scale = 4
        big_size = box_w * scale
        mask = Image.new('L', (big_size, big_size), 0)
        mdraw = ImageDraw.Draw(mask)
        big_c = big_size / 2.0
        big_r = radius * scale
        mdraw.ellipse((big_c - big_r, big_c - big_r, big_c + big_r, big_c + big_r), fill=255)
        smooth_mask = mask.resize((box_w, box_w), Image.Resampling.LANCZOS)

        r_col, g_col, b_col = color[:3]
        alpha = color[3] if len(color) > 3 else 255
        if alpha < 255:
            m_arr = np.array(smooth_mask, dtype=np.float32) * (alpha / 255.0)
            smooth_mask = Image.fromarray(m_arr.astype(np.uint8))

        circle_layer = Image.new('RGBA', (box_w, box_w), (r_col, g_col, b_col, 0))
        circle_layer.putalpha(smooth_mask)
        dest_x = int(round(cx - box_w / 2.0))
        dest_y = int(round(cy - box_w / 2.0))
        self.page.alpha_composite(circle_layer, (dest_x, dest_y))

    def draw_hand_line(self, start, end, width=3.2, color=(0, 0, 0, 255), overshoot=True, temperature=0.45):
        """Draw an anti-aliased realistic hand stroke with subtle organic bow, micro-tremor, and gentle corner overshoots."""
        x1, y1 = start
        x2, y2 = end
        dx = x2 - x1
        dy = y2 - y1
        dist = math.hypot(dx, dy)
        if dist < 1:
            return

        ux = dx / dist
        uy = dy / dist
        nx = -uy
        ny = ux

        start_overshoot = (self.geometry_rng.uniform(1.2, 2.8) * temperature) if overshoot else 0.0
        end_overshoot = (self.geometry_rng.uniform(1.2, 2.8) * temperature) if overshoot else 0.0

        p_start_x = x1 - ux * start_overshoot
        p_start_y = y1 - uy * start_overshoot
        p_end_x = x2 + ux * end_overshoot
        p_end_y = y2 + uy * end_overshoot

        full_dist = dist + start_overshoot + end_overshoot
        steps = max(10, int(full_dist / 14))

        bow_height = self.geometry_rng.uniform(-0.8, 0.8) * (temperature * 0.7)
        freq1 = self.geometry_rng.uniform(1.2, 2.2)
        freq2 = self.geometry_rng.uniform(3.0, 5.0)
        phase1 = self.geometry_rng.uniform(0, math.tau)
        phase2 = self.geometry_rng.uniform(0, math.tau)

        points = []
        for i in range(steps + 1):
            t = i / float(steps)
            bow = 4.0 * t * (1.0 - t) * bow_height
            tremor = (math.sin(t * freq1 * math.pi + phase1) * 0.5 +
                      math.sin(t * freq2 * math.pi + phase2) * 0.25) * temperature
            damping = math.sin(t * math.pi) ** 0.5
            total_offset = bow + tremor * damping

            curr_x = p_start_x + t * (p_end_x - p_start_x) + nx * total_offset
            curr_y = p_start_y + t * (p_end_y - p_start_y) + ny * total_offset
            points.append((curr_x, curr_y))

        self.draw_aa_polyline(points, width=width, color=color)

    def draw_hand_box(self, x, y, w, h, width=3.2, color=(0, 0, 0, 255), temperature=0.45):
        """Draw a hand-drawn box with 4 independent strokes, slight micro-tilt, and subtle corner touches."""
        tilt = self.geometry_rng.uniform(-0.002, 0.003) * temperature
        p1 = (x, y)
        p2 = (x + w, y + w * tilt)
        p3 = (x + w, y + h + w * tilt)
        p4 = (x, y + h)
        self.draw_hand_line(p1, p2, width=width, color=color, overshoot=True, temperature=temperature)
        self.draw_hand_line(p2, p3, width=width, color=color, overshoot=True, temperature=temperature)
        self.draw_hand_line(p3, p4, width=width, color=color, overshoot=True, temperature=temperature)
        self.draw_hand_line(p4, p1, width=width, color=color, overshoot=True, temperature=temperature)

    def draw_hand_arrow(self, start, end, width=3.2, barb_len=30, color=(0, 0, 0, 255), direction='forward', temperature=0.45):
        """Draw an authentic handwritten arrow with organic curved shaft and hand-sketched arrowheads."""
        x1, y1 = start
        x2, y2 = end
        self.draw_hand_line((x1, y1), (x2, y2), width=width, color=color, overshoot=False, temperature=temperature)

        dx = x2 - x1
        dy = y2 - y1
        angle = math.atan2(dy, dx)

        if direction in ('forward', 'both'):
            tip_x, tip_y = x2, y2
            angle1 = angle + math.pi - math.radians(self.geometry_rng.uniform(22, 30))
            angle2 = angle + math.pi + math.radians(self.geometry_rng.uniform(22, 30))
            len1 = barb_len * self.geometry_rng.uniform(0.90, 1.10)
            len2 = barb_len * self.geometry_rng.uniform(0.90, 1.10)
            b1 = (tip_x + math.cos(angle1) * len1, tip_y + math.sin(angle1) * len1)
            b2 = (tip_x + math.cos(angle2) * len2, tip_y + math.sin(angle2) * len2)
            self.draw_hand_line((tip_x, tip_y), b1, width=width, color=color, overshoot=False, temperature=temperature)
            self.draw_hand_line((tip_x, tip_y), b2, width=width, color=color, overshoot=False, temperature=temperature)

        if direction in ('backward', 'both'):
            tip_x, tip_y = x1, y1
            angle1 = angle - math.radians(self.geometry_rng.uniform(22, 30))
            angle2 = angle + math.radians(self.geometry_rng.uniform(22, 30))
            len1 = barb_len * self.geometry_rng.uniform(0.90, 1.10)
            len2 = barb_len * self.geometry_rng.uniform(0.90, 1.10)
            b1 = (tip_x + math.cos(angle1) * len1, tip_y + math.sin(angle1) * len1)
            b2 = (tip_x + math.cos(angle2) * len2, tip_y + math.sin(angle2) * len2)
            self.draw_hand_line((tip_x, tip_y), b1, width=width, color=color, overshoot=False, temperature=temperature)
            self.draw_hand_line((tip_x, tip_y), b2, width=width, color=color, overshoot=False, temperature=temperature)

    def draw_hand_ellipse(self, cx, cy, rx, ry, width=3.2, color=(0, 0, 0, 255), temperature=0.50):
        """Draw a freehand circle/ellipse with subtle tilt, radial tremor, and smooth anti-aliased contour."""
        steps = 72
        closure = math.radians(self.geometry_rng.uniform(16, 28))
        total_angle = math.tau + closure
        start_angle = self.geometry_rng.uniform(0, math.tau)
        ellipse_tilt = self.geometry_rng.uniform(-0.04, 0.05)

        freq1 = self.geometry_rng.uniform(2.0, 3.5)
        phase1 = self.geometry_rng.uniform(0, math.tau)
        radial_wobble = self.geometry_rng.uniform(1.8, 3.2) * temperature

        points = []
        cos_tilt = math.cos(ellipse_tilt)
        sin_tilt = math.sin(ellipse_tilt)
        for i in range(steps + 1):
            a = start_angle + (i / float(steps)) * total_angle
            t = i / float(steps)
            r_wobble = math.sin(t * freq1 * math.pi + phase1) * radial_wobble
            curr_rx = rx + r_wobble
            curr_ry = ry + r_wobble * 0.8
            if t > 0.85:
                curr_rx *= (1.0 - (t - 0.85) * 0.08)
                curr_ry *= (1.0 - (t - 0.85) * 0.08)
            ex = curr_rx * math.cos(a)
            ey = curr_ry * math.sin(a)
            tx = ex * cos_tilt - ey * sin_tilt
            ty = ex * sin_tilt + ey * cos_tilt
            points.append((cx + tx, cy + ty))

        self.draw_aa_polyline(points, width=width, color=color)

    def draw_hand_hatch(self, points_inside_fn, bounds, step=24, width=2.2, color=(0, 0, 0, 255), temperature=1.5):
        """Draw realistic hand cross-hatching inside an arbitrary region with angle and rhythm jitter."""
        min_x, min_y, max_x, max_y = bounds
        total_w = max_x - min_x
        total_h = max_y - min_y

        d = -int(total_h * 1.2)
        max_d = int(total_w * 1.2)
        while d < max_d:
            step_var = self.geometry_rng.randint(18, 26)
            slope_tilt = self.geometry_rng.uniform(-0.10, 0.10)
            line_pts = []
            for y in range(min_y, max_y, 4):
                x = min_x + d + int((y - min_y) * (1.0 + slope_tilt))
                if min_x <= x <= max_x and points_inside_fn(x, y):
                    line_pts.append((x, y))
                elif line_pts:
                    if len(line_pts) > 3:
                        p_start = (line_pts[0][0] - self.geometry_rng.randint(0, 4), line_pts[0][1] - self.geometry_rng.randint(0, 4))
                        p_end = (line_pts[-1][0] + self.geometry_rng.randint(0, 4), line_pts[-1][1] + self.geometry_rng.randint(0, 4))
                        self.draw_hand_line(p_start, p_end, width=width, color=color, overshoot=False, temperature=temperature * 0.7)
                    line_pts = []
            if line_pts and len(line_pts) > 3:
                p_start = (line_pts[0][0] - self.geometry_rng.randint(0, 4), line_pts[0][1] - self.geometry_rng.randint(0, 4))
                p_end = (line_pts[-1][0] + self.geometry_rng.randint(0, 4), line_pts[-1][1] + self.geometry_rng.randint(0, 4))
                self.draw_hand_line(p_start, p_end, width=width, color=color, overshoot=False, temperature=temperature * 0.7)
            d += step_var

    def write_line(self, text, font, x, baseline, scale=1, spacing=1, role='body', line_angle=0.0):
        words = text.split()
        space = max(14, self.width(' ', font, scale)) * spacing
        start_x = x
        rad = math.radians(line_angle)
        tan_angle = math.tan(rad)

        for word in words:
            strike = word.startswith('~~') and word.endswith('~~') and len(word) > 4
            clean = word[2:-2] if strike else word
            shape_scale = self.word_shape_scale(clean)

            line_drift_y = (x - start_x) * tan_angle
            rot = line_angle + self.rng.uniform(-1.0, 1.0) * (self.r.jitter_level / 2.0)

            key = re.sub(r'^\W+|\W+$', '', clean, flags=re.UNICODE).casefold()
            occ = self.word_occurrences.get(key, 0)
            self.word_occurrences[key] = occ + 1

            patch = self.r._render_word(
                clean, font, self.r._get_ink_rgb(role),
                is_strikethrough=strike, scale_factor=scale,
                word_shape_scale=shape_scale, rotation=rot,
                occurrence=occ,
            )
            offset = patch.info.get('baseline_offset', self.r._word_baseline_offset(clean, font, scale * shape_scale[1]))

            # Subtle baseline drift per word
            y_jitter = self.rng.uniform(-2.8, 2.8) * (self.r.jitter_level / 2.0)
            top = baseline + line_drift_y + y_jitter - offset
            self.page.alpha_composite(patch, (int(x), int(top)))

            # Irregular word spacing
            cur_space = space * self.rng.uniform(0.88, 1.15)
            x += self.width(clean, font, scale) * shape_scale[0] + cur_space
        self.line += 1
        return x

    def word_shape_scale(self, word):
        return (1.0, 1.0)

    def paragraph(self, block):
        kind = block['type']
        heading = kind in {'heading1', 'heading2'}
        font = self.r.font_heading if heading else self.r.font_main
        text = block.get('text', '').replace(' -> ', ' → ').replace(' <- ', ' ← ')
        margin_tag = block.get('margin_tag', '')
        if margin_tag and not self.r.has_top_left_guides:
            text = margin_tag + ' ' + text
        ascent, descent = self.ink_metrics(font)
        height = max(self.r.line_spacing, (ascent + descent) * 1.06 + 22)
        lines = self.wrap(text, font, self.available_width - 48, 1.0)
        self.reserve(height * (min(2, len(lines))) + (30 if heading else 0))
        for i, line in enumerate(lines):
            self.reserve(height)
            style = self.r._get_line_style(len(self.pages) - 1, self.line)
            scale = style['scale']
            line_w = self.width(line, font, scale)
            line_angle = style.get('angle', 0.0)
            if kind == 'heading1':
                line_angle = line_angle * 0.2
                x = (self.r.left_margin_x + self.r.right_margin_x - line_w) / 2.0
            else:
                x = self.r.left_margin_x + style['indent']
            baseline = self.y + ascent * scale + style['baseline']
            if margin_tag and self.r.has_top_left_guides and i == 0:
                margin_font = self.r.font_margin
                tag_width = self.r._measure_word_width(margin_tag, margin_font, style['slant']) * scale
                tag_x = (self.r.left_guide_x - tag_width) / 2.0
                patch = self.r._render_word(
                    margin_tag, margin_font, self.r._get_ink_rgb('body'),
                    scale_factor=scale, slant=style['slant'],
                    rotation=line_angle + self.rng.uniform(-0.8, 0.8),
                )
                top = baseline - patch.info.get('baseline_offset', self.r._word_baseline_offset(margin_tag, margin_font, scale))
                self.page.alpha_composite(patch, (int(tag_x), int(top)))
            if kind == 'bullet' and i == 0:
                self.draw_aa_circle(x + 9, baseline - 28, radius=4.5, color=(0, 0, 0, 255))
                x += 35
            end = self.write_line(line, font, x, baseline, scale, style['spacing'], 'heading' if heading else 'body', line_angle=line_angle)
            if heading and i == len(lines) - 1:
                start_ux = x
                end_ux = min(x + line_w + 3, self.r.right_margin_x)
                rad = math.radians(line_angle)
                tan_a = math.tan(rad)
                u_offset = max(16, round(font.size * 0.18))
                u_y1 = baseline + u_offset + (start_ux - x) * tan_a
                u_y2 = baseline + u_offset + (end_ux - x) * tan_a
                self.draw_hand_line((start_ux, u_y1), (end_ux, u_y2), width=3.6, overshoot=False, temperature=0.30)
            self.y += height + style['line_gap']
        self.y += 32 if heading else 16

    def table(self, rows):
        if not rows:
            return
        columns = max(len(row) for row in rows)
        if not columns:
            return
        font = ImageFont.truetype(self.r.font_path, round(self.r.font_size * 0.78))
        ascent, descent = self.ink_metrics(font)
        line_height = ascent + descent + 16
        padding = 22

        # Dynamically allocate column widths based on maximum character length per column
        max_lens = [max((len(str(r[c])) for r in rows if c < len(r)), default=1) for c in range(columns)]
        tot_chars = sum(max_lens)
        col_ratios = [max(0.25, min(0.75, c / tot_chars)) for c in max_lens]
        norm_ratios = [r / sum(col_ratios) for r in col_ratios]
        col_widths = [round(r * self.available_width) for r in norm_ratios]

        left = self.r.left_margin_x
        right = self.r.right_margin_x
        col_edges = [left]
        for w in col_widths[:-1]:
            col_edges.append(col_edges[-1] + w)
        col_edges.append(right)

        prepared = []
        for row in rows:
            cells = [self.wrap(str(row[i]) if i < len(row) else '', font, col_widths[i] - padding * 2 - 14, 1.0) for i in range(columns)]
            height = max(len(cell) for cell in cells) * line_height + padding * 2
            prepared.append((cells, height))
        self.y += 20

        # If the table header + at least 1 data row doesn't fit on the current page, start table on a fresh page
        min_start_h = prepared[0][1] + (prepared[1][1] if len(prepared) > 1 else 0)
        if self.y + min_start_h > self.r.bottom_margin_y and self.y > self.r.top_margin_y:
            self.new_page()

        # Partition prepared rows into page chunks
        chunks = []
        curr_chunk = []
        curr_h = 0
        limit_y = self.r.bottom_margin_y - self.y

        for item in prepared:
            row_h = item[1]
            if curr_chunk and (curr_h + row_h > limit_y):
                chunks.append(curr_chunk)
                curr_chunk = [item]
                curr_h = row_h
                limit_y = self.r.bottom_margin_y - self.r.top_margin_y
            else:
                curr_chunk.append(item)
                curr_h += row_h
        if curr_chunk:
            chunks.append(curr_chunk)

        for chunk_idx, chunk in enumerate(chunks):
            if chunk_idx > 0:
                self.new_page()
            table_top = self.y
            row_dividers = []
            for item in chunk:
                cells, row_height = item
                row_top = self.y
                row_bottom = row_top + row_height
                row_dividers.append(row_bottom)
                for column, lines in enumerate(cells):
                    style = self.r._get_line_style(len(self.pages) - 1, self.line)
                    scale = 1 + (style['scale'] - 1) * .35
                    for row_line, text in enumerate(lines):
                        baseline = row_top + padding + row_line * line_height + ascent * scale
                        self.write_line(text, font, col_edges[column] + padding - 4, baseline, scale)
                self.y = row_bottom

            table_bottom = self.y
            # Horizontal lines with subtle organic overshoot
            self.draw_hand_line((left, table_top), (right, table_top), width=3.0, overshoot=True, temperature=0.45)
            for rb in row_dividers:
                self.draw_hand_line((left, rb), (right, rb), width=2.6, overshoot=True, temperature=0.45)
            # Continuous vertical lines from top to bottom
            for x in col_edges:
                self.draw_hand_line((x, table_top), (x, table_bottom), width=2.8, overshoot=True, temperature=0.45)

        self.y += 35

    def flow(self, nodes, arrows=None):
        if not nodes:
            return
        if arrows is None:
            arrows = ['forward'] * (len(nodes) - 1)

        font = ImageFont.truetype(self.r.font_path, round(self.r.font_size * 0.80))
        ascent, descent = self.ink_metrics(font)
        line_height = ascent + descent + 16

        # Check if nodes can fit horizontally: 2 to 4 nodes with concise labels
        total_chars = sum(len(str(n)) for n in nodes)
        can_fit_horizontal = (len(nodes) <= 4 and total_chars <= 65)

        if can_fit_horizontal:
            count = len(nodes)
            arrow_gap = 150
            avail_w = self.available_width - 40 - (count - 1) * arrow_gap
            box_w = max(240, min(540, avail_w // count))
            total_block_w = count * box_w + (count - 1) * arrow_gap
            start_x = self.r.left_margin_x + (self.available_width - total_block_w) // 2

            prepared = [self.wrap(str(node), font, box_w - 40) for node in nodes]
            box_h = max(130, max(len(lines) for lines in prepared) * line_height + 40)

            self.reserve(box_h + 60)
            top = self.y + 20

            for i, (lines, node) in enumerate(zip(prepared, nodes)):
                cur_box_x = start_x + i * (box_w + arrow_gap)
                self.draw_hand_box(cur_box_x, top, box_w, box_h, width=3.4)
                text_top = top + (box_h - len(lines) * line_height) // 2 + ascent
                for n, text in enumerate(lines):
                    line_w = self.width(text, font)
                    tx = cur_box_x + (box_w - line_w) // 2
                    self.write_line(text, font, tx, text_top + n * line_height)

                if i < count - 1:
                    arrow_dir = arrows[i] if i < len(arrows) else 'forward'
                    a_start_x = cur_box_x + box_w + 14
                    a_end_x = cur_box_x + box_w + arrow_gap - 14
                    a_y = top + box_h // 2
                    self.draw_hand_arrow((a_start_x, a_y), (a_end_x, a_y), width=3.4, barb_len=30, direction=arrow_dir)

            self.y += box_h + 55
            return

        # Vertical layout for multi-line or long nodes
        box_width = min(self.available_width - 90, 1150)
        prepared = [self.wrap(str(node), font, box_width - 100) for node in nodes]
        heights = [max(130, len(lines) * line_height + 44) for lines in prepared]
        gap = 80
        total = sum(heights) + gap * (len(nodes) - 1)
        if total <= self.r.bottom_margin_y - self.r.top_margin_y:
            self.reserve(total)
        left = self.r.left_margin_x + (self.available_width - box_width) / 2
        center = left + box_width / 2

        for i, (lines, height) in enumerate(zip(prepared, heights)):
            self.reserve(height)
            top = self.y
            bottom = top + height
            self.draw_hand_box(left, top, box_width, height, width=3.4)
            for n, text in enumerate(lines):
                x = left + (box_width - self.width(text, font)) / 2 - 12
                self.write_line(text, font, x, top + 22 + n * line_height + ascent)
            self.y = bottom
            if i < len(nodes) - 1:
                arrow_dir = arrows[i] if i < len(arrows) else 'forward'
                if self.y + gap + heights[i + 1] > self.r.bottom_margin_y:
                    self.new_page()
                else:
                    self.draw_hand_arrow((center, bottom + 6), (center, bottom + gap - 10), width=3.4, barb_len=30, direction=arrow_dir)
                    self.y += gap
        self.y += 35

    def venn_diagram(self, block):
        """Draw an authentic hand-sketched Venn diagram with overlapping shaded regions."""
        title = block.get('title', '')
        left_label = block.get('left', 'Relation R')
        right_label = block.get('right', 'Relation S')
        overlap_label = block.get('overlap', 'R ∩ S')
        formula = block.get('formula', '')

        font = ImageFont.truetype(self.r.font_path, round(self.r.font_size * 0.82))
        ascent, descent = self.ink_metrics(font)
        line_height = ascent + descent + 18

        center_x = self.r.left_margin_x + self.available_width // 2
        cy = self.y + 190
        rx = 360
        ry = 150
        offset_x = 205

        # Check total height required: top label + ellipses + bottom overlap label + formula label
        overlap_baseline = cy + ry + 25 + ascent
        cap_text = formula or title
        cap_baseline = overlap_baseline + line_height if cap_text else overlap_baseline
        total_h = (cap_baseline - self.y) + descent + 30
        self.reserve(total_h)

        # Recompute cy in case new_page was triggered by self.reserve
        cy = self.y + 190
        overlap_baseline = cy + ry + 25 + ascent
        cap_baseline = overlap_baseline + line_height

        cx1 = center_x - offset_x
        cx2 = center_x + offset_x

        def inside_lens(x, y):
            d1 = ((x - cx1) ** 2) / (rx ** 2) + ((y - cy) ** 2) / (ry ** 2)
            d2 = ((x - cx2) ** 2) / (rx ** 2) + ((y - cy) ** 2) / (ry ** 2)
            return d1 <= 1.0 and d2 <= 1.0

        bounds = (int(cx1 - rx), int(cy - ry), int(cx2 + rx), int(cy + ry))
        self.draw_hand_hatch(inside_lens, bounds, step=24, width=2.2)

        self.draw_hand_ellipse(cx1, cy, rx, ry, width=3.4)
        self.draw_hand_ellipse(cx2, cy, rx, ry, width=3.4)

        # Set labels placed above the ellipses to avoid collision
        lw = self.width(left_label, font)
        self.write_line(left_label, font, cx1 - rx // 2 - lw // 2, cy - ry - 20)

        rw = self.width(right_label, font)
        self.write_line(right_label, font, cx2 + rx // 2 - rw // 2, cy - ry - 20)

        # Overlap label placed clearly below ellipses
        ow = self.width(overlap_label, font)
        self.write_line(overlap_label, font, center_x - ow // 2, overlap_baseline)

        if cap_text:
            cw = self.width(cap_text, font)
            self.write_line(cap_text, font, center_x - cw // 2, cap_baseline)

        self.y += total_h + 35

    def flow_height(self, nodes):
        if not nodes:
            return 0
        font = ImageFont.truetype(self.r.font_path, round(self.r.font_size * 0.80))
        box_width = min(self.available_width - 90, 1150)
        line_height = sum(self.ink_metrics(font)) + 16
        heights = [max(130, len(self.wrap(str(node), font, box_width - 100)) * line_height + 44) for node in nodes]
        return sum(heights) + 84 * max(0, len(nodes) - 1)

    def illustration(self, data):
        image = Image.open(io.BytesIO(data)).convert('RGBA')
        white = Image.new('RGBA', image.size, 'white')
        white.alpha_composite(image)
        gray = ImageOps.autocontrast(white.convert('L'))
        gray = gray.point(lambda p: 0 if p < 185 else 255)
        bounds = ImageOps.invert(gray).getbbox()
        if not bounds:
            return
        gray = gray.crop(bounds)
        factor = min(self.available_width / gray.width, 1250 / gray.height)
        gray = gray.resize((max(1, round(gray.width * factor)), max(1, round(gray.height * factor))), Image.Resampling.LANCZOS)
        self.reserve(gray.height + 35)
        self.page.paste(gray, (round(self.r.left_margin_x + (self.available_width - gray.width) / 2), round(self.y)))
        self.y += gray.height + 35

    def render(self, blocks):
        expanded = []
        for block in blocks:
            if block['type'] == 'raw_text':
                expanded.extend(self.r._parse_text_into_tokens(block['text']))
            else:
                expanded.append(block)
        structured = structure_blocks(expanded)
        word_counts = Counter()
        for block in structured:
            if block['type'] == 'table':
                values = [cell for row in block.get('rows', []) for cell in row]
            elif block['type'] == 'flow':
                values = block.get('nodes', [])
            elif block['type'] in ('diagram', 'venn'):
                values = [block.get('title', ''), block.get('formula', ''), block.get('overlap', '')]
            else:
                values = [block.get('text', '')]
            for value in values:
                word_counts.update(
                    token.casefold() for token in re.findall(r'\w+(?:[-\']\w+)*', value, re.UNICODE)
                    if not token.isdigit()
                )
        self.repeated_words = {word for word, count in word_counts.items() if count > 1}
        self.word_occurrences = {}
        for index, block in enumerate(structured):
            kind = block['type']
            if kind in {'heading1', 'heading2'} and index + 1 < len(structured):
                next_block = structured[index + 1]
                heading_font = self.r.font_heading
                heading_height = max(self.r.line_spacing, sum(self.ink_metrics(heading_font)) * 1.06 + 22) + 32
                following = 200
                if next_block['type'] == 'flow':
                    following = self.flow_height(next_block.get('nodes', []))
                self.reserve(heading_height + following)
            if kind == 'margin_item' and index + 1 < len(structured) and structured[index + 1]['type'] == 'flow':
                font = self.r.font_main
                ascent, descent = self.ink_metrics(font)
                line_height = max(self.r.line_spacing, (ascent + descent) * 1.06 + 22)
                lines = self.wrap(block.get('text', ''), font, self.available_width - 48, 1.0)
                self.reserve(line_height * len(lines) + 26 + self.flow_height(structured[index + 1].get('nodes', [])))
            if kind == 'table':
                self.table(block.get('rows', []))
            elif kind == 'flow':
                self.flow(block.get('nodes', []), block.get('arrows', None))
            elif kind in ('diagram', 'venn') or 'left' in block:
                self.venn_diagram(block)
            elif kind == 'image':
                self.illustration(block['data'])
            elif kind == 'empty_line':
                self.y += self.r.line_spacing * .25
            elif kind == 'page_break':
                self.new_page()
            else:
                self.paragraph(block)
        return [page.convert('RGB') for page in self.pages]
