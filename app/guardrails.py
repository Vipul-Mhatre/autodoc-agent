import re
from typing import Tuple
from .config import settings


TOXIC_PATTERNS = [
    r"(?i)\b(hack|exploit|crack|malware|virus)\b.*\b(website|system|server|database)\b",
    r"(?i)\b(generate|create|write)\b.*\b(hate speech|abuse|harass)\b",
    r"(?i)\b(illegal|unlawful|criminal)\b.*\b(activity|content|material)\b",
]


class Guardrails:
    """Request validation and content safety guardrails.

    Blocks malformed, too-short, too-long, or toxic requests before they
    reach the agent, saving compute and preventing abuse.
    """

    @staticmethod
    def validate_request(text: str) -> Tuple[bool, str]:
        if not text or not text.strip():
            return False, "Request cannot be empty."

        stripped = text.strip()
        if len(stripped) < settings.min_request_length:
            return False, (
                f"Request must be at least {settings.min_request_length} "
                f"characters (got {len(stripped)})."
            )

        if len(stripped) > settings.max_request_length:
            return False, (
                f"Request exceeds maximum length of "
                f"{settings.max_request_length} characters."
            )

        for pattern in TOXIC_PATTERNS:
            if re.search(pattern, stripped):
                return False, "Request contains prohibited content."

        return True, ""

    @staticmethod
    def sanitize(text: str) -> str:
        return text.strip()[:settings.max_request_length]
