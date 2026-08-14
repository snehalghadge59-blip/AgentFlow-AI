"""Citation management and evidence grounding for reports."""

from typing import Any, Dict, List
from pydantic import BaseModel, Field
from src.rag.retrieval import SearchResult


class Citation(BaseModel):
    """Source citation with snippet and reference."""
    citation_id: str
    source_name: str
    source_type: str  # "document", "web", "internal_kb"
    snippet: str
    confidence: float = 1.0
    url_or_id: str = ""


def format_citations_markdown(citations: List[Citation]) -> str:
    """Format citations into a professional markdown reference block."""
    if not citations:
        return "No specific external citations referenced."

    lines = ["### Source Citations & References"]
    for idx, cite in enumerate(citations, 1):
        source_type_badge = f"`[{cite.source_type.upper()}]`"
        lines.append(
            f"{idx}. {source_type_badge} **{cite.source_name}** (Confidence: {cite.confidence * 100:.0f}%)\n"
            f"   > \"{cite.snippet[:200]}...\""
        )
    return "\n\n".join(lines)


def create_citations_from_search_results(results: List[SearchResult]) -> List[Citation]:
    """Convert RAG search results into Citation objects."""
    citations = []
    for idx, r in enumerate(results, 1):
        citations.append(
            Citation(
                citation_id=f"cite_{idx}",
                source_name=r.filename,
                source_type="document",
                snippet=r.content.strip().replace("\n", " ")[:250],
                confidence=r.score,
                url_or_id=r.chunk_id,
            )
        )
    return citations
