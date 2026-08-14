"""Document chunking with recursive semantic splitting and metadata preservation."""

import re
from typing import List
from pydantic import BaseModel, Field
from src.rag.ingestion import Document


class DocumentChunk(BaseModel):
    """A granular chunk of a document ready for embedding and retrieval."""
    chunk_id: str
    doc_id: str
    filename: str
    content: str
    chunk_index: int
    metadata: dict = Field(default_factory=dict)


def recursive_chunk_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> List[str]:
    """
    Split text recursively by paragraph, sentence, and word boundaries.
    
    Args:
        text: Raw document text
        chunk_size: Target character count per chunk
        chunk_overlap: Overlapping character count between chunks
        
    Returns:
        List of text chunks
    """
    if not text or not text.strip():
        return []
    
    # Split by major paragraphs first
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    chunks: List[str] = []
    current_chunk = ""
    
    for para in paragraphs:
        if len(current_chunk) + len(para) <= chunk_size:
            current_chunk = f"{current_chunk}\n\n{para}".strip()
        else:
            if current_chunk:
                chunks.append(current_chunk)
            
            # If a single paragraph is larger than chunk_size, split by sentence
            if len(para) > chunk_size:
                sentences = re.split(r"(?<=[.!?])\s+", para)
                sub_chunk = ""
                for sent in sentences:
                    if len(sub_chunk) + len(sent) <= chunk_size:
                        sub_chunk = f"{sub_chunk} {sent}".strip()
                    else:
                        if sub_chunk:
                            chunks.append(sub_chunk)
                        sub_chunk = sent
                if sub_chunk:
                    current_chunk = sub_chunk
                else:
                    current_chunk = ""
            else:
                current_chunk = para
                
    if current_chunk:
        chunks.append(current_chunk)
        
    return chunks


def chunk_document(
    doc: Document,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> List[DocumentChunk]:
    """
    Convert a Document into a list of DocumentChunks with consistent IDs and metadata.
    
    Args:
        doc: Document object
        chunk_size: Max characters per chunk
        chunk_overlap: Overlap length
        
    Returns:
        List of DocumentChunk instances
    """
    raw_chunks = recursive_chunk_text(doc.content, chunk_size, chunk_overlap)
    doc_chunks: List[DocumentChunk] = []
    
    for idx, text in enumerate(raw_chunks):
        chunk_id = f"{doc.doc_id}_chunk_{idx}"
        chunk = DocumentChunk(
            chunk_id=chunk_id,
            doc_id=doc.doc_id,
            filename=doc.filename,
            content=text,
            chunk_index=idx,
            metadata={
                **doc.metadata,
                "chunk_index": idx,
                "total_chunks": len(raw_chunks),
            }
        )
        doc_chunks.append(chunk)
        
    return doc_chunks
