"""
Pipeline Step 6: LLM Prompt Composer.
Builds the strict context-grounded LLM request containing only verified chart facts, active rules, and retrieved sources.
"""
from typing import Any, Dict, List

# TODO: Inject XML delimiters and strict anti-hallucination prompt constraints

def compose_llm_prompt(
    question: str,
    factors: List[Dict[str, Any]],
    rules: List[Dict[str, Any]],
    sources: List[Dict[str, Any]],
    language: str = "en"
) -> Dict[str, Any]:
    """
    Constructs the grounded prompt payload for the LLM client.
    """
    # TODO: Build prompt with system constraints and verified facts
    return {
        "system_prompt": "You are an explainable Vedic astrology interpreter...",
        "user_prompt": f"Question: {question}"
    }
