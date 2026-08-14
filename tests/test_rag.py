"""Tests for RAG document ingestion, chunking, vector embeddings, and retrieval."""

import pytest
from src.rag.ingestion import ingest_file
from src.rag.chunking import chunk_document
from src.rag.embeddings import cosine_similarity, get_embeddings, get_query_embedding
from src.rag.retrieval import VectorStore
from src.rag.citations import create_citations_from_search_results, format_citations_markdown


class TestRAGPipeline:
    """Test full RAG pipeline functionality."""

    def test_text_document_ingestion(self):
        text_content = "AgentFlow AI is a high-performance multi-agent platform for research and decision intelligence."
        doc = ingest_file("test_doc.txt", text_content.encode("utf-8"))

        assert doc.filename == "test_doc.txt"
        assert doc.file_type == "txt"
        assert len(doc.content) > 0

    def test_chunking_strategy(self):
        long_text = "Paragraph 1 with detailed information about LangGraph.\n\n" * 10
        doc = ingest_file("long_doc.txt", long_text.encode("utf-8"))
        chunks = chunk_document(doc, chunk_size=100, chunk_overlap=20)

        assert len(chunks) > 1
        assert chunks[0].doc_id == doc.doc_id
        assert "chunk_index" in chunks[0].metadata

    def test_embeddings_and_cosine_similarity(self):
        t1 = "Artificial intelligence and machine learning agents"
        t2 = "AI neural network agents and machine learning"
        t3 = "A recipe for baking chocolate chip cookies"

        emb = get_embeddings([t1, t2, t3])
        assert len(emb) == 3

        sim_related = cosine_similarity(emb[0], emb[1])
        sim_unrelated = cosine_similarity(emb[0], emb[2])

        assert sim_related > sim_unrelated

    def test_vector_store_indexing_and_retrieval(self):
        store = VectorStore()
        text_content = (
            "Section 1: LangGraph provides stateful multi-actor agent orchestration.\n\n"
            "Section 2: FastAPI powers high-performance asynchronous REST and WebSocket APIs.\n\n"
            "Section 3: PostgreSQL stores persistent task state and execution telemetry."
        )
        doc = ingest_file("architecture.txt", text_content.encode("utf-8"))
        chunks = chunk_document(doc, chunk_size=150, chunk_overlap=20)
        indexed = store.add_chunks(chunks)

        assert indexed == len(chunks)
        assert store.count() == len(chunks)

        results = store.search("Tell me about LangGraph stateful orchestration", top_k=2)
        assert len(results) > 0
        assert "LangGraph" in results[0].content
        assert results[0].score > 0.0

    def test_citations_generation(self):
        store = VectorStore()
        doc = ingest_file("cloud_guide.txt", b"AWS p4de GPU instances provide 80GB of high-speed VRAM.")
        chunks = chunk_document(doc)
        store.add_chunks(chunks)

        results = store.search("AWS GPU VRAM", top_k=1)
        citations = create_citations_from_search_results(results)

        assert len(citations) == 1
        assert citations[0].source_name == "cloud_guide.txt"
        assert "80GB" in citations[0].snippet

        markdown_block = format_citations_markdown(citations)
        assert "cloud_guide.txt" in markdown_block
