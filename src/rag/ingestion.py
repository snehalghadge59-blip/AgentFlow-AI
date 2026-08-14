"""Document ingestion module supporting PDF, TXT, DOCX, and Markdown formats."""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class Document(BaseModel):
    """Represent an ingested raw document or parsed chunk."""
    doc_id: str
    filename: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    file_type: str = "text"


def parse_text(content_bytes: bytes, filename: str) -> str:
    """Parse raw UTF-8 or ASCII text."""
    try:
        return content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return content_bytes.decode("latin-1", errors="replace")


def parse_pdf(content_bytes: bytes, filename: str) -> str:
    """Parse PDF document content using pypdfium2 or pdfplumber."""
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(content_bytes)
        text_pages = []
        for i, page in enumerate(pdf):
            textpage = page.get_textpage()
            text = textpage.get_text_range()
            if text.strip():
                text_pages.append(f"--- Page {i+1} ---\n{text.strip()}")
        return "\n\n".join(text_pages)
    except Exception as e:
        # Fallback to pdfplumber or basic extraction
        try:
            import io
            import pdfplumber
            with pdfplumber.open(io.BytesIO(content_bytes)) as pdf:
                text_pages = [
                    f"--- Page {i+1} ---\n{p.extract_text()}"
                    for i, p in enumerate(pdf.pages)
                    if p.extract_text()
                ]
                return "\n\n".join(text_pages)
        except Exception as e2:
            return f"Error extracting PDF text: {e2}"


def parse_docx(content_bytes: bytes, filename: str) -> str:
    """Parse DOCX document content."""
    try:
        import io
        import zipfile
        import xml.etree.ElementTree as ET

        # Simple standalone docx text extractor from word/document.xml without heavy dependencies
        with zipfile.ZipFile(io.BytesIO(content_bytes)) as docx:
            xml_content = docx.read("word/document.xml")
            tree = ET.fromstring(xml_content)
            paragraphs = []
            for p in tree.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
                texts = [node.text for node in p.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t") if node.text]
                if texts:
                    paragraphs.append("".join(texts))
            return "\n\n".join(paragraphs)
    except Exception as e:
        return f"Error extracting DOCX text: {e}"


def ingest_file(filename: str, content_bytes: bytes, doc_id: Optional[str] = None) -> Document:
    """
    Ingest a file from bytes and parse into a Document.
    
    Args:
        filename: Name of the uploaded file
        content_bytes: Raw file bytes
        doc_id: Optional custom identifier
        
    Returns:
        Document instance
    """
    import uuid
    doc_id = doc_id or str(uuid.uuid4())
    ext = Path(filename).suffix.lower()
    
    if ext == ".pdf":
        text = parse_pdf(content_bytes, filename)
        file_type = "pdf"
    elif ext in [".docx", ".doc"]:
        text = parse_docx(content_bytes, filename)
        file_type = "docx"
    elif ext in [".txt", ".md", ".markdown", ".json", ".csv"]:
        text = parse_text(content_bytes, filename)
        file_type = ext.replace(".", "")
    else:
        text = parse_text(content_bytes, filename)
        file_type = "unknown"
        
    return Document(
        doc_id=doc_id,
        filename=filename,
        content=text,
        file_type=file_type,
        metadata={
            "filename": filename,
            "char_count": len(text),
            "file_type": file_type,
        }
    )
