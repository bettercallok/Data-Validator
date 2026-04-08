"""
Phase 1 — Lexical Analyzer (Scanner)

Tokenizes a .schema DSL file into a stream of meaningful tokens.
Also generates a diagnostic Listing File (.lst) annotated with
line numbers and error pointers.
"""

import ply.lex as lex
import os

# ────────────────────────────────────────────────────────────────
# Listing-File Generator
# ────────────────────────────────────────────────────────────────

class ListingGenerator:
    """Writes a numbered listing of the source with inline error pointers."""

    def __init__(self, filepath):
        self.filepath = filepath
        self.file = open(filepath, "w")
        self.line_count = 0
        self.error_buffer: list[str] = []

    def log_line(self, content: str):
        self.line_count += 1
        self.file.write(f"{self.line_count:4}: {content}\n")
        for err in self.error_buffer:
            self.file.write(f"      **** {err}\n")
        self.error_buffer = []

    def log_error(self, message: str):
        self.error_buffer.append(message)

    def flush_remaining(self):
        """Flush any errors buffered after the last line."""
        for err in self.error_buffer:
            self.file.write(f"      **** {err}\n")
        self.error_buffer = []

    def close(self):
        self.flush_remaining()
        self.file.close()


# ────────────────────────────────────────────────────────────────
# Reserved Words
# ────────────────────────────────────────────────────────────────

reserved = {
    "define":   "DEFINE",
    "String":   "STRING_TYPE",
    "Integer":  "INTEGER_TYPE",
    "Float":    "FLOAT_TYPE",
    "Boolean":  "BOOLEAN_TYPE",
    "Range":    "RANGE",
    "Pattern":  "PATTERN",
    "Enum":     "ENUM",
    "required": "REQUIRED",
    "optional": "OPTIONAL",
}

# ────────────────────────────────────────────────────────────────
# Token Declarations
# ────────────────────────────────────────────────────────────────

tokens = (
    "DEFINE",
    "STRING_TYPE", "INTEGER_TYPE", "FLOAT_TYPE", "BOOLEAN_TYPE",
    "RANGE", "PATTERN", "ENUM",
    "REQUIRED", "OPTIONAL",
    "LBRACE", "RBRACE",
    "LPAREN", "RPAREN",
    "COLON", "COMMA",
    "ID", "NUMBER", "STRING_LITERAL",
)

# Simple single-character tokens
t_LBRACE = r"\{"
t_RBRACE = r"\}"
t_LPAREN = r"\("
t_RPAREN = r"\)"
t_COLON  = r":"
t_COMMA  = r","

# Ignored characters (spaces, tabs)
t_ignore = " \t"

# ────────────────────────────────────────────────────────────────
# Complex Token Rules (functions — higher priority than strings)
# ────────────────────────────────────────────────────────────────

def t_COMMENT(t):
    r'\#[^\n]*'
    pass  # Discard comments


def t_ID(t):
    r"[a-zA-Z_][a-zA-Z_0-9]*"
    t.type = reserved.get(t.value, "ID")
    return t


def t_NUMBER(t):
    r"\d+(\.\d+)?"
    t.value = float(t.value) if "." in t.value else int(t.value)
    return t


def t_STRING_LITERAL(t):
    r'"([^\\\n]|(\\.))*?"'
    t.value = t.value[1:-1]  # strip surrounding quotes
    return t


def t_newline(t):
    r"\n+"
    t.lexer.lineno += len(t.value)


def t_error(t):
    msg = f"Lexical Error: Illegal character '{t.value[0]}'"
    if hasattr(t.lexer, "listing") and t.lexer.listing is not None:
        t.lexer.listing.log_error(msg)
    if hasattr(t.lexer, "errors"):
        t.lexer.errors.append((t.lineno, msg))
    t.lexer.skip(1)


# ────────────────────────────────────────────────────────────────
# Public API
# ────────────────────────────────────────────────────────────────

def build_lexer():
    """Create and return a fresh PLY lexer instance."""
    lexer = lex.lex()
    lexer.errors = []
    lexer.listing = None
    return lexer


def tokenize(source: str, listing_path: str | None = None):
    """
    Tokenize *source* and return (tokens, errors, listing_path | None).

    Parameters
    ----------
    source : str
        Full text of a .schema file.
    listing_path : str, optional
        If provided, a listing (.lst) file is written to this path.

    Returns
    -------
    tokens : list[lex.LexToken]
    errors : list[tuple[int, str]]
    listing_path : str | None
    """
    lexer = build_lexer()

    # Optional listing generation
    listing = None
    if listing_path:
        listing = ListingGenerator(listing_path)
        lexer.listing = listing

    lexer.input(source)

    # Single pass: collect tokens AND errors
    tok_list: list[lex.LexToken] = []
    while True:
        tok = lexer.token()
        if not tok:
            break
        tok_list.append(tok)

    errors = list(lexer.errors)

    # Write listing file (if requested)
    if listing:
        source_lines = source.splitlines()
        for line in source_lines:
            listing.log_line(line)
        # Append any errors that occurred after the last source line
        listing.close()

    return tok_list, errors, listing_path
