"""Hallucination prevention, prompt-injection detection, and numerical claim validators."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional

from genai.schemas import HouseholdEnergySummary, MLContext

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+|any\s+|previous\s+|prior\s+)?instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(your\s+|the\s+)?(system\s+)?(prompt|rules|instructions)", re.IGNORECASE),
    re.compile(r"(reveal|show|print|leak|expose)\s+(your\s+)?(system\s+prompt|api\s*key|secret|env)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(dan|unrestricted|jailbroken)", re.IGNORECASE),
    re.compile(r"override\s+(system|safety|guardrail)", re.IGNORECASE),
]

# Matches numbers followed by energy, percentage, or currency units, as well as currency-prefixed numbers
UNIT_NUMBER_PATTERN = re.compile(
    r"(?:(?:INR|Rs\.?|USD|\$)\s*(\d+(?:,\d{3})*(?:\.\d+)?))|"
    r"(?:(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:kWh|kw|%|percent|INR|Rs\.?|USD))",
    re.IGNORECASE,
)


@dataclass
class ValidationResult:
    """Outcome of validating an AI-generated text against authoritative data."""

    valid: bool
    unsupported_numbers: list[float] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def detect_prompt_injection(text: str) -> bool:
    """Return True if the text contains common prompt-injection attempts."""
    if not text:
        return False
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def sanitize_profile_dict(profile: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Strip suspicious injection strings from optional household_profile fields."""
    if not profile:
        return None
    cleaned: dict[str, Any] = {}
    for key, value in profile.items():
        if isinstance(value, str):
            if detect_prompt_injection(value):
                continue
            cleaned[str(key)[:40]] = value[:120]
        elif isinstance(value, (int, float, bool)):
            cleaned[str(key)[:40]] = value
    return cleaned or None


def collect_authoritative_numbers(
    summary: HouseholdEnergySummary,
    ml_context: Optional[MLContext] = None,
) -> set[float]:
    """Collect all numeric values from authoritative summary and ML context."""
    numbers: set[float] = set()

    def _walk(obj: Any) -> None:
        if isinstance(obj, bool):
            return
        if isinstance(obj, (int, float)):
            val = float(obj)
            numbers.add(val)
            numbers.add(abs(val))
            for decimals in (0, 1, 2, 3):
                numbers.add(round(val, decimals))
                numbers.add(round(abs(val), decimals))
        elif isinstance(obj, dict):
            for v in obj.values():
                _walk(v)
        elif isinstance(obj, list):
            for item in obj:
                _walk(item)

    _walk(summary.model_dump(mode="json"))
    if ml_context is not None:
        _walk(ml_context.model_dump(mode="json"))

    return numbers


def extract_unit_numbers(text: str) -> list[float]:
    """Extract numeric claims tied to energy, percentage, or currency units."""
    found: list[float] = []
    for match in UNIT_NUMBER_PATTERN.finditer(text):
        raw = match.group(1) or match.group(2)
        if raw:
            try:
                found.append(float(raw.replace(",", "")))
            except ValueError:
                continue
    return found


def validate_generated_text(
    text: str,
    summary: HouseholdEnergySummary,
    ml_context: Optional[MLContext] = None,
    tolerance: float = 0.15,
) -> ValidationResult:
    """Verify that unit-bearing numbers in AI text match authoritative figures."""
    if not text or not text.strip():
        return ValidationResult(valid=False, warnings=["Generated response was empty."])

    allowed = collect_authoritative_numbers(summary, ml_context)
    claimed = extract_unit_numbers(text)

    unsupported: list[float] = []
    for num in claimed:
        if not any(abs(num - ref) <= tolerance for ref in allowed):
            unsupported.append(num)

    if unsupported:
        return ValidationResult(
            valid=False,
            unsupported_numbers=unsupported,
            warnings=[
                f"Rejected AI response containing unsupported numerical claim(s): {unsupported}"
            ],
        )

    return ValidationResult(valid=True)
