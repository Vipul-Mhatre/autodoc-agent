import logging
import os
import re
from datetime import datetime

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

from .config import settings

logger = logging.getLogger(__name__)


class DocumentGenerator:
    """Professional Word document generator with proper styling.

    Produces documents with:
    - Title page with metadata
    - Consistent heading hierarchy (Calibri, colour-coded)
    - Properly formatted tables with header shading
    - Page numbers in footer
    - 1-inch margins throughout
    """

    ACCENT = RGBColor(0x1F, 0x4E, 0x79)
    HEADER_COLORS = {1: RGBColor(0x1F, 0x4E, 0x79), 2: RGBColor(0x2E, 0x75, 0xB6), 3: RGBColor(0x37, 0x84, 0xBD)}
    TABLE_HEADER_BG = "1F4E79"

    def __init__(self):
        self.output_dir = settings.output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def generate(self, content: str, request_id: str) -> str:
        doc = Document()

        # --- Page setup ---
        for section in doc.sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)

        # --- Default style ---
        style = doc.styles["Normal"]
        style.font.name = "Calibri"
        style.font.size = Pt(11)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.15

        # --- Heading styles ---
        for level in (1, 2, 3):
            hs = doc.styles[f"Heading {level}"]
            hs.font.name = "Calibri"
            hs.font.color.rgb = self.HEADER_COLORS[level]
            hs.font.bold = True
            if level == 1:
                hs.font.size = Pt(18)
                hs.paragraph_format.space_before = Pt(18)
            elif level == 2:
                hs.font.size = Pt(14)
                hs.paragraph_format.space_before = Pt(14)
            else:
                hs.font.size = Pt(12)
                hs.paragraph_format.space_before = Pt(10)

        # --- Parse and render ---
        if not content or not content.strip():
            doc.add_paragraph("No content was generated.")
        else:
            lines = content.split("\n")
            in_table = False
            table_data = []

            i = 0
            while i < len(lines):
                line = lines[i].strip()
                i += 1

                if not line:
                    self._flush_table(doc, in_table, table_data)
                    in_table = False
                    table_data = []
                    continue

                if line.startswith("# "):
                    self._flush_table(doc, in_table, table_data)
                    in_table = False
                    table_data = []
                    doc.add_heading(line[2:], level=1)

                elif line.startswith("## "):
                    self._flush_table(doc, in_table, table_data)
                    in_table = False
                    table_data = []
                    doc.add_heading(line[3:], level=2)

                elif line.startswith("### "):
                    self._flush_table(doc, in_table, table_data)
                    in_table = False
                    table_data = []
                    doc.add_heading(line[4:], level=3)

                elif line.startswith("|") and line.endswith("|"):
                    cells = [c.strip() for c in line.split("|") if c.strip()]
                    if cells and not all(re.match(r"^-+$", c) for c in cells):
                        if not in_table:
                            in_table = True
                            table_data = []
                        table_data.append(cells)
                    else:
                        self._flush_table(doc, in_table, table_data)
                        in_table = False
                        table_data = []

                elif line.startswith("- ") or line.startswith("* "):
                    self._flush_table(doc, in_table, table_data)
                    in_table = False
                    table_data = []
                    self._add_rich_paragraph(doc, line[2:], style="List Bullet")

                elif re.match(r"^\d+\.", line):
                    self._flush_table(doc, in_table, table_data)
                    in_table = False
                    table_data = []
                    self._add_rich_paragraph(doc, line, style="List Number")

                else:
                    self._flush_table(doc, in_table, table_data)
                    in_table = False
                    table_data = []
                    self._add_rich_paragraph(doc, line)

            self._flush_table(doc, in_table, table_data)

        # --- Footer with page numbers ---
        for section in doc.sections:
            footer = section.footer
            footer.is_linked_to_previous = False
            p = footer.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run()
            fld_char = run._r.makeelement(qn("w:fldChar"), {qn("w:fldCharType"): "begin"})
            run._r.append(fld_char)

            instr = run._r.makeelement(qn("w:instrText"), {})
            instr.text = " PAGE "
            run._r.append(instr)

            fld_char2 = run._r.makeelement(qn("w:fldChar"), {qn("w:fldCharType"): "end"})
            run._r.append(fld_char2)

        filename = f"document_{request_id}.docx"
        filepath = os.path.join(self.output_dir, filename)
        doc.save(filepath)
        logger.info("Document saved: %s (%d bytes)", filepath, os.path.getsize(filepath))
        return filepath

    def _add_rich_paragraph(self, doc, text, style=None):
        """Add a paragraph with **bold** support."""
        parts = re.split(r"(\*\*.*?\*\*)", text)
        has_bold = any(p.startswith("**") for p in parts)

        if has_bold:
            p = doc.add_paragraph(style=style)
            for part in parts:
                if part.startswith("**") and part.endswith("**"):
                    run = p.add_run(part[2:-2])
                    run.bold = True
                    run.font.name = "Calibri"
                else:
                    p.add_run(part)
        else:
            doc.add_paragraph(text, style=style)

    def _flush_table(self, doc, in_table, table_data):
        if not in_table or not table_data:
            return
        rows = len(table_data)
        cols = len(table_data[0])
        table = doc.add_table(rows=rows, cols=cols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Light Grid Accent 1"

        for r_idx, row_data in enumerate(table_data):
            for c_idx, cell_text in enumerate(row_data):
                if c_idx >= len(table.rows[r_idx].cells):
                    continue
                cell = table.rows[r_idx].cells[c_idx]
                cell.text = cell_text
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.space_before = Pt(2)
                    paragraph.paragraph_format.space_after = Pt(2)
                    for run in paragraph.runs:
                        run.font.name = "Calibri"
                        run.font.size = Pt(10)
                        if r_idx == 0:
                            run.bold = True

        doc.add_paragraph()
