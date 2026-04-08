"""Tests for Phase 2 — Syntax Analyzer (Parser)."""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from compiler.parser import parse


class TestBasicParsing:
    def test_minimal_schema(self):
        src = "define Foo { a: Integer }"
        ast, errors = parse(src)
        assert ast is not None
        assert ast["name"] == "Foo"
        assert len(ast["fields"]) == 1
        assert ast["fields"][0]["name"] == "a"
        assert ast["fields"][0]["data_type"] == "Integer"

    def test_multiple_fields(self):
        src = "define Bar { x: String, y: Float }"
        ast, errors = parse(src)
        assert ast is not None
        assert len(ast["fields"]) == 2
        assert ast["fields"][0]["name"] == "x"
        assert ast["fields"][1]["name"] == "y"

    def test_all_types(self):
        src = "define T { a: String, b: Integer, c: Float, d: Boolean }"
        ast, _ = parse(src)
        assert ast is not None
        types = [f["data_type"] for f in ast["fields"]]
        assert types == ["String", "Integer", "Float", "Boolean"]


class TestConstraints:
    def test_required_optional(self):
        src = "define S { a: String, required, b: Integer, optional }"
        ast, _ = parse(src)
        assert ast is not None
        assert ast["fields"][0]["constraints"] == [{"kind": "required"}]
        assert ast["fields"][1]["constraints"] == [{"kind": "optional"}]

    def test_range(self):
        src = "define S { age: Integer, Range(1, 100) }"
        ast, _ = parse(src)
        con = ast["fields"][0]["constraints"][0]
        assert con == {"kind": "range", "min": 1, "max": 100}

    def test_pattern(self):
        src = 'define S { email: String, Pattern("^.+@.+$") }'
        ast, _ = parse(src)
        con = ast["fields"][0]["constraints"][0]
        assert con["kind"] == "pattern"
        assert con["value"] == "^.+@.+$"

    def test_enum(self):
        src = 'define S { role: String, Enum("a", "b", "c") }'
        ast, _ = parse(src)
        con = ast["fields"][0]["constraints"][0]
        assert con == {"kind": "enum", "values": ["a", "b", "c"]}

    def test_multiple_constraints(self):
        src = "define S { age: Integer, Range(0, 200), required }"
        ast, _ = parse(src)
        kinds = [c["kind"] for c in ast["fields"][0]["constraints"]]
        assert kinds == ["range", "required"]


class TestErrorRecovery:
    def test_missing_colon_recovery(self):
        src = "define S { age Integer }"
        ast, errors = parse(src)
        assert ast is not None
        assert any("Missing ':'" in e for e in errors)
        assert ast["fields"][0]["name"] == "age"
        assert ast["fields"][0]["data_type"] == "Integer"

    def test_empty_schema(self):
        src = "define Empty { }"
        ast, errors = parse(src)
        assert ast is not None
        assert ast["fields"] == []


class TestComplexSchemas:
    def test_multi_field_with_constraints(self):
        src = '''define User {
            username: String, required,
            age: Integer, Range(1, 150), required,
            active: Boolean, optional
        }'''
        ast, errors = parse(src)
        assert ast is not None
        assert len(ast["fields"]) == 3
        assert ast["fields"][0]["name"] == "username"
        assert ast["fields"][1]["constraints"][0]["kind"] == "range"
        assert ast["fields"][2]["constraints"][0]["kind"] == "optional"
