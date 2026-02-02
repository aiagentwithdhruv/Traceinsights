import re
from typing import Any, Dict


EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+?\d[\d\s\-]{7,}\d")
SECRET_RE = re.compile(r"(api[_-]?key|token|secret|password)\s*[:=]\s*[^,\s]+", re.I)


def _redact_string(value: str, max_len: int = 500) -> str:
    redacted = EMAIL_RE.sub("[redacted_email]", value)
    redacted = PHONE_RE.sub("[redacted_phone]", redacted)
    redacted = SECRET_RE.sub("[redacted_secret]", redacted)
    if len(redacted) > max_len:
        return redacted[:max_len] + "...[truncated]"
    return redacted


def redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return _redact_string(value)
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, dict):
        return {key: redact_value(val) for key, val in value.items()}
    return value


def redact_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    return redact_value(payload)
