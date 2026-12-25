"""Resume management service for handling PDF and DOCX uploads with structured parsing"""

from pathlib import Path
from typing import Optional, Tuple, Any

from pydantic import BaseModel, ConfigDict
from pypdf import PdfReader
from docx import Document
from jinja2 import Template

from .resume_parser import parse_resume_structured, ResumeParser


class ResumeExtractionResult(BaseModel):
    """Result of resume text extraction and structured parsing"""
    success: bool
    text: str
    file_type: str
    error: Optional[str] = None
    metadata: dict = {}
    parsed_data: Optional[Any] = None


class ResumeMetadata(BaseModel):
    """Metadata about a resume"""
    title: str
    file_type: str
    file_size: int
    page_count: Optional[int] = None
    extract_success: bool = False


class ResumeService:
    """Service for resume upload, text extraction, and management"""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    def __init__(self, upload_dir: str = "./storage/uploads"):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def extract_text_from_pdf(self, file_path: Path) -> Tuple[str, dict]:
        """Extract text from a PDF file using pypdf"""
        try:
            reader = PdfReader(str(file_path))
            text = ""
            for page in reader.pages:
                text += page.extract_text() or ""

            metadata = {
                "page_count": len(reader.pages),
                "is_encrypted": reader.is_encrypted,
                "has_extractable_text": len(text.strip()) > 0
            }
            return text, metadata
        except Exception as e:
            raise RuntimeError(f"PDF extraction failed: {str(e)}") from e

    def extract_text_from_docx(self, file_path: Path) -> Tuple[str, dict]:
        """Extract text from a DOCX file using python-docx"""
        try:
            doc = Document(str(file_path))
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"

            # Extract headings as well
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + "\n"

            metadata = {
                "paragraph_count": len(doc.paragraphs),
                "table_count": len(doc.tables)
            }
            return text, metadata
        except Exception as e:
            raise RuntimeError(f"DOCX extraction failed: {str(e)}") from e

    def extract_text(self, file_path: Path) -> ResumeExtractionResult:
        """Extract text from a resume file (PDF or DOCX)"""
        if not file_path.exists():
            return ResumeExtractionResult(
                success=False,
                text="",
                file_type="",
                error=f"File not found: {file_path}"
            )

        file_extension = file_path.suffix.lower()
        file_type = file_extension.lstrip(".")

        try:
            if file_extension == ".pdf":
                text, metadata = self.extract_text_from_pdf(file_path)
            elif file_extension in (".docx", ".doc"):
                text, metadata = self.extract_text_from_docx(file_path)
            else:
                return ResumeExtractionResult(
                    success=False,
                    text="",
                    file_type=file_type,
                    error=f"Unsupported file type: {file_extension}"
                )

            # Parse structured data
            parse_result = parse_resume_structured(text)
            structured_dict = None
            if parse_result.success and parse_result.resume:
                structured_dict = parse_result.resume.model_dump()

            return ResumeExtractionResult(
                success=True,
                text=text,
                file_type=file_type,
                metadata=metadata,
                parsed_data=structured_dict
            )
        except Exception as e:
            return ResumeExtractionResult(
                success=False,
                text="",
                file_type=file_type,
                error=str(e)
            )

    def get_metadata(self, file_path: Path) -> ResumeMetadata:
        """Get metadata for a resume file"""
        stat = file_path.stat()
        file_type = file_path.suffix.lower().lstrip(".")
        file_size = stat.st_size

        extract_result = self.extract_text(file_path)

        return ResumeMetadata(
            title=file_path.stem,
            file_type=file_type,
            file_size=file_size,
            page_count=extract_result.metadata.get("page_count"),
            extract_success=extract_result.success
        )

    def save_uploaded_file(self, content: bytes, filename: str) -> Path:
        """Save an uploaded file and return the path"""
        safe_filename = Path(filename).name  # Remove any path components
        dest_path = self.upload_dir / safe_filename
        dest_path.write_bytes(content)
        return dest_path

    def load_resume_template(self, template_name: str = "base") -> Optional[Template]:
        """Load a Jinja2 resume template"""
        template_path = self.upload_dir / f"{template_name}.j2"
        if template_path.exists():
            return Template(template_path.read_text())
        return None

    def validate_resume(self, text: str, min_length: int = 100) -> dict:
        """Basic validation of extracted resume text"""
        return {
            "valid": len(text.strip()) >= min_length,
            "text_length": len(text),
            "word_count": len(text.split()),
            "char_count": len(text)
        }
