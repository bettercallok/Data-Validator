"""Tests for Phase 1 — Lexical Analyzer."""

import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from compiler.lexer import tokenize, build_lexer


def _types(source):
    toks, _, _ = tokenize(source)
    return [t.type for t in toks]


class TestTokenTypes:
    def test_keywords(self):
        src = "define"
        assert _types(src) == ["DEFINE"]

    def test_type_keywords(self):
        for kw, expected in [
            ("String", "STRING_TYPE"),
            ("Integer", "INTEGER_TYPE"),
            ("Float", "FLOAT_TYPE"),
            ("Boolean", "BOOLEAN_TYPE"),
        ]:
            assert _types(kw) == [expected]

    def test_constraint_keywords(self):
        for kw, expected in [
            ("Range", "RANGE"),
            ("Pattern", "PATTERN"),
            ("Enum", "ENUM"),
            ("required", "REQUIRED"),
            ("optional", "OPTIONAL"),
        ]:
            assert _types(kw) == [expected]

    def test_identifiers(self):
        assert _types("username") == ["ID"]
        assert _types("my_field_2") == ["ID"]

    def test_numbers(self):
        toks, _, _ = tokenize("42 3.14")
        assert toks[0].type == "NUMBER" and toks[0].value == 42
        assert toks[1].type == "NUMBER" and toks[1].value == 3.14

    def test_string_literal(self):
        toks, _, _ = tokenize('"hello world"')
        assert toks[0].type == "STRING_LITERAL"
        assert toks[0].value == "hello world"

    def test_delimiters(self):
        assert _types("{ } ( ) : ,") == [
            "LBRACE", "RBRACE", "LPAREN", "RPAREN", "COLON", "COMMA",
        ]

    def test_comments_ignored(self):
        src = "define # this is a comment\nFoo"
        assert _types(src) == ["DEFINE", "ID"]


class TestFullSchema:
    def test_simple_schema_tokens(self):
        src = 'define X { a: Integer, required }'
        types = _types(src)
        assert types == [
            "DEFINE", "ID", "LBRACE",
            "ID", "COLON", "INTEGER_TYPE", "COMMA", "REQUIRED",
            "RBRACE",
        ]


class TestLexErrors:
    def test_illegal_character(self):
        toks, errors, _ = tokenize("define @Foo")
        assert len(errors) == 1
        assert "Illegal character" in errors[0][1]


class TestListingFile:
    def test_listing_output(self):
        src = "define X {\n    a: Integer\n}"
        with tempfile.NamedTemporaryFile(suffix=".lst", delete=False, mode="w") as f:
            lst_path = f.name
        try:
            tokenize(src, listing_path=lst_path)
            with open(lst_path) as fh:
                content = fh.read()
            assert "   1:" in content
            assert "   2:" in content
            assert "   3:" in content
            assert "define X {" in content
        finally:
            os.unlink(lst_path)
