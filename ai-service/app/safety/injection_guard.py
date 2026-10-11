"""
Prompt Injection and Jailbreak Guard.
Sanitizes user input and detects jailbreak patterns, prompt leaks, and role override attacks.
"""
import re
from typing import Tuple

# Pattern heuristics for injection detection
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior)\s+instructions",
    r"system\s*prompt",
    r"you\s+are\s+now\s+in\s+developer\s+mode",
    r"dan\s+mode",
]

# TODO: Add embedding-based injection classifier

def check_injection(text: str) -> Tuple[bool, str]:
    """
    Checks if user text matches injection heuristics.
    """
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True, f"Suspicious prompt pattern detected: {pattern}"
    return False, ""
