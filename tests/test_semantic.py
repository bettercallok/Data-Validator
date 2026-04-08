"""Tests for Phase 3 — Semantic Analyzer."""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from compiler.parser import parse
from compiler.semantic import analyze, SemanticError, SymbolTable


class TestSymbolTable:
    def test_define_and_lookup(self):
        st = SymbolTable()
        st.define("age", "Integer")
        assert st.lookup("age") is not None
        assert st.lookup("age")["type"] == "Integer"

    def test_duplicate_raises(self):
        st = SymbolTable()
        st.define("x", "String")
        try:
            st.define("x", "Integer")
            assert False, "Should have raised"
        except SemanticError:
            pass

    def test_scoping(self):
        st = SymbolTable()
        st.define("a", "String")
        st.enter_scope()
        st.define("b", "Integer")
        assert st.lookup("a") is not None  # visible from inner
        assert st.lookup("b") is not None
        st.exit_scope()
        assert st.lookup("b") is None  # no longer visible


class TestSemanticChecks:
    def _ir(self, src):
        ast, perr = parse(src)
        assert ast is not None, f"Parse failed: {perr}"
        return analyze(ast)

    def test_valid_schema(self):
        ir, errors = self._ir("define S { name: String, required }")
        assert errors == []
        assert ir["schema_name"] == "S"
        assert ir["fields"][0]["type"] == "string"

    def test_duplicate_field(self):
        # Two fields with the same name within a schema
        ir, errors = self._ir("define S { a: String, a: Integer }")
        assert ir is None
        assert any("Duplicate" in e for e in errors)

    def test_range_on_string_rejected(self):
        ir, errors = self._ir("define S { name: String, Range(1, 10) }")
        assert ir is None
        assert any("range" in e.lower() and "String" in e for e in errors)

    def test_pattern_on_integer_rejected(self):
        ir, errors = self._ir('define S { age: Integer, Pattern("x") }')
        assert ir is None
        assert any("pattern" in e.lower() and "Integer" in e for e in errors)

    def test_enum_on_float_rejected(self):
        ir, errors = self._ir('define S { v: Float, Enum("a") }')
        assert ir is None
        assert any("enum" in e.lower() and "Float" in e for e in errors)

    def test_range_min_gt_max(self):
        ir, errors = self._ir("define S { x: Integer, Range(100, 1) }")
        assert ir is None
        assert any("min" in e.lower() for e in errors)

    def test_ir_structure(self):
        ir, errors = self._ir(
            'define P { sku: String, Pattern("^X$"), required, price: Float, Range(0.01, 100.0) }'
        )
        assert errors == []
        assert ir["schema_name"] == "P"
        assert len(ir["fields"]) == 2
        sku = ir["fields"][0]
        assert sku["name"] == "sku"
        assert sku["type"] == "string"
        kinds = [v["kind"] for v in sku["validators"]]
        assert "pattern" in kinds
        assert "required" in kinds
