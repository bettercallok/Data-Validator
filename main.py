#!/usr/bin/env python3
"""
Data Validator — CLI Entry Point

Sub-commands
------------
  compile   Compile a .schema file → Python validator
  validate  Run a generated validator against JSON data
"""

import argparse
import json
import os
import sys
import importlib.util

# Ensure the project root is on the import path
sys.path.insert(0, os.path.dirname(__file__))

from compiler.lexer import tokenize
from compiler.parser import parse
from compiler.semantic import analyze
from compiler.codegen import CodeGenerator


# ────────────────────────────────────────────────────────────────
# Compile
# ────────────────────────────────────────────────────────────────

def cmd_compile(args):
    schema_path = args.schema
    if not os.path.isfile(schema_path):
        print(f"Error: file not found: {schema_path}")
        sys.exit(1)

    with open(schema_path) as fh:
        source = fh.read()

    # ── Phase 1: Lex ─────────────────────────────────────────
    listing_path = None
    if args.listing:
        listing_path = os.path.splitext(schema_path)[0] + ".lst"

    tokens, lex_errors, listing_path = tokenize(source, listing_path)

    if lex_errors:
        print("⚠  Lexical errors:")
        for lineno, msg in lex_errors:
            print(f"   Line {lineno}: {msg}")

    if listing_path:
        print(f"📄 Listing file written to {listing_path}")

    # ── Phase 2: Parse ───────────────────────────────────────
    ast, parse_errors = parse(source)

    if parse_errors:
        print("⚠  Syntax issues:")
        for msg in parse_errors:
            print(f"   {msg}")

    if ast is None:
        print("❌ Compilation aborted due to fatal parse errors.")
        sys.exit(1)

    # ── Phase 3: Semantic Analysis ───────────────────────────
    ir, sem_errors = analyze(ast)

    if sem_errors:
        print("❌ Semantic errors:")
        for msg in sem_errors:
            print(f"   {msg}")
        sys.exit(1)

    # ── Phase 4: Code Generation ─────────────────────────────
    output_dir = args.output or "output"
    os.makedirs(output_dir, exist_ok=True)
    out_name = ir["schema_name"] + "Validator.py"
    out_path = os.path.join(output_dir, out_name)

    gen = CodeGenerator()
    gen.generate_to_file(ir, out_path)

    print(f"✅ Generated validator → {out_path}")

    # Optionally dump the IR
    if args.ir:
        ir_path = os.path.join(output_dir, ir["schema_name"] + "_ir.json")
        with open(ir_path, "w") as fh:
            json.dump(ir, fh, indent=2)
        print(f"📦 IR written to {ir_path}")


# ────────────────────────────────────────────────────────────────
# Validate
# ────────────────────────────────────────────────────────────────

def cmd_validate(args):
    validator_path = args.validator
    if not os.path.isfile(validator_path):
        print(f"Error: file not found: {validator_path}")
        sys.exit(1)

    # Dynamically import the generated validator module
    spec = importlib.util.spec_from_file_location("gen_validator", validator_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # Find the validator class (the one ending with "Validator")
    validator_cls = None
    for attr_name in dir(mod):
        obj = getattr(mod, attr_name)
        if (
            isinstance(obj, type)
            and attr_name.endswith("Validator")
            and attr_name != "BaseValidator"
        ):
            validator_cls = obj
            break

    if validator_cls is None:
        print("Error: no *Validator class found in the generated file.")
        sys.exit(1)

    # Parse the data
    try:
        data = json.loads(args.data)
    except json.JSONDecodeError as exc:
        print(f"Error: Invalid JSON data — {exc}")
        sys.exit(1)

    validator = validator_cls()
    errors = validator.validate(data)

    if not errors:
        print("✅  Data is valid!")
    else:
        print("❌  Validation failed:\n")
        for e in errors:
            print(e.pretty())
        # JSON report
        if args.json:
            report = [e.to_dict() for e in errors]
            print("\n" + json.dumps(report, indent=2))

    sys.exit(0 if not errors else 1)


# ────────────────────────────────────────────────────────────────
# Argument parser
# ────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        prog="data-validator",
        description="Schema DSL Compiler & Validator with Smart Suggestions",
    )
    sub = ap.add_subparsers(dest="command", required=True)

    # compile
    cp = sub.add_parser("compile", help="Compile a .schema file")
    cp.add_argument("schema", help="Path to the .schema file")
    cp.add_argument("--listing", action="store_true", help="Generate a listing (.lst) file")
    cp.add_argument("--ir", action="store_true", help="Dump the Intermediate Representation as JSON")
    cp.add_argument("--output", "-o", help="Output directory (default: output/)")
    cp.set_defaults(func=cmd_compile)

    # validate
    vp = sub.add_parser("validate", help="Validate JSON data with a generated validator")
    vp.add_argument("validator", help="Path to the generated *Validator.py")
    vp.add_argument("--data", required=True, help="JSON string to validate")
    vp.add_argument("--json", action="store_true", help="Also print the error report as JSON")
    vp.set_defaults(func=cmd_validate)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
