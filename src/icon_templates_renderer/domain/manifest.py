from __future__ import annotations

import re
from collections.abc import Mapping

from icon_templates_renderer.domain.enums import TokenFamily
from icon_templates_renderer.domain.exceptions import InvalidManifestFieldError
from icon_templates_renderer.domain.tokens import (
    is_hex_literal,
    parse_opacity_literal,
    token_family,
)

# The schema_major 2 grammars, mirrored from the assets validator so a value
# this writer accepts cannot be rejected by `make validate-icons` for its shape.
# Evidence: dotfiles-assets/scripts/validate-icons.py (STYLE_NAME, STATE_NAME,
# OUTPUT_NAME, ROLE_NAME) and icons/schema.json `surface_classes`.
SURFACE_CLASSES: tuple[str, ...] = ("wallpaper", "dark-glass", "solid")
RESERVED_INK_TOKENS: frozenset[str] = frozenset({"COLOR_FOREGROUND", "COLOR_JOIN"})

GROUP_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
STYLE_NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")
STATE_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
OUTPUT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
ROLE_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
# CLI schemes may expose hyphenated keys (e.g. `accent-muted`); style token
# values accept those alongside snake_case roles and colorN scheme keys.
COLOR_VALUE_RE = re.compile(r"^[a-z][a-z0-9_-]*$")
_COLOR_CARRIER_RE = re.compile(r"^color\d+$")

# Producer aliases are positional or re-mapped, not semantic roles; the assets
# validator rejects them by vocabulary membership, the writer rejects them by
# name when no vocabulary is supplied.
_NOT_ROLES = frozenset({"foreground", "accent", "accent-muted", "warning"})


def validate_group_name(name: str) -> str:
    if GROUP_NAME_RE.match(name) is None:
        raise InvalidManifestFieldError(
            "group",
            name,
            "must be a YAML key matching [A-Za-z0-9][A-Za-z0-9_-]*",
        )
    return name


def validate_surface(surface: str) -> str:
    if surface not in SURFACE_CLASSES:
        raise InvalidManifestFieldError(
            "surface",
            surface,
            f"must be one of {', '.join(SURFACE_CLASSES)}",
        )
    return surface


def validate_serves(surface: str, serves: list[str] | None) -> tuple[str, ...]:
    """Validate the group's surface list; defaults to ``[surface]``."""
    values = list(serves) if serves else [surface]
    if not values:
        raise InvalidManifestFieldError("serves", "[]", "must be a non-empty list of surfaces")
    seen: list[str] = []
    for value in values:
        validate_surface(value)
        if value in seen:
            raise InvalidManifestFieldError("serves", value, "lists the surface twice")
        seen.append(value)
    if surface not in seen:
        raise InvalidManifestFieldError(
            "serves",
            ", ".join(seen),
            f"must contain the group's default surface '{surface}'",
        )
    return tuple(seen)


def validate_style_name(style: str) -> str:
    if STYLE_NAME_RE.match(style) is None:
        raise InvalidManifestFieldError(
            "style",
            style,
            "must be a lowercase style name matching [a-z][a-z0-9-]*",
        )
    return style


def validate_state_name(state: str) -> str:
    if STATE_NAME_RE.match(state) is None:
        raise InvalidManifestFieldError(
            "state",
            state,
            "must be a lowercase state key matching [a-z0-9][a-z0-9-]*",
        )
    return state


def validate_variant_name(name: str) -> str:
    if not name or name != name.strip() or "{{" in name:
        raise InvalidManifestFieldError(
            "variant",
            name,
            "must be a non-empty name without surrounding whitespace or a placeholder",
        )
    return name


def validate_template_path(template: str) -> str:
    if not template or "{{" in template:
        raise InvalidManifestFieldError(
            "template",
            template,
            "must be a non-empty relative path without a placeholder",
        )
    if template.startswith("/") or "\\" in template:
        raise InvalidManifestFieldError(
            "template",
            template,
            "must be relative to the group's template root with forward slashes",
        )
    segments = template.split("/")
    if any(segment in {"", ".", ".."} for segment in segments):
        raise InvalidManifestFieldError(
            "template",
            template,
            "must not contain empty, '.' or '..' path segments",
        )
    return template


def validate_output_name(output: str) -> str:
    if OUTPUT_NAME_RE.match(output) is None or "{{" in output:
        raise InvalidManifestFieldError(
            "output",
            output,
            "must be a bare file name (no path separators, no '..', no placeholder)",
        )
    return output


def validate_token_map(
    mappings: Mapping[str, str] | None,
    *,
    scope: str,
    roles: set[str] | None = None,
    baseline_keys: set[tuple[str, str, str]] | None = None,
) -> dict[str, str]:
    """Validate a row's ``color_mappings`` by token family (schema_major 2).

    ``OPACITY_*`` takes a numeric literal in ``[0, 1]``; ``COLOR_*`` takes a
    ``#rrggbb`` literal or a role. With ``roles`` the value must be a declared
    vocabulary role (or an exact legacy-baseline entry); without it the value
    must still be a plain snake_case role and not a ``colorN`` carrier or a
    producer alias.
    """
    if mappings is None:
        return {}
    validated: dict[str, str] = {}
    baseline = baseline_keys or set()
    for name, value in mappings.items():
        token = str(name)
        text = str(value)
        family = token_family(token)
        if family is TokenFamily.OTHER:
            raise InvalidManifestFieldError(
                f"color_mappings.{token}",
                text,
                "token name must match COLOR_[A-Z0-9_]+ or OPACITY_[A-Z0-9_]+",
            )
        if family is TokenFamily.OPACITY:
            if parse_opacity_literal(text) is None:
                raise InvalidManifestFieldError(
                    f"color_mappings.{token}",
                    text,
                    "must be a numeric literal in [0, 1]",
                )
        else:
            if not is_hex_literal(text):
                _validate_color_role(scope, token, text, roles, baseline)
        validated[token] = text
    return validated


def _validate_color_role(
    scope: str,
    token: str,
    value: str,
    roles: set[str] | None,
    baseline: set[tuple[str, str, str]],
) -> None:
    if roles is not None:
        if value in roles or (scope, token, value) in baseline:
            return
        raise InvalidManifestFieldError(
            f"color_mappings.{token}",
            value,
            "must be a role declared in the vocabulary or a #rrggbb literal",
        )
    if ROLE_NAME_RE.match(value) is None or value in _NOT_ROLES or _COLOR_CARRIER_RE.match(value):
        raise InvalidManifestFieldError(
            f"color_mappings.{token}",
            value,
            "must be a snake_case role (not a colorN carrier or producer alias)"
            " or a #rrggbb literal",
        )


def validate_style_token_map(
    mappings: Mapping[str, str] | None,
    *,
    style: str,
    scope: str,
    roles: set[str] | None = None,
    baseline_keys: set[tuple[str, str, str]] | None = None,
) -> dict[str, str]:
    """Validate one ``style_mappings[style]`` token map (schema_major 3).

    Mirrors the assets style-layer rules as this CLI can check them: token
    names carry the family, OPACITY values are numeric literals in ``[0, 1]``,
    COLOR values are ``#rrggbb`` or a role/scheme key, and the reserved surface
    ink tokens are never pinnable. Unknown style keys are checked by the caller.
    """
    if mappings is None:
        return {}
    validated: dict[str, str] = {}
    baseline = baseline_keys or set()
    field_prefix = f"style_mappings[{style!r}]"
    for name, value in mappings.items():
        token = str(name)
        text = str(value)
        field = f"{field_prefix}.{token}"
        if token in RESERVED_INK_TOKENS:
            raise InvalidManifestFieldError(
                field,
                text,
                "is a reserved surface-ink token (COLOR_FOREGROUND/COLOR_JOIN) and is"
                " never pinnable at style level",
            )
        family = token_family(token)
        if family is TokenFamily.OTHER:
            raise InvalidManifestFieldError(
                field,
                text,
                "token name must match COLOR_[A-Z0-9_]+ or OPACITY_[A-Z0-9_]+",
            )
        if family is TokenFamily.OPACITY:
            if parse_opacity_literal(text) is None:
                raise InvalidManifestFieldError(
                    field, text, "must be a numeric literal in [0, 1]"
                )
        elif not is_hex_literal(text):
            if roles is not None:
                if text not in roles and (scope, token, text) not in baseline:
                    raise InvalidManifestFieldError(
                        field,
                        text,
                        "must be a role declared in the vocabulary or a #rrggbb literal",
                    )
            elif COLOR_VALUE_RE.match(text) is None:
                raise InvalidManifestFieldError(
                    field,
                    text,
                    "must be a snake_case role/scheme key or a #rrggbb literal",
                )
        validated[token] = text
    return validated
