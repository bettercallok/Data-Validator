"""
Phase 3 — Semantic Analyzer

Walks the AST produced by the parser, enforces type/constraint
compatibility rules, maintains a Symbol Table, and emits a clean
Intermediate Representation (IR) for the code generator.
"""

from __future__ import annotations


# ────────────────────────────────────────────────────────────────
# Custom exception
# ────────────────────────────────────────────────────────────────

class SemanticError(Exception):
    pass


# ────────────────────────────────────────────────────────────────
# Symbol Table (stack-of-scopes)
# ────────────────────────────────────────────────────────────────

class SymbolTable:
    """Hierarchical symbol table using a stack of dictionaries."""

    def __init__(self):
        self.scopes: list[dict[str, dict]] = [{}]

    def enter_scope(self):
        self.scopes.append({})

    def exit_scope(self):
        if len(self.scopes) > 1:
            self.scopes.pop()

    def define(self, name: str, symbol_type: str, metadata: dict | None = None):
        current = self.scopes[-1]
        if name in current:
            raise SemanticError(f"Duplicate field: '{name}' is already defined in this scope.")
        current[name] = {"type": symbol_type, "meta": metadata or {}}

    def lookup(self, name: str):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    @property
    def current_scope(self):
        return self.scopes[-1]


# ────────────────────────────────────────────────────────────────
# Constraint ↔ Type compatibility rules
# ────────────────────────────────────────────────────────────────

_NUMERIC_TYPES = {"Integer", "Float"}
_STRING_TYPES  = {"String"}

_CONSTRAINT_TYPE_RULES: dict[str, set[str]] = {
    "range":    _NUMERIC_TYPES,
    "pattern":  _STRING_TYPES,
    "enum":     _STRING_TYPES,
    # "required" and "optional" are valid on all types
}


# ────────────────────────────────────────────────────────────────
# Semantic Analyzer
# ────────────────────────────────────────────────────────────────

class SemanticAnalyzer:
    """Validates the AST and produces an IR dict."""

    def __init__(self):
        self.symbol_table = SymbolTable()
        self.errors: list[str] = []

    # ── Public ────────────────────────────────────────────────

    def analyze(self, ast: dict) -> tuple[dict | None, list[str]]:
        """
        Analyze a schema AST.

        Returns (ir, errors) where *ir* is None when errors are fatal.
        """
        if ast is None or ast.get("type") != "schema":
            self.errors.append("Semantic Error: No valid schema AST to analyze.")
            return None, self.errors

        ir = self._visit_schema(ast)
        if self.errors:
            return None, self.errors
        return ir, []

    # ── Visitors ──────────────────────────────────────────────

    def _visit_schema(self, node: dict) -> dict:
        schema_name = node["name"]
        self.symbol_table.enter_scope()

        ir_fields = []
        for field_node in node.get("fields", []):
            ir_field = self._visit_field(field_node)
            if ir_field:
                ir_fields.append(ir_field)

        self.symbol_table.exit_scope()
        return {"schema_name": schema_name, "fields": ir_fields}

    def _visit_field(self, node: dict) -> dict | None:
        name      = node["name"]
        data_type = node["data_type"]
        constraints = node.get("constraints", [])

        # 1. Duplicate check
        try:
            self.symbol_table.define(name, data_type, {"constraints": constraints})
        except SemanticError as exc:
            self.errors.append(str(exc))
            return None

        # 2. Constraint compatibility
        for con in constraints:
            kind = con["kind"]
            allowed = _CONSTRAINT_TYPE_RULES.get(kind)
            if allowed is not None and data_type not in allowed:
                self.errors.append(
                    f"Semantic Error: '{kind}' constraint is invalid on "
                    f"type '{data_type}' (field '{name}')."
                )

        # 3. Range sanity
        for con in constraints:
            if con["kind"] == "range":
                if con["min"] > con["max"]:
                    self.errors.append(
                        f"Semantic Error: Range min ({con['min']}) > max "
                        f"({con['max']}) for field '{name}'."
                    )

        # 4. Build IR node
        validators = []
        for con in constraints:
            if con["kind"] == "range":
                validators.append({"kind": "range", "min": con["min"], "max": con["max"]})
            elif con["kind"] == "pattern":
                validators.append({"kind": "pattern", "value": con["value"]})
            elif con["kind"] == "enum":
                validators.append({"kind": "enum", "values": con["values"]})
            elif con["kind"] in ("required", "optional"):
                validators.append({"kind": con["kind"]})

        return {
            "name": name,
            "type": data_type.lower(),
            "validators": validators,
        }


# ────────────────────────────────────────────────────────────────
# Convenience function
# ────────────────────────────────────────────────────────────────

def analyze(ast: dict):
    """Shorthand: analyze an AST and return (ir, errors)."""
    return SemanticAnalyzer().analyze(ast)
