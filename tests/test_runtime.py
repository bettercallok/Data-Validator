"""Tests for Phase 5 — Runtime (Validators + Smart Suggestions)."""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from runtime.validators import BaseValidator, ValidationError
from runtime.smart_suggestions import SmartSuggest


# ────────────────────────────────────────────────────────────────
# BaseValidator checks
# ────────────────────────────────────────────────────────────────

class TestBaseValidator:
    def test_check_required_missing(self):
        result = BaseValidator.check_required(None)
        assert result is not None
        assert result[0] is False

    def test_check_required_empty(self):
        result = BaseValidator.check_required("")
        assert result is not None
        assert result[0] is False

    def test_check_required_present(self):
        assert BaseValidator.check_required("hello") is None

    def test_check_optional_always_none(self):
        assert BaseValidator.check_optional(None) is None
        assert BaseValidator.check_optional("x") is None

    def test_check_range_valid(self):
        assert BaseValidator.check_range(50, 1, 100) is None

    def test_check_range_below(self):
        result = BaseValidator.check_range(0, 1, 100)
        assert result[0] is False

    def test_check_range_above(self):
        result = BaseValidator.check_range(101, 1, 100)
        assert result[0] is False

    def test_check_pattern_match(self):
        assert BaseValidator.check_pattern("abc", "^[a-z]+$") is None

    def test_check_pattern_no_match(self):
        result = BaseValidator.check_pattern("ABC", "^[a-z]+$")
        assert result[0] is False

    def test_check_enum_valid(self):
        assert BaseValidator.check_enum("a", ["a", "b"]) is None

    def test_check_enum_invalid(self):
        result = BaseValidator.check_enum("c", ["a", "b"])
        assert result[0] is False


# ────────────────────────────────────────────────────────────────
# Smart Suggestions
# ────────────────────────────────────────────────────────────────

class TestSmartSuggest:
    def test_range_clamp_low(self):
        meta = {"range": {"min": 18, "max": 100}}
        assert SmartSuggest.get_fix(5, meta) == 18

    def test_range_clamp_high(self):
        meta = {"range": {"min": 18, "max": 100}}
        assert SmartSuggest.get_fix(200, meta) == 100

    def test_range_valid_no_suggestion(self):
        meta = {"range": {"min": 18, "max": 100}}
        assert SmartSuggest.get_fix(50, meta) is None

    def test_enum_fuzzy_match(self):
        meta = {"enum": ["admin", "editor", "viewer"]}
        assert SmartSuggest.get_fix("edtor", meta) == "editor"

    def test_enum_no_match(self):
        meta = {"enum": ["admin", "editor", "viewer"]}
        assert SmartSuggest.get_fix("zzzzzzz", meta) is None

    def test_regex_case_fix(self):
        meta = {"pattern": "^[a-z]+$"}
        assert SmartSuggest.get_fix("HELLO", meta) == "hello"

    def test_regex_trim_fix(self):
        meta = {"pattern": r"^\S+$"}
        assert SmartSuggest.get_fix("  hello  ", meta) == "hello"


# ────────────────────────────────────────────────────────────────
# ValidationError
# ────────────────────────────────────────────────────────────────

class TestValidationError:
    def test_pretty_with_suggestion(self):
        e = ValidationError("age", 200, "out of range", 100)
        text = e.pretty()
        assert "age" in text
        assert "200" in text
        assert "100" in text

    def test_to_dict(self):
        e = ValidationError("x", 1, "msg", 2)
        d = e.to_dict()
        assert d["field"] == "x"
        assert d["suggestion"] == 2
