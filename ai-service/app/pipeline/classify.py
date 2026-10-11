"""
Pipeline Step 1: Question Classifier.
Extracts query intent (career, marriage, finance, health, spiritual), focus topics, and relevant time windows.
"""
from typing import Dict, Any

# TODO: Implement fast LLM or regex-based query classification

def classify_question(question: str) -> Dict[str, Any]:
    """
    Classifies intent, primary astrological topic, and requested time window.
    """
    # TODO: Add few-shot classifier prompt
    return {
        "intent": "general_inquiry",
        "topic": "career",
        "time_window": "current_year",
        "entities": []
    }
