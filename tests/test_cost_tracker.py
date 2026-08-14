"""Tests for token usage and LLM cost tracking engine."""

import pytest
from langchain_core.messages import AIMessage
from src.shared.cost_tracker import (
    calculate_llm_cost,
    extract_token_usage_from_response,
    MODEL_PRICING,
)


class TestCostTracker:
    """Test token tracking and official pricing calculation."""

    def test_openai_cost_calculation(self):
        # gpt-4o-mini: $0.15 / 1M input, $0.60 / 1M output
        prompt_tokens = 10_000
        completion_tokens = 2_000
        cost = calculate_llm_cost("gpt-4o-mini", prompt_tokens, completion_tokens)

        expected = (10_000 * 0.15 / 1_000_000) + (2_000 * 0.60 / 1_000_000)
        assert cost == pytest.approx(expected, rel=1e-5)

    def test_groq_cost_calculation(self):
        # llama-3.3-70b-versatile: $0.59 / 1M input, $0.79 / 1M output
        prompt_tokens = 50_000
        completion_tokens = 10_000
        cost = calculate_llm_cost("llama-3.3-70b-versatile", prompt_tokens, completion_tokens)

        expected = (50_000 * 0.59 / 1_000_000) + (10_000 * 0.79 / 1_000_000)
        assert cost == pytest.approx(expected, rel=1e-5)

    def test_token_extraction_from_response_metadata(self):
        msg = AIMessage(
            content="Test response content",
            response_metadata={"token_usage": {"prompt_tokens": 125, "completion_tokens": 40, "total_tokens": 165}}
        )
        p, c, t = extract_token_usage_from_response(msg, "gpt-4o-mini")

        assert p == 125
        assert c == 40
        assert t == 165

    def test_token_extraction_fallback(self):
        msg = AIMessage(content="This is a four word sentence.")
        p, c, t = extract_token_usage_from_response(msg, "unknown-model")

        assert t > 0
        assert c > 0
