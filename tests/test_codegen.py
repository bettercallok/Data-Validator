"""Tests for Phase 4 — Code Generator."""

import os, sys, tempfile, ast as pyast
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from compiler.codegen import CodeGenerator


_SAMPLE_IR = {
    "schema_name": "TestSchema",
    "fields": [
        {
            "name": "age",
            "type": "integer",
            "validators": [
                {"kind": "range", "min": 1, "max": 100},
                {"kind": "required"},
            ],
        },
        {
            "name": "name",
            "type": "string",
            "validators": [
                {"kind": "required"},
            ],
        },
    ],
}


class TestCodeGenerator:
    def test_generates_valid_python(self):
        gen = CodeGenerator()
        code = gen.generate(_SAMPLE_IR)
        # Should be parseable Python
        pyast.parse(code)

    def test_class_name_in_output(self):
        gen = CodeGenerator()
        code = gen.generate(_SAMPLE_IR)
        assert "class TestSchemaValidator" in code

    def test_validate_method_present(self):
        gen = CodeGenerator()
        code = gen.generate(_SAMPLE_IR)
        assert "def validate(self, data" in code

    def test_writes_to_file(self):
        gen = CodeGenerator()
        with tempfile.NamedTemporaryFile(suffix=".py", delete=False) as f:
            path = f.name
        try:
            gen.generate_to_file(_SAMPLE_IR, path)
            with open(path) as fh:
                content = fh.read()
            assert "TestSchemaValidator" in content
        finally:
            os.unlink(path)

    def test_field_rules_present(self):
        gen = CodeGenerator()
        code = gen.generate(_SAMPLE_IR)
        assert '"age"' in code
        assert '"name"' in code
        assert "check_range" in code
        assert "check_required" in code
