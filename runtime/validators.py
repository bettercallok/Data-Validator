"""
Runtime — Base Validator & ValidationError

Provides the base class and data structures imported by every
generated validator script.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


# ────────────────────────────────────────────────────────────────
# ValidationError
# ────────────────────────────────────────────────────────────────

@dataclass
class ValidationError:
    """Represents a single validation failure with an optional smart suggestion."""

    field: str
    value: object
    message: str
    suggestion: object = None

    def pretty(self) -> str:
        base = f"  • {self.field}: {self.message} (got {self.value!r})"
        if self.suggestion is not None:
            base += f"\n    💡 Suggestion: {self.suggestion!r}"
        return base

    def to_dict(self) -> dict:
        return {
            "field": self.field,
            "value": self.value,
            "message": self.message,
            "suggestion": self.suggestion,
        }


# ────────────────────────────────────────────────────────────────
# BaseValidator
# ────────────────────────────────────────────────────────────────

class BaseValidator:
    """
    Common validation helpers inherited by every generated validator.

    Each ``check_*`` method returns ``None`` when the check is not
    applicable (e.g. ``check_optional`` on a present value), or a
    tuple ``(is_valid: bool, message: str)``.
    """

    # ── Required / Optional ──────────────────────────────────

    @staticmethod
    def check_required(value):
        if value is None or value == "":
            return (False, "Field is required but missing or empty.")
        return None  # passed

    @staticmethod
    def check_optional(value):
        # Optional fields always pass — they simply allow absence.
        return None

    # ── Range ────────────────────────────────────────────────

    @staticmethod
    def check_range(value, min_val, max_val):
        if value is None:
            return None  # handled by required/optional
        if not isinstance(value, (int, float)):
            return (False, f"Expected numeric value, got {type(value).__name__}.")
        if value < min_val or value > max_val:
            return (False, f"Value {value} is out of range [{min_val}, {max_val}].")
        return None

    # ── Pattern ──────────────────────────────────────────────

    @staticmethod
    def check_pattern(value, pattern: str):
        if value is None:
            return None
        if not isinstance(value, str):
            return (False, f"Expected string for pattern check, got {type(value).__name__}.")
        if not re.search(pattern, value):
            return (False, f"Value '{value}' does not match pattern '{pattern}'.")
        return None

    # ── Enum ─────────────────────────────────────────────────

    @staticmethod
    def check_enum(value, allowed: list[str]):
        if value is None:
            return None
        if value not in allowed:
            return (False, f"Value '{value}' is not one of {allowed}.")
        return None
