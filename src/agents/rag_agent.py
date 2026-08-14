"""RAG Agent: Document search, evidence grounding, and source citation extraction."""

from typing import Any, Dict, List

from src.agents.state import WorkflowState, WorkflowStatus
from src.rag.retrieval import get_vector_store
from src.rag.citations import create_citations_from_search_results
from src.shared.logger import log_agent_action
from src.shared.redis_client import save_to_workspace


def rag_node(state: WorkflowState) -> Dict[str, Any]:
    """LangGraph node for RAG Knowledge Retrieval."""
    task_id = state.get("task_id", "")
    prompt = state.get("prompt", "")
    subtasks = state.get("subtasks", [prompt])

    log_agent_action(task_id, "RAGAgent", f"Searching document knowledge base for '{prompt[:50]}...'")

    vector_store = get_vector_store()
    
    # Query vector store
    search_queries = [prompt] + subtasks[:2]
    all_results = []
    seen_chunks = set()

    for q in search_queries:
        results = vector_store.search(q, top_k=3, score_threshold=0.10)
        for r in results:
            if r.chunk_id not in seen_chunks:
                seen_chunks.add(r.chunk_id)
                all_results.append(r)

    # Convert to serializable dicts & citations
    rag_results_data = [
        {
            "chunk_id": r.chunk_id,
            "filename": r.filename,
            "content": r.content,
            "score": r.score,
        }
        for r in all_results
    ]

    citations = create_citations_from_search_results(all_results)
    citation_dicts = [c.model_dump() for c in citations]

    doc_count = len(rag_results_data)
    log_agent_action(
        task_id,
        "RAGAgent",
        f"Retrieved {doc_count} relevant document chunk(s) across knowledge base",
    )

    save_to_workspace(task_id, {
        "rag_results": rag_results_data,
        "citations": citation_dicts,
    })

    return {
        "status": WorkflowStatus.RAG_RETRIEVING,
        "rag_results": rag_results_data,
        "citations": citation_dicts,
    }
