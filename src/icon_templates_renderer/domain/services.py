from __future__ import annotations

import re
from pathlib import Path

from icon_templates_renderer.domain.enums import MappingOrigin, TemplateMode, TokenFamily
from icon_templates_renderer.domain.exceptions import (
    ColorSchemeKeyNotFoundError,
    InvalidOpacityValueError,
    InvalidPlaceholderNameError,
    MissingMappingError,
)
from icon_templates_renderer.domain.models import ColorScheme, MappingEntry, TemplateShape
from icon_templates_renderer.domain.tokens import parse_opacity_literal, token_family

_PLACEHOLDER_RE = re.compile(r"\{\{(\w+)\}\}")

SHAPE_RE = re.compile(
    r"<(path|rect|circle|ellipse|line|polyline|polygon)\b"
    r"((?:\"[^\"]*\"|'[^']*'|[^>\"'])*?)(/>|>([\s\S]*?)</\1>)"
)
_ROOT_RE = re.compile(r"<svg\b[^>]*>")
PLACEHOLDER_VALUE_RE = re.compile(r"\{\{(\w+)\}\}")
PLACEHOLDER_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")

PAINT_ATTRS: tuple[str, ...] = ("fill", "stroke")
OPACITY_ATTRS: tuple[str, ...] = ("opacity", "fill-opacity", "stroke-opacity")
TEMPLATE_ATTRS: tuple[str, ...] = PAINT_ATTRS + OPACITY_ATTRS


def attr_value(element: str, name: str) -> str | None:
    # The boundary must not treat ``opacity`` as present inside ``fill-opacity``
    # (a leading ``-`` is not a word boundary in regex terms).
    m = re.search(rf"(?<![\w-]){re.escape(name)}\s*=\s*\"([^\"]*)\"", element)
    return m.group(1) if m else None


def validate_placeholder_name(name: str) -> None:
    """Raise ``InvalidPlaceholderNameError`` when ``name`` breaks ``[A-Z][A-Z0-9_]*``."""
    if PLACEHOLDER_NAME_RE.match(name) is None:
        raise InvalidPlaceholderNameError(name)


class PathResolutionService:
    """Pure path-joiner.

    Joins a relative ``sub`` path under ``root`` then resolves the result;
    absolute ``sub`` paths pass through. Returns ``None`` when ``root`` is
    ``None`` (no resolution possible — caller decides whether that is fatal).
    """

    def resolve(self, root: Path | None, sub: str) -> Path | None:
        if root is None:
            return None
        path = Path(sub)
        if path.is_absolute():
            return path
        return (root / path).resolve()


class MappingResolutionService:
    """Pure mapping-merge logic (v2 IconGroup.resolve_mappings)."""

    def merge(
        self,
        vocab_defaults: dict[str, str] | None,
        group_mappings: dict[str, str],
        variant_mappings: dict[str, str],
        *,
        style_mappings: dict[str, str] | None = None,
    ) -> dict[str, str]:
        base = vocab_defaults or {}
        style = style_mappings or {}
        return {**base, **group_mappings, **style, **variant_mappings}

    def merge_with_origin(
        self,
        vocab_defaults: dict[str, str] | None,
        group_mappings: dict[str, str],
        variant_mappings: dict[str, str],
        *,
        style_mappings: dict[str, str] | None = None,
    ) -> tuple[MappingEntry, ...]:
        """Merge like :meth:`merge` but attribute each entry to its source layer.

        Priority (highest to lowest): variant > style > group > vocabulary.
        Entries are returned sorted by placeholder for stable output.
        """
        vocab = vocab_defaults or {}
        style = style_mappings or {}
        entries = []
        placeholders = vocab.keys() | group_mappings.keys() | style.keys() | variant_mappings.keys()
        for placeholder in placeholders:
            if placeholder in variant_mappings:
                entries.append(
                    MappingEntry(placeholder, variant_mappings[placeholder], MappingOrigin.VARIANT)
                )
            elif placeholder in style:
                entries.append(
                    MappingEntry(placeholder, style[placeholder], MappingOrigin.STYLE)
                )
            elif placeholder in group_mappings:
                entries.append(
                    MappingEntry(placeholder, group_mappings[placeholder], MappingOrigin.GROUP)
                )
            else:
                entries.append(
                    MappingEntry(placeholder, vocab[placeholder], MappingOrigin.VOCABULARY)
                )
        entries.sort(key=lambda entry: entry.placeholder)
        return tuple(entries)


class PlaceholderSubstitutionService:
    """Pure SVG placeholder substitution (v2 svg_renderer.render_string).

    Family-typed since schema_major 2: ``COLOR_*`` resolves through the color
    scheme (or passes a ``#`` literal through), ``OPACITY_*`` must be a numeric
    literal in ``[0, 1]`` and is emitted verbatim, everything else keeps the
    pre-v2 behavior. In unsafe mode an unresolved or invalid placeholder is
    left verbatim — the numeric family never emits an out-of-range number.
    """

    def substitute(
        self,
        svg: str,
        scheme: ColorScheme,
        unsafe: bool,
        color_mappings: dict[str, str],
    ) -> str:
        def replace(match: re.Match[str]) -> str:
            key = match.group(1)

            if key not in color_mappings:
                if unsafe:
                    return match.group(0)
                raise MissingMappingError(key)

            value = color_mappings[key]

            if token_family(key) is TokenFamily.OPACITY:
                if parse_opacity_literal(value) is None:
                    if unsafe:
                        return match.group(0)
                    raise InvalidOpacityValueError(key, value)
                return value

            if value.startswith("#"):
                return value

            resolved = scheme.get(value)
            if resolved is None:
                if unsafe:
                    return match.group(0)
                raise ColorSchemeKeyNotFoundError(key, value)
            return resolved

        return _PLACEHOLDER_RE.sub(replace, svg)


class TemplateAnalysisService:
    """Pure SVG shape extraction mirroring the GUI extractor (lib/svg.ts).

    Paint attributes inherit from the root ``<svg>`` element: a shape without
    its own ``fill``/``stroke`` consults the root before the "missing fill
    paints black" default applies. Shapes are numbered in document order from
    1, identically to the GUI hit-tester.
    """

    def analyze(self, body: str) -> tuple[TemplateShape, ...]:
        """Return the shapes of ``body`` in document order."""
        return tuple(shape for shape, _ in self._extract(body))

    def extract_with_elements(self, body: str) -> list[tuple[TemplateShape, str]]:
        """Return ``(shape, element)`` pairs in document order (for writers)."""
        return self._extract(body)

    @staticmethod
    def classify(shapes: tuple[TemplateShape, ...]) -> TemplateMode:
        """Templated when any shape carries a paint or opacity placeholder, else bare."""
        return (
            TemplateMode.TEMPLATED
            if any(shape.placeholder or shape.opacity_placeholder for shape in shapes)
            else TemplateMode.BARE
        )

    def _extract(self, body: str) -> list[tuple[TemplateShape, str]]:
        root_match = _ROOT_RE.search(body)
        root_tag = root_match.group(0) if root_match else ""
        root_fill = attr_value(root_tag, "fill")
        root_stroke = attr_value(root_tag, "stroke")

        shapes: list[tuple[TemplateShape, str]] = []
        shape_id = 0
        for match in SHAPE_RE.finditer(body):
            shape_id += 1
            element = match.group(0)
            fill = attr_value(element, "fill")
            if fill is None:
                fill = root_fill
            stroke = attr_value(element, "stroke")
            if stroke is None:
                stroke = root_stroke
            use_stroke = fill == "none"
            if use_stroke:
                paint_attr = "stroke"
                value = stroke
            else:
                paint_attr = "fill"
                value = fill
            placeholder: str | None = None
            literal: str | None = None
            if value is not None:
                pm = PLACEHOLDER_VALUE_RE.search(value)
                if pm is not None:
                    placeholder = pm.group(1)
                else:
                    literal = value

            opacity_candidates = [
                (name, value)
                for name in OPACITY_ATTRS
                if (value := attr_value(element, name)) is not None
            ]
            # Report a placeholder over a literal so an authored token cannot be
            # hidden by an unrelated opacity value on the same shape.
            opacity_attr, opacity_value = next(
                (
                    (name, value)
                    for name, value in opacity_candidates
                    if PLACEHOLDER_VALUE_RE.search(value) is not None
                ),
                opacity_candidates[0] if opacity_candidates else (None, None),
            )
            opacity_placeholder: str | None = None
            opacity_literal: str | None = None
            if opacity_value is not None:
                om = PLACEHOLDER_VALUE_RE.search(opacity_value)
                if om is not None:
                    opacity_placeholder = om.group(1)
                else:
                    opacity_literal = opacity_value

            shapes.append(
                (
                    TemplateShape(
                        shape_id=shape_id,
                        tag=match.group(1),
                        paint_attr=paint_attr,
                        placeholder=placeholder,
                        literal=literal,
                        opacity_attr=opacity_attr,
                        opacity_placeholder=opacity_placeholder,
                        opacity_literal=opacity_literal,
                    ),
                    element,
                )
            )
        return shapes
