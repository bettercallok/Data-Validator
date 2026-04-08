"""
Phase 2 — Syntax Analyzer (Parser)

LALR(1) parser built with PLY yacc.  Transforms the token stream into
an Abstract Syntax Tree (AST).  Includes two error-recovery strategies:

  • Phrase-level recovery – handles the common "missing colon" case.
  • Panic-mode recovery  – skips to the next synchronization token.

Grammar Strategy
----------------
Because commas separate both fields AND constraints within a field,
an LALR(1) parser cannot distinguish them with a single token of
lookahead.  We solve this by parsing a flat comma-separated list of
"items" — where each item is either a **field header** (ID COLON type)
or a **constraint**.  A post-parse pass groups constraints under their
preceding field header.  This is a well-known technique for handling
overloaded delimiters in LR grammars.
"""

import ply.yacc as yacc
from compiler.lexer import tokens, build_lexer  # noqa: F401

# ────────────────────────────────────────────────────────────────
# Collected parse errors
# ────────────────────────────────────────────────────────────────
_parse_errors: list[str] = []


def _err(msg: str):
    _parse_errors.append(msg)


# ────────────────────────────────────────────────────────────────
# Grammar Rules
# ────────────────────────────────────────────────────────────────

def p_schema(p):
    """schema : DEFINE ID LBRACE item_list RBRACE"""
    fields = _group_items(p[4])
    p[0] = {
        "type": "schema",
        "name": p[2],
        "fields": fields,
    }


def p_schema_empty(p):
    """schema : DEFINE ID LBRACE RBRACE"""
    p[0] = {
        "type": "schema",
        "name": p[2],
        "fields": [],
    }


# ── Flat item list ───────────────────────────────────────────────

def p_item_list_multi(p):
    """item_list : item COMMA item_list"""
    p[0] = [p[1]] + p[3]


def p_item_list_single(p):
    """item_list : item"""
    p[0] = [p[1]]


# ── Item: either a field header or a constraint ──────────────────

def p_item_field_header(p):
    """item : ID COLON type_def"""
    p[0] = ("field_header", p[1], p[3])


# Phrase-level recovery for missing colon
def p_item_field_header_no_colon(p):
    """item : ID type_def"""
    msg = f"Syntax Warning: Missing ':' after field '{p[1]}' (auto-corrected)."
    _err(msg)
    p[0] = ("field_header", p[1], p[2], True)  # True = recovered


def p_item_required(p):
    """item : REQUIRED"""
    p[0] = ("constraint", {"kind": "required"})


def p_item_optional(p):
    """item : OPTIONAL"""
    p[0] = ("constraint", {"kind": "optional"})


def p_item_range(p):
    """item : RANGE LPAREN NUMBER COMMA NUMBER RPAREN"""
    p[0] = ("constraint", {"kind": "range", "min": p[3], "max": p[5]})


def p_item_pattern(p):
    """item : PATTERN LPAREN STRING_LITERAL RPAREN"""
    p[0] = ("constraint", {"kind": "pattern", "value": p[3]})


def p_item_enum(p):
    """item : ENUM LPAREN enum_values RPAREN"""
    p[0] = ("constraint", {"kind": "enum", "values": p[3]})


def p_enum_values_multi(p):
    """enum_values : STRING_LITERAL COMMA enum_values"""
    p[0] = [p[1]] + p[3]


def p_enum_values_single(p):
    """enum_values : STRING_LITERAL"""
    p[0] = [p[1]]


# ── Type definitions ─────────────────────────────────────────────

def p_type_def(p):
    """type_def : STRING_TYPE
               | INTEGER_TYPE
               | FLOAT_TYPE
               | BOOLEAN_TYPE"""
    p[0] = p[1]


# ── Panic-mode recovery ─────────────────────────────────────────

def p_item_error(p):
    """item : error"""
    msg = "Syntax Error: Malformed item — skipped."
    _err(msg)
    p[0] = None


# ── Catch-all error ─────────────────────────────────────────────

def p_error(p):
    if p:
        msg = f"Syntax Error at line {p.lineno}: Unexpected token '{p.value}'."
        _err(msg)
    else:
        msg = "Syntax Error: Unexpected end of input."
        _err(msg)


# ────────────────────────────────────────────────────────────────
# Post-parse: group flat items into fields
# ────────────────────────────────────────────────────────────────

def _group_items(items: list) -> list[dict]:
    """
    Group a flat list of (field_header, ...) and (constraint, ...)
    tuples into proper field dicts.
    """
    fields: list[dict] = []
    current: dict | None = None

    for item in items:
        if item is None:
            continue

        if item[0] == "field_header":
            # Save previous field
            if current is not None:
                fields.append(current)
            recovered = len(item) > 3 and item[3]
            current = {
                "type": "field",
                "name": item[1],
                "data_type": item[2],
                "constraints": [],
            }
            if recovered:
                current["__recovered"] = True

        elif item[0] == "constraint":
            if current is not None:
                current["constraints"].append(item[1])
            else:
                _err(f"Syntax Warning: Constraint '{item[1]['kind']}' "
                     f"found before any field definition — ignored.")

    # Don't forget the last field
    if current is not None:
        fields.append(current)

    return fields


# ────────────────────────────────────────────────────────────────
# Public API
# ────────────────────────────────────────────────────────────────

_parser = yacc.yacc(debug=False, write_tables=False)


def parse(source: str):
    """
    Parse a .schema source string.

    Returns
    -------
    ast : dict | None
        The Abstract Syntax Tree, or None on fatal error.
    errors : list[str]
        Collected syntax warnings / errors.
    """
    global _parse_errors
    _parse_errors = []

    lexer = build_lexer()
    ast = _parser.parse(source, lexer=lexer)

    return ast, list(_parse_errors)
