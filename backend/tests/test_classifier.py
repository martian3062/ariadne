"""
Smoke tests for the intent classifier.
Run: uv run pytest tests/ -v
"""
import pytest
from unittest.mock import AsyncMock, patch
from app.agents.classifier import classify_intent, EMERGENCY_KEYWORDS


def test_emergency_keywords_match():
    assert EMERGENCY_KEYWORDS.search("accident near MG road")
    assert EMERGENCY_KEYWORDS.search("bleeding stopped, what now")
    assert EMERGENCY_KEYWORDS.search("unconscious man on road")
    assert EMERGENCY_KEYWORDS.search("दुर्घटना हुई है")


def test_emergency_keywords_no_false_positive():
    assert not EMERGENCY_KEYWORDS.search("what is the fine for no helmet")
    assert not EMERGENCY_KEYWORDS.search("PUC certificate expired")


@pytest.mark.asyncio
async def test_classify_deterministic_emergency():
    with patch("app.agents.classifier._run_llm_classifier", new_callable=AsyncMock) as mock_llm:
        from app.models.conversation import ClassificationResult
        mock_llm.return_value = ClassificationResult(
            mode="emergency", urgency="critical", confidence=0.99
        )
        result = await classify_intent("accident near electronic city, bleeding")
    assert result.mode == "emergency"
    assert result.deterministic_emergency is True
