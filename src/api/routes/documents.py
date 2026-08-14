"""Document upload and RAG indexing endpoints."""

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from src.api.schemas import DocumentUploadResponse
from src.rag.chunking import chunk_document
from src.rag.ingestion import ingest_file
from src.rag.retrieval import get_vector_store

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and index a document for RAG retrieval",
)
async def upload_document(
    file: UploadFile = File(...),
) -> DocumentUploadResponse:
    """
    Ingest a PDF, TXT, DOCX, or Markdown document:
    1. Parses document content
    2. Splits into recursive semantic chunks
    3. Generates vector embeddings
    4. Indexes into the RAG vector store for specialist retrieval
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing filename.",
        )

    # Validate file size (max 20MB)
    content_bytes = await file.read()
    if len(content_bytes) > 20 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds maximum allowable limit of 20MB.",
        )

    # Ingest & Parse
    doc = ingest_file(filename=file.filename, content_bytes=content_bytes)
    if not doc.content.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Failed to extract textual content from uploaded file.",
        )

    # Chunk
    chunks = chunk_document(doc, chunk_size=500, chunk_overlap=50)

    # Index into VectorStore
    vector_store = get_vector_store()
    indexed_count = vector_store.add_chunks(chunks)

    return DocumentUploadResponse(
        doc_id=doc.doc_id,
        filename=doc.filename,
        chunks_indexed=indexed_count,
        char_count=len(doc.content),
        message=f"Successfully indexed {indexed_count} chunk(s) from '{doc.filename}' into RAG knowledge base.",
    )
