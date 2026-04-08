"""
Phase 4 — Code Generator

Renders the Intermediate Representation (IR) into executable Python
code using a Jinja2 template.
"""

from __future__ import annotations

import os
from jinja2 import Environment, FileSystemLoader


# Resolve the templates directory relative to this file
_TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "..", "templates")


class CodeGenerator:
    """Renders an IR dict into a Python validator script."""

    def __init__(self, template_dir: str | None = None):
        tdir = template_dir or _TEMPLATE_DIR
        self.env = Environment(
            loader=FileSystemLoader(tdir),
            keep_trailing_newline=True,
        )
        self.template = self.env.get_template("validator.py.jinja")

    def generate(self, ir: dict) -> str:
        """Return the generated Python source as a string."""
        return self.template.render(**ir)

    def generate_to_file(self, ir: dict, output_path: str) -> str:
        """
        Render the IR and write the result to *output_path*.

        Returns the absolute path of the written file.
        """
        code = self.generate(ir)
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w") as fh:
            fh.write(code)
        return os.path.abspath(output_path)


# ────────────────────────────────────────────────────────────────
# Convenience
# ────────────────────────────────────────────────────────────────

def generate(ir: dict, output_path: str) -> str:
    """Shorthand: render IR to *output_path* and return the path."""
    return CodeGenerator().generate_to_file(ir, output_path)
