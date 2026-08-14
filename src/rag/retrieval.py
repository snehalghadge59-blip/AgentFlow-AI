"""Vector store and retrieval engine for document search."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from src.rag.chunking import DocumentChunk
from src.rag.embeddings import cosine_similarity, get_embeddings, get_query_embedding


class SearchResult(BaseModel):
    """Retrieved document chunk with similarity score."""
    chunk_id: str
    doc_id: str
    filename: str
    content: str
    score: float
    metadata: Dict[str, Any] = Field(default_factory=dict)


class VectorStore:
    """In-memory vector store with persistence and similarity retrieval."""

    def __init__(self):
        self.chunks: Dict[str, DocumentChunk] = {}
        self.vectors: Dict[str, List[float]] = {}

    def add_chunks(self, chunks: List[DocumentChunk]) -> int:
        """Embed and index document chunks."""
        if not chunks:
            return 0

        texts = [c.content for c in chunks]
        embeddings = get_embeddings(texts)

        for chunk, emb in zip(chunks, embeddings):
            self.chunks[chunk.chunk_id] = chunk
            self.vectors[chunk.chunk_id] = emb

        return len(chunks)

    def search(
        self,
        query: str,
        top_k: int = 4,
        score_threshold: float = 0.15,
        doc_id_filter: Optional[str] = None,
    ) -> List[SearchResult]:
        """
        Retrieve most semantically similar chunks for a query.
        
        Args:
            query: Search query text
            top_k: Max results to return
            score_threshold: Minimum cosine similarity score
            doc_id_filter: Optional filter by specific document ID
            
        Returns:
            List of SearchResult objects sorted by score descending
        """
        if not self.chunks or not query.strip():
            return []

        query_vec = get_query_embedding(query)
        scored_results: List[SearchResult] = []

        for chunk_id, vec in self.vectors.items():
            chunk = self.chunks[chunk_id]
            if doc_id_filter and chunk.doc_id != doc_id_filter:
                continue

            score = cosine_similarity(query_vec, vec)
            if score >= score_threshold:
                scored_results.append(
                    SearchResult(
                        chunk_id=chunk.chunk_id,
                        doc_id=chunk.doc_id,
                        filename=chunk.filename,
                        content=chunk.content,
                        score=round(score, 4),
                        metadata=chunk.metadata,
                    )
                )

        # Sort by score descending
        scored_results.sort(key=lambda x: x.score, reverse=True)
        return scored_results[:top_k]

    def clear(self):
        """Clear all indexed documents."""
        self.chunks.clear()
        self.vectors.clear()

    def count(self) -> int:
        return len(self.chunks)


# Global VectorStore instance
_global_vector_store = VectorStore()


def get_vector_store() -> VectorStore:
    return _global_vector_store
