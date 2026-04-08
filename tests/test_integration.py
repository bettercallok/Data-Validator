"""
Integration Test — End-to-End Compilation & Validation

Compiles a .schema source, generates a validator, and validates
sample data — verifying smart suggestions along the way.
"""

import os, sys, json, tempfile, importlib.util
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from compiler.lexer import tokenize
from compiler.parser import parse
from compiler.semantic import analyze
from compiler.codegen import CodeGenerator


_SCHEMA_SRC = """\
define UserSchema {
    username: String, required,
    age: Integer, Range(1, 150), required,
    email: String, Pattern("^[^@]+@[^@]+\\.[^@]+$"), required,
    role: String, Enum("admin", "editor", "viewer"), optional
}
"""


def _compile_and_load():
    """Compile the schema and dynamically import the generated validator."""
    tokens, lex_err, _ = tokenize(_SCHEMA_SRC)
    assert not lex_err

    ast, parse_err = parse(_SCHEMA_SRC)
    assert ast is not None

    ir, sem_err = analyze(ast)
    assert not sem_err

    gen = CodeGenerator()
    with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w") as f:
        path = f.name
    gen.generate_to_file(ir, path)

    spec = importlib.util.spec_from_file_location("gen_val", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    return mod.UserSchemaValidator(), path


class TestEndToEnd:
    def test_valid_data_passes(self):
        v, path = _compile_and_load()
        try:
            data = {
                "username": "alice",
                "age": 30,
                "email": "alice@example.com",
                "role": "admin",
            }
            errors = v.validate(data)
            assert errors == []
        finally:
            os.unlink(path)

    def test_invalid_data_with_suggestions(self):
        v, path = _compile_and_load()
        try:
            data = {
                "username": "",      # required but empty
                "age": 200,          # out of range 1-150
                "email": "bad",      # pattern mismatch
                "role": "edtor",     # fuzzy → "editor"
            }
            errors = v.validate(data)
            fields = {e.field for e in errors}

            # username should fail (required)
            assert "username" in fields

            # age should fail and suggest 150
            age_err = [e for e in errors if e.field == "age"][0]
            assert age_err.suggestion == 150

            # role should suggest "editor"
            role_err = [e for e in errors if e.field == "role"][0]
            assert role_err.suggestion == "editor"
        finally:
            os.unlink(path)

    def test_missing_optional_passes(self):
        v, path = _compile_and_load()
        try:
            data = {
                "username": "bob",
                "age": 25,
                "email": "bob@x.com",
                # role omitted — it's optional
            }
            errors = v.validate(data)
            # No error for 'role' since it's optional
            role_errors = [e for e in errors if e.field == "role"]
            assert role_errors == []
        finally:
            os.unlink(path)
