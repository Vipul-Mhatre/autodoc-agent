import os
import re
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


class DocumentGenerator:
    """Generates formatted Word documents from markdown-like content."""

    def __init__(self):
        self.output_dir = "output"
        os.makedirs(self.output_dir, exist_ok=True)

    def generate(self, content: str, request_id: str) -> str:
        doc = Document()

        style = doc.styles['Normal']
        font = style.font
        font.name = 'Calibri'
        font.size = Pt(11)

        lines = content.split('\n')
        i = 0
        in_table = False
        table_data = []

        while i < len(lines):
            line = lines[i].strip()
            i += 1

            if not line:
                if in_table and table_data:
                    self._add_table(doc, table_data)
                    table_data = []
                    in_table = False
                continue

            if line.startswith('# '):
                if in_table and table_data:
                    self._add_table(doc, table_data)
                    table_data = []
                    in_table = False
                doc.add_heading(line[2:], level=1)

            elif line.startswith('## '):
                if in_table and table_data:
                    self._add_table(doc, table_data)
                    table_data = []
                    in_table = False
                doc.add_heading(line[3:], level=2)

            elif line.startswith('### '):
                if in_table and table_data:
                    self._add_table(doc, table_data)
                    table_data = []
                    in_table = False
                doc.add_heading(line[4:], level=3)

            elif line.startswith('|') and line.endswith('|'):
                if not in_table:
                    in_table = True
                    table_data = []
                cells = [c.strip() for c in line.split('|') if c.strip()]
                if cells:
                    # Skip separator rows (|---|)
                    if not all(re.match(r'^-+$', c) for c in cells):
                        table_data.append(cells)

            elif line.startswith('- ') or line.startswith('* '):
                if in_table and table_data:
                    self._add_table(doc, table_data)
                    table_data = []
                    in_table = False
                text = line[2:]
                p = doc.add_paragraph(text, style='List Bullet')

            elif re.match(r'^\d+\.', line):
                if in_table and table_data:
                    self._add_table(doc, table_data)
                    table_data = []
                    in_table = False
                p = doc.add_paragraph(line, style='List Number')

            else:
                if in_table and table_data:
                    self._add_table(doc, table_data)
                    table_data = []
                    in_table = False
                # Bold text handling **text**
                parts = re.split(r'(\*\*.*?\*\*)', line)
                if len(parts) > 1:
                    p = doc.add_paragraph()
                    for part in parts:
                        if part.startswith('**') and part.endswith('**'):
                            run = p.add_run(part[2:-2])
                            run.bold = True
                        else:
                            p.add_run(part)
                else:
                    doc.add_paragraph(line)

        if in_table and table_data:
            self._add_table(doc, table_data)

        filename = f"document_{request_id}.docx"
        filepath = os.path.join(self.output_dir, filename)
        doc.save(filepath)
        return filepath

    def _add_table(self, doc, table_data):
        if not table_data:
            return
        table = doc.add_table(rows=len(table_data), cols=len(table_data[0]))
        table.style = 'Light Grid Accent 1'
        for r_idx, row_data in enumerate(table_data):
            for c_idx, cell_text in enumerate(row_data):
                if c_idx < len(table.rows[r_idx].cells):
                    table.rows[r_idx].cells[c_idx].text = cell_text
        doc.add_paragraph()
