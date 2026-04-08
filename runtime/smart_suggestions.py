"""
Runtime — Smart Suggestions Engine

Provides heuristic algorithms that propose the *closest valid value*
when a validation rule fails.  This transforms the validator from a
passive gatekeeper into an active data-remediation tool.

Algorithms
----------
• Numeric Range  → Boundary Clamp        O(1)
• String Enum    → Levenshtein / Fuzzy    O(N×M)
• Regex Pattern  → Heuristic Rules        O(L)
"""

from __future__ import annotations

import difflib
import re
from datetime import datetime


class SmartSuggest:
    """
    Static helper that inspects field metadata and the invalid value
    to return a best-effort fix suggestion.
    """

    @staticmethod
    def get_fix(value, metadata: dict):
        """
        Attempt to produce a suggestion for *value* given *metadata*.

        Parameters
        ----------
        value : any
            The invalid datum.
        metadata : dict
            Contains keys like ``range``, ``enum``, ``pattern``, ``type``.

        Returns
        -------
        suggestion : any | None
            The proposed closest valid value, or ``None`` when no
            suggestion can be made.
        """
        suggestion = None

        # ── 1. Numeric boundary clamp ────────────────────────
        if "range" in metadata and isinstance(value, (int, float)):
            r = metadata["range"]
            lo, hi = r["min"], r["max"]
            if value < lo:
                suggestion = lo
            elif value > hi:
                suggestion = hi

        # ── 2. Fuzzy string matching for enums ───────────────
        elif "enum" in metadata and isinstance(value, str):
            matches = difflib.get_close_matches(
                value, metadata["enum"], n=1, cutoff=0.5
            )
            if matches:
                suggestion = matches[0]

        # ── 3. Regex heuristics ──────────────────────────────
        elif "pattern" in metadata and isinstance(value, str):
            suggestion = SmartSuggest._try_regex_fixes(value, metadata["pattern"])

        return suggestion

    # ── Internal helpers ─────────────────────────────────────

    @staticmethod
    def _try_regex_fixes(value: str, pattern: str) -> str | None:
        """
        Apply a battery of common string transformations and see
        if any of them satisfy the regex.
        """
        candidates = [
            value.strip(),                        # trim whitespace
            value.lower(),                         # lowercase
            value.upper(),                         # uppercase
            value.strip().lower(),                 # combined
            re.sub(r"\s+", "", value),             # remove all spaces
        ]

        # Date-format heuristic: try DD-MM-YYYY → YYYY-MM-DD
        try:
            for fmt_in, fmt_out in [
                ("%d-%m-%Y", "%Y-%m-%d"),
                ("%m/%d/%Y", "%Y-%m-%d"),
                ("%d/%m/%Y", "%Y-%m-%d"),
            ]:
                try:
                    dt = datetime.strptime(value.strip(), fmt_in)
                    candidates.append(dt.strftime(fmt_out))
                except ValueError:
                    pass
        except Exception:
            pass

        for candidate in candidates:
            if candidate != value and re.search(pattern, candidate):
                return candidate

        return None
