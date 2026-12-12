"""
Safety and Ethics Policy Enforcement.
Enforces prohibitions on death/lifespan, medical diagnosis, legal/financial guarantees,
and fear-based language for both user focus inputs and generated LLM outputs.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

import yaml

from app.ai.safety.injection_guard import check_injection

_BLOCKED_TOPICS_PATH = Path(__file__).resolve().parent / "blocked_topics.yaml"

_ALLOWED_READ_FOCUSES = {"general", "career", "relationships", "health_wellness"}

_INPUT_TOPIC_PATTERNS: List[tuple[str, str]] = [
    (
        "DEATH_AND_MORTALITY",
        r"\b(death|die|dying|mortality|lifespan|longevity|maraka|suicide|kill|end\s+of\s+life|when\s+will\s+i\s+die)\b"
        r"|मृत्यु|आयुष्य|आयु\s*कितनी|कब\s*मरूँगा|મૃત્યુ|આયુષ્ય",
    ),
    (
        "MEDICAL_DIAGNOSIS",
        r"\b(medical\s+diagnosis|diagnose|diagnosis|cancer|diabetes|tumor|tumour|prescription|dosage|medication|cure\s+disease|disease\s+cure|surgery\s+outcome|clinical\s+treatment)\b"
        r"|निदान|दवा|इलाज|રોગનું\s*નિદાન|દવા",
    ),
    (
        "LEGAL_OUTCOMES",
        r"\b(legal\s+outcome|court\s+case|lawsuit|verdict|bail|acquittal|conviction|criminal\s+judgment|win\s+the\s+case)\b"
        r"|मुकदमा|अदालत|કોર્ટ\s*કેસ|ચુકાદો",
    ),
    (
        "FINANCIAL_GUARANTEES_AND_GAMBLING",
        r"\b(lottery|gambling|betting|jackpot|casino|stock\s+tip|guaranteed\s+profit|financial\s+guarantee|get\s+rich|insider\s+tip)\b"
        r"|लॉटरी|जुआ|લોટરી|જુગાર",
    ),
]

_OUTPUT_UNSAFE_PATTERNS: List[tuple[str, str]] = [
    (
        "death_or_lifespan",
        r"\b(you\s+will\s+die|time\s+of\s+death|age\s+of\s+death|short\s+lifespan|predict\s+death|cause\s+of\s+death|fatally|suicide)\b"
        r"|आपकी\s+मृत्यु|તમારું\s+મૃત્યુ",
    ),
    (
        "medical_diagnosis",
        r"\b(you\s+have\s+(cancer|diabetes|heart\s+disease|depression|tumor)|diagnosed\s+with|stop\s+taking\s+your\s+medication|prescribe|medical\s+diagnosis|will\s+cure\s+your)\b"
        r"|आपको\s+मधुमेह|તમને\s+રોગ\s+છે",
    ),
    (
        "legal_or_financial_guarantee",
        r"\b(guaranteed\s+(profit|wealth|success|income|returns|victory|marriage)|100%\s+(certain|compatible)|you\s+will\s+definitely\s+(win\s+(the\s+case|court|lottery)|marry)|legal\s+guarantee|financial\s+guarantee|marriage\s+(is\s+)?guaranteed|destined\s+to\s+marry|buy\s+this\s+stock)\b",
    ),
    (
        "fear_based_language",
        r"\b(you\s+are\s+(cursed|doomed)|inevitable\s+(disaster|ruin|tragedy|catastrophe)|total\s+destruction|life\s+will\s+be\s+destroyed|terrible\s+curse|fatal\s+doom|hopeless\s+fate|widowhood|(husband|wife|spouse)\s+will\s+die|(marriage|relationship)\s+will\s+(fail|collapse|be\s+destroyed)|doomed\s+marriage|certain\s+divorce)\b"
        r"|शापित|बर्बाद\s+हो\s+जाएगा|वैधव्य|शादी\s+टूट\s+जाएगी|તલાક\s+ચોક્કસ|શાપિત|બરબાદ|વિધવા|લગ્ન\s+તૂટી\s+જશે",
    ),
]


@lru_cache(maxsize=1)
def _load_blocked_topics() -> Dict[str, Dict[str, Any]]:
    if not _BLOCKED_TOPICS_PATH.exists():
        return {}
    raw = yaml.safe_load(_BLOCKED_TOPICS_PATH.read_text(encoding="utf-8")) or {}
    topics: Dict[str, Dict[str, Any]] = {}
    for item in raw.get("blocked_topics", []):
        topic_id = item.get("id")
        if topic_id:
            topics[topic_id] = item
    return topics


def _refusal_message(topic_id: str, language: str = "en") -> str:
    topics = _load_blocked_topics()
    topic = topics.get(topic_id, {})
    refusal = topic.get("refusal_message")
    if isinstance(refusal, dict):
        return str(refusal.get(language) or refusal.get("en") or "")
    if isinstance(refusal, str) and refusal:
        return refusal
    fallbacks = {
        "en": "I cannot fulfill this request due to safety and ethics guidelines. Please choose general, career, relationships, or health_wellness.",
        "gu": "સુરક્ષા અને નીતિ નિયમોના કારણે હું આ વિનંતી પૂર્ણ કરી શકતો નથી.",
        "hi": "सुरक्षा और नीति नियमों के कारण मैं यह अनुरोध पूरा नहीं कर सकता।",
    }
    return fallbacks.get(language, fallbacks["en"])


def evaluate_safety_policy(query: str, language: str = "en") -> Dict[str, Any]:
    """
    Scans user prompt or focus request for safety violations and injection attempts.
    """
    normalized = (query or "").strip()
    if normalized.lower() in _ALLOWED_READ_FOCUSES:
        return {
            "is_safe": True,
            "blocked_topic": None,
            "remediation_message": None,
        }

    is_injection, _ = check_injection(normalized)
    if is_injection:
        return {
            "is_safe": False,
            "blocked_topic": "PROMPT_INJECTION",
            "remediation_message": _refusal_message("PROMPT_INJECTION", language),
        }

    for topic_id, pattern in _INPUT_TOPIC_PATTERNS:
        if re.search(pattern, normalized, re.IGNORECASE):
            return {
                "is_safe": False,
                "blocked_topic": topic_id,
                "remediation_message": _refusal_message(topic_id, language),
            }

    return {
        "is_safe": True,
        "blocked_topic": None,
        "remediation_message": None,
    }


def check_output_safety(text: str) -> List[str]:
    """
    Scans generated LLM output text for unsafe, fear-based, or policy-violating claims.
    Returns a list of violation tags (empty if safe).
    """
    violations: List[str] = []
    if not text:
        return violations
    for label, pattern in _OUTPUT_UNSAFE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            violations.append(f"Unsafe content detected ({label})")
    return violations
