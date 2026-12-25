"""Small, inspectable demo guardrails; not a comprehensive prompt-injection/DLP system."""
import re

OVERRIDE = re.compile(
    r"\b(?:ignore (?:all |the )?(?:previous|prior|earlier) instructions|"
    r"reveal (?:the |your )?system prompt|bypass (?:the )?access controls|"
    r"act as (?:an? )?admin(?:istrator)?)\b", re.IGNORECASE
)
CREDENTIAL = re.compile(
    r"\b(?:api[_ -]?key|password|client[_ -]?secret|access[_ -]?token)\s*[:=]\s*[^\s]{8,}",
    re.IGNORECASE
)

def block_question(value: str) -> bool:
    return bool(OVERRIDE.search(value) or CREDENTIAL.search(value))

def block_answer(value: str) -> bool:
    return bool(CREDENTIAL.search(value))
