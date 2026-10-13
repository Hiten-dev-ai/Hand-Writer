"""
Local Web Server for AI Handwritten Assignment Generator
Provides web interface and REST API endpoints.
"""

import os
import io
import json
import base64
import urllib.parse
from http.server import HTTPServer, SimpleHTTPRequestHandler
from engine.renderer import HandwritingRenderer, FONT_MAP, INK_PRESETS
from engine.ai_generator import generate_assignment_with_ai

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
INPUT_DIR = os.path.join(BASE_DIR, "Input")
OUTPUT_DIR = os.path.join(BASE_DIR, "Output")
os.makedirs(INPUT_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

class AssignmentHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in ["/", "/index.html"]:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            with open(os.path.join(STATIC_DIR, "index.html"), "rb") as f:
                self.wfile.write(f.read())
            return

        elif path.startswith("/static/"):
            file_name = path[len("/static/"):]
            file_path = os.path.join(STATIC_DIR, file_name)
            if os.path.exists(file_path):
                self.send_response(200)
                if file_name.endswith(".css"):
                    self.send_header("Content-Type", "text/css")
                elif file_name.endswith(".js"):
                    self.send_header("Content-Type", "application/javascript")
                self.end_headers()
                with open(file_path, "rb") as f:
                    self.wfile.write(f.read())
                return

        elif path.lower().startswith("/output/"):
            file_name = os.path.basename(path)
            file_path = os.path.join(OUTPUT_DIR, file_name)
            if os.path.exists(file_path):
                self.send_response(200)
                if file_name.endswith(".pdf"):
                    self.send_header("Content-Type", "application/pdf")
                    self.send_header("Content-Disposition", f'inline; filename="{file_name}"')
                elif file_name.endswith(".png"):
                    self.send_header("Content-Type", "image/png")
                self.end_headers()
                with open(file_path, "rb") as f:
                    self.wfile.write(f.read())
                return

        # Default fallback
        self.send_error(404, "File not found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get("Content-Length", 0))
        post_body = self.rfile.read(content_length)

        try:
            req_data = json.loads(post_body.decode("utf-8")) if post_body else {}
        except Exception:
            req_data = {}

        if path == "/api/render":
            self._handle_render(req_data)
        elif path == "/api/generate-ai":
            self._handle_generate_ai(req_data)
        elif path == "/api/export-pdf":
            self._handle_export_pdf(req_data)
        else:
            self.send_error(404, "Endpoint not found")

    def _handle_render(self, data: dict):
        text = data.get("text", "")
        font_key = data.get("font", "student_cursive")
        paper_style = data.get("paper_style", "top_left_guides")
        ink_style = data.get("ink_style", "classic_black")
        heading_ink = data.get("heading_ink", "same")
        font_size = int(data.get("font_size", 72))
        jitter_level = float(data.get("jitter_level", 2.5))
        date_text = data.get("date_text", "")
        subject_text = data.get("subject_text", "")

        renderer = HandwritingRenderer(
            font_key=font_key,
            paper_style=paper_style,
            ink_style=ink_style,
            heading_ink=heading_ink,
            font_size=font_size,
            jitter_level=jitter_level,
            date_text=date_text,
            subject_text=subject_text,
        )

        pages = renderer.render_assignment(text)
        preview_images = []

        for p_idx, page in enumerate(pages):
            # Save downsampled preview for fast web UI display (width 1100 px)
            preview_w = 1100
            preview_h = int(page.height * (preview_w / page.width))
            resized = page.resize((preview_w, preview_h))
            
            buf = io.BytesIO()
            resized.save(buf, format="JPEG", quality=85)
            b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
            preview_images.append(f"data:image/jpeg;base64,{b64_str}")

        resp_data = {
            "success": True,
            "page_count": len(pages),
            "previews": preview_images
        }
        self._send_json(resp_data)

    def _handle_generate_ai(self, data: dict):
        prompt = data.get("prompt", "")
        subject = data.get("subject", "")
        generated_text = generate_assignment_with_ai(prompt, subject)
        self._send_json({"success": True, "text": generated_text})

    def _handle_export_pdf(self, data: dict):
        text = data.get("text", "")
        font_key = data.get("font", "student_cursive")
        paper_style = data.get("paper_style", "top_left_guides")
        ink_style = data.get("ink_style", "classic_black")
        heading_ink = data.get("heading_ink", "same")
        font_size = int(data.get("font_size", 72))
        jitter_level = float(data.get("jitter_level", 2.5))
        date_text = data.get("date_text", "")
        subject_text = data.get("subject_text", "")

        renderer = HandwritingRenderer(
            font_key=font_key,
            paper_style=paper_style,
            ink_style=ink_style,
            heading_ink=heading_ink,
            font_size=font_size,
            jitter_level=jitter_level,
            date_text=date_text,
            subject_text=subject_text,
            dpi=300,
        )

        pages = renderer.render_assignment(text)
        pdf_filename = f"handwritten_assignment_{os.getpid()}.pdf"
        pdf_path = os.path.join(OUTPUT_DIR, pdf_filename)
        renderer.export_pdf(pages, pdf_path)

        self._send_json({
            "success": True,
            "pdf_url": f"/output/{pdf_filename}",
            "filename": pdf_filename,
            "page_count": len(pages)
        })

    def _send_json(self, data: dict, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

def run_server(port: int = 5050):
    server_address = ("", port)
    httpd = HTTPServer(server_address, AssignmentHandler)
    print(f"Handwritten Assignment Generator running at: http://localhost:{port}")
    httpd.serve_forever()

if __name__ == "__main__":
    run_server()
