from __future__ import annotations

import re

from icon_templates_renderer.domain.enums import TokenFamily

_COLOR_TOKEN_RE = re.compile(r"^COLOR_[A-Z0-9_]+$")
_OPACITY_TOKEN_RE = re.compile(r"^OPACITY_[A-Z0-9_]+$")
_NUMERIC_LITERAL_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
_HEX_LITERAL_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def token_family(placeholder: str) -> TokenFamily:
    """Classify a placeholder by the schema_major 2 token grammar.

    Names outside ``^COLOR_[A-Z0-9_]+$`` / ``^OPACITY_[A-Z0-9_]+$`` are
    ``TokenFamily.OTHER`` and keep the pre-v2 behavior.
    """
    if _COLOR_TOKEN_RE.match(placeholder) is not None:
        return TokenFamily.COLOR
    if _OPACITY_TOKEN_RE.match(placeholder) is not None:
        return TokenFamily.OPACITY
    return TokenFamily.OTHER


def is_hex_literal(value: str) -> bool:
    """Whether ``value`` is a ``#rrggbb`` literal."""
    return isinstance(value, str) and _HEX_LITERAL_RE.match(value) is not None


def parse_opacity_literal(value: object) -> float | None:
    """Parse an ``OPACITY_*`` value as a numeric literal in ``[0, 1]``.

    Returns ``None`` for anything else (non-string YAML scalars, ``nan``,
    ``inf``, ``1_0``, out-of-range numbers). The strict literal grammar keeps
    the accepted spelling identical to what the TypeScript mirror must emit.
    """
    if not isinstance(value, str) or _NUMERIC_LITERAL_RE.match(value) is None:
        return None
    number = float(value)
    if 0.0 <= number <= 1.0:
        return number
    return None
