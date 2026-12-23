"""Document Export Service

Exports resumes and cover letters to PDF and DOCX formats:
- Original resume files (PDF preserves original formatting)
- Tailored resume content
- Cover letter content

Uses python-docx for DOCX and fpdf for PDF generation.
"""

from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
import os

from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE


class DocumentExporter:
    """Exports resume content to various formats"""

    def __init__(self, output_dir: str = "./storage/generated"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def export_docx(self,
                    content: Dict[str, Any],
                    doc_type: str = "resume",
                    title: str = "Document",
                    metadata: Optional[Dict] = None) -> Path:
        """Export content to DOCX format

        Args:
            content: Dictionary with 'sections' key containing list of section dicts
            doc_type: 'resume', 'cover_letter', or 'tailored_resume'
            title: Document title
            metadata: Optional metadata (skills, match_score, etc.)

        Returns:
            Path to the generated DOCX file
        """
        doc = Document()

        # Set default style
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Calibri'
        font.size = Pt(11)

        # Add title
        if doc_type == 'cover_letter':
            self._add_cover_letter_header(doc, content)
        else:
            self._add_resume_header(doc, content)

        # Add sections
        for section in content.get('sections', []):
            self._add_section(doc, section)

        # Save
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{title.lower().replace(' ', '_')}_{timestamp}.docx"
        filepath = self.output_dir / filename
        doc.save(str(filepath))

        return filepath

    def _add_resume_header(self, doc: Document, content: Dict[str, Any]):
        """Add resume header with contact info"""
        contact = content.get('contact', {})

        # Name (large, bold)
        p = doc.add_paragraph()
        run = p.add_run(contact.get('name', 'Name'))
        run.bold = True
        run.font.size = Pt(20)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Contact info
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        contacts = []
        if contact.get('email'):
            contacts.append(contact['email'])
        if contact.get('phone'):
            contacts.append(contact['phone'])
        if contact.get('location'):
            contacts.append(contact['location'])
        p.add_run(' | '.join(contacts))
        p.style = doc.styles['Normal']

        doc.add_paragraph()

        # Metadata in footer
        if contact.get('headline'):
            p = doc.add_paragraph()
            p.add_run(contact['headline']).italic
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def _add_cover_letter_header(self, doc: Document, content: Dict[str, Any]):
        """Add cover letter header"""
        contact = content.get('contact', {})
        job_info = content.get('job_info', {})

        # Contact info (top left)
        if contact.get('name'):
            doc.add_paragraph(contact['name'])
        if contact.get('location'):
            doc.add_paragraph(contact.get('location', ''))
        if contact.get('email'):
            doc.add_paragraph(contact['email'])
        if contact.get('phone'):
            doc.add_paragraph(contact['phone'])

        doc.add_paragraph()
        doc.add_paragraph()

        # Date
        doc.add_paragraph(datetime.now().strftime('%B %d, %Y'))

        doc.add_paragraph()
        doc.add_paragraph()

        # Hiring manager info
        company = job_info.get('company_name', 'Hiring Manager')
        title = job_info.get('job_title', '')
        doc.add_paragraph(f"{company}")
        doc.add_paragraph(f"Attn: Hiring Manager")

        doc.add_paragraph()
        doc.add_paragraph(f"Dear Hiring Manager,")

        doc.add_paragraph()

    def _add_section(self, doc: Document, section: Dict[str, Any]):
        """Add a section to the document"""
        title = section.get('title', '')
        is_heading = section.get('is_heading', False)

        # Section header
        if title:
            p = doc.add_paragraph(title)
            p.style = doc.styles['Heading 2']

        # Content
        content_type = section.get('type', 'paragraph')

        if content_type == 'list':
            for item in section.get('items', []):
                p = doc.add_paragraph()
                p.add_run('- ').font.bold = True
                p.add_run(str(item))
        elif content_type == 'paragraph':
            text = section.get('content', '')
            if text:
                doc.add_paragraph(text)
        elif content_type == 'contact':
            p = doc.add_paragraph()
            for label, value in section.get('fields', {}).items():
                if value:
                    p.add_run(f"{label}: {value}\n")

    def export_pdf(self, content: Dict[str, Any], title: str = "Document") -> Path:
        """Export content to PDF format.

        Uses fpdf with core Helvetica (latin-1 only): all text is sanitized
        via _pdf_safe so special characters (bullets, smart quotes, emoji)
        never crash generation.
        """
        from fpdf import FPDF
        from fpdf.enums import XPos, YPos

        # Return the cursor to the left margin on a new line after every
        # cell/multi_cell: fpdf2 does NOT reset x after multi_cell by
        # default, so consecutive calls would run out of horizontal space.
        NEXT_LINE = {"new_x": XPos.LMARGIN, "new_y": YPos.NEXT}

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font('Helvetica', '', 12)

        # Title
        pdf.set_font('Helvetica', 'B', 16)
        pdf.cell(0, 10, self._pdf_safe(title), align='C', **NEXT_LINE)
        pdf.ln(10)

        # Add content
        for section in content.get('sections', []):
            section_title = section.get('title', '')
            if section_title:
                pdf.set_font('Helvetica', 'B', 14)
                pdf.multi_cell(0, 10, self._pdf_safe(section_title), **NEXT_LINE)
                pdf.ln(4)

            if section.get('type') == 'paragraph':
                pdf.set_font('Helvetica', '', 12)
                pdf.multi_cell(0, 8, self._pdf_safe(section.get('content', '')), **NEXT_LINE)
            elif section.get('type') == 'list':
                pdf.set_font('Helvetica', '', 12)
                for item in section.get('items', []):
                    # ASCII bullet: core Helvetica is latin-1 only and the
                    # Unicode bullet U+2022 raises an encoding error.
                    pdf.multi_cell(0, 6, self._pdf_safe(f"- {item}"), **NEXT_LINE)
            elif section.get('type') == 'contact':
                pdf.set_font('Helvetica', '', 12)
                for label, value in section.get('fields', {}).items():
                    if value:
                        pdf.multi_cell(0, 6, self._pdf_safe(f"{label}: {value}"), **NEXT_LINE)

            pdf.ln(4)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{title.lower().replace(' ', '_')}_{timestamp}.pdf"
        filepath = self.output_dir / filename
        pdf.output(str(filepath))

        return filepath

    @staticmethod
    def _pdf_safe(text: str) -> str:
        """Sanitize text for fpdf core fonts (latin-1 with replacement)."""
        if not isinstance(text, str):
            text = str(text)
        return text.encode('latin-1', errors='replace').decode('latin-1')

    def export_original_resume(self, source_path: Path, title: str) -> Path:
        """Copy original resume file to generated directory with new name

        Preserves the original file format and content.
        """
        if not source_path.exists():
            raise FileNotFoundError(f"Source file not found: {source_path}")

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        new_filename = f"{title.lower().replace(' ', '_')}_{timestamp}_{source_path.suffix}"
        dest_path = self.output_dir / new_filename

        dest_path.write_bytes(source_path.read_bytes())

        return dest_path

    def export_tailored_resume(self,
                               parsed_data: Dict[str, Any],
                               job_requirements: Dict[str, Any],
                               title: str) -> Dict[str, Path]:
        """Export a tailored resume based on job requirements

        Returns paths to both DOCX and PDF versions.
        """
        # Build document content
        content = self._build_tailored_content(parsed_data, job_requirements)

        # Export both formats
        docx_path = self.export_docx(content, doc_type='tailored_resume', title=title)
        pdf_path = self.export_pdf(content, title=title)

        return {
            'docx': docx_path,
            'pdf': pdf_path
        }

    def _build_tailored_content(self,
                                parsed_data: Dict[str, Any],
                                job_reqs: Dict[str, Any]) -> Dict[str, Any]:
        """Build structured content for tailored resume"""
        sections = []

        # Header
        sections.append({
            'title': 'Resume',
            'is_heading': True
        })

        # Contact info
        contact = {
            'name': parsed_data.get('name', ''),
            'email': parsed_data.get('email', ''),
            'phone': parsed_data.get('phone', ''),
            'location': parsed_data.get('location', '')
        }
        sections.append({
            'type': 'contact',
            'fields': contact
        })

        # Summary
        if parsed_data.get('headline'):
            sections.append({
                'type': 'paragraph',
                'content': parsed_data['headline']
            })

        # Experience (reordered by relevance)
        experiences = parsed_data.get('experience', [])
        for exp in experiences:
            desc = exp.get('description', '') or ''
            if len(desc) > 200:
                desc = desc[:200] + '...'
            sections.append({
                'title': f"{exp.get('title', '')} @ {exp.get('company', '')}",
                'type': 'paragraph',
                'content': f"{exp.get('start_date', '')} - {exp.get('end_date', '')}\n{desc}"
            })

        # Skills
        skills = parsed_data.get('skills', [])
        sections.append({
            'title': 'Skills',
            'type': 'list',
            'items': skills
        })

        return {'sections': sections}


# Export function for easy import
def export_resume(content: Dict[str, Any],
                  doc_type: str = 'resume',
                  title: str = 'Resume',
                  metadata: Optional[Dict] = None,
                  output_dir: str = './storage/generated') -> Dict[str, Any]:
    """Export resume content to various formats

    Returns dict with paths to generated files
    """
    exporter = DocumentExporter(output_dir)

    result = {
        'success': True,
        'formats': {},
        'generated_at': datetime.now().isoformat()
    }

    try:
        # DOCX
        docx_path = exporter.export_docx(content, doc_type, title, metadata)
        result['formats']['docx'] = str(docx_path)

        # PDF
        pdf_path = exporter.export_pdf(content, title)
        result['formats']['pdf'] = str(pdf_path)

    except Exception as e:
        result['success'] = False
        result['error'] = str(e)

    return result

