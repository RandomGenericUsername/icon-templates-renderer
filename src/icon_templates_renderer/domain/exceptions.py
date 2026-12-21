from __future__ import annotations

from pathlib import Path


class IconRendererError(Exception):
    """Base exception for all icon renderer errors."""


class InvalidYamlError(IconRendererError):
    """YAML file is missing, malformed, or fails schema validation."""


class IconNotFoundError(IconRendererError):
    """The requested icon key is not present in the YAML file."""

    def __init__(self, name: str, yaml_path: Path | None = None) -> None:
        self.name = name
        self.yaml_path = yaml_path
        location = yaml_path if yaml_path is not None else "(config)"
        super().__init__(f"Icon '{name}' not found in {location}")


class TemplateNotFoundError(IconRendererError):
    """An SVG template file does not exist at the resolved path."""

    def __init__(self, path: Path) -> None:
        self.path = path
        super().__init__(f"Template not found: {path}")


class VariantNotFoundError(IconRendererError):
    """The requested variant is not present in the icon group."""

    def __init__(self, name: str, group: str | None = None) -> None:
        self.name = name
        self.group = group
        location = f"in icon '{group}'" if group is not None else "(config)"
        super().__init__(f"Variant '{name}' not found {location}")


class UnknownTokenError(IconRendererError):
    """A mapping token is neither a #rrggbb literal nor a color scheme key."""

    def __init__(self, token: str) -> None:
        self.token = token
        super().__init__(
            f"Token '{token}' is neither a #rrggbb literal nor a key of the color scheme"
        )


class InvalidOpacityValueError(IconRendererError):
    """An OPACITY_* mapping value is not a numeric literal in [0, 1]."""

    def __init__(self, placeholder: str, value: str) -> None:
        self.placeholder = placeholder
        self.value = value
        super().__init__(
            f"Mapping for '{placeholder}' must be a numeric literal in [0, 1], got '{value}'"
        )


class UnknownPlaceholderError(IconRendererError):
    """A placeholder name is not defined in the vocabulary file."""

    def __init__(self, name: str, yaml_path: Path | None = None) -> None:
        self.name = name
        self.yaml_path = yaml_path
        location = yaml_path if yaml_path is not None else "(vocabulary)"
        super().__init__(f"Placeholder '{name}' is not defined in the vocabulary: {location}")


class ColorSchemeNotFoundError(IconRendererError):
    """The color scheme file does not exist or its format is unsupported."""


class MappingEntryNotFoundError(IconRendererError):
    """A placeholder key is absent from the requested color_mappings scope."""

    def __init__(
        self,
        name: str,
        group: str,
        variant: str | None = None,
        yaml_path: Path | None = None,
        style: str | None = None,
    ) -> None:
        self.name = name
        self.group = group
        self.variant = variant
        self.style = style
        if style is not None:
            scope = f"style '{style}' of group '{group}'"
        elif variant is None:
            scope = f"group '{group}'"
        else:
            scope = f"variant '{variant}' of group '{group}'"
        location = f": {yaml_path}" if yaml_path is not None else ""
        super().__init__(f"Mapping entry '{name}' not found in {scope}{location}")


class MissingMappingError(IconRendererError):
    """A {{placeholder}} in an SVG has no entry in the color_mappings for this icon."""

    def __init__(self, key: str) -> None:
        self.key = key
        super().__init__(f"Placeholder '{{{{{key}}}}}' has no entry in color_mappings")


class ColorSchemeKeyNotFoundError(IconRendererError):
    """A color_mappings value references a color scheme key that does not exist."""

    def __init__(self, key: str, scheme_key: str) -> None:
        self.key = key
        self.scheme_key = scheme_key
        super().__init__(
            f"color_mappings entry for '{key}' references color scheme key"
            f" '{scheme_key}' which does not exist"
        )


class ConfigResolutionError(IconRendererError):
    """A required root could not be resolved by the orchestrator.

    ``name`` is the human-friendly lever name (e.g. ``templates_dir``); ``levers``
    is the ordered list of ways the user may provide it, formatted into the
    final message as the actionable hint.
    """

    def __init__(self, name: str, levers: tuple[str, ...]) -> None:
        self.name = name
        self.levers = levers
        hint = " or ".join(levers) if levers else "(no levers available)"
        super().__init__(f"Could not resolve required root '{name}'. Set it via {hint}.")


class DuplicateManifestEntryError(IconRendererError):
    """A manifest row the verb would add already exists in its scope."""

    def __init__(self, kind: str, name: str, scope: str) -> None:
        self.kind = kind
        self.name = name
        self.scope = scope
        super().__init__(f"{kind} '{name}' already exists {scope}")


class InvalidManifestFieldError(IconRendererError):
    """A manifest row field or token/value pair violates the schema_major 2 contract."""

    def __init__(self, field: str, value: str, rule: str) -> None:
        self.field = field
        self.value = value
        self.rule = rule
        super().__init__(f"Invalid manifest field '{field}' value '{value}': {rule}")


class MappedVariantDeleteError(IconRendererError):
    """A variant named by ``bar_mappings.states`` cannot be deleted."""

    def __init__(self, group: str, variant: str, states: tuple[str, ...]) -> None:
        self.group = group
        self.variant = variant
        self.states = states
        mapped = ", ".join(states)
        super().__init__(
            f"Variant '{variant}' in group '{group}' is the target of state(s) {mapped};"
            " retarget bar_mappings.states before deleting it"
        )


class TemplateWriteError(IconRendererError):
    """Base exception for template file write errors."""


class UnknownTemplateShapeError(TemplateWriteError):
    """The requested shape id does not exist in the template file."""

    def __init__(self, shape_id: int, path: Path) -> None:
        self.shape_id = shape_id
        self.path = path
        super().__init__(f"Shape id {shape_id} not found in {path}")


class InvalidPlaceholderNameError(TemplateWriteError):
    """A placeholder name fails the ``[A-Z][A-Z0-9_]*`` vocabulary rule."""

    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"Invalid placeholder name '{name}'. Must match [A-Z][A-Z0-9_]*.")


class TemplatePaintAttributeError(TemplateWriteError):
    """The target shape has no paint attribute present to rewrite."""

    def __init__(self, shape_id: int, paint_attr: str, path: Path) -> None:
        self.shape_id = shape_id
        self.paint_attr = paint_attr
        self.path = path
        super().__init__(f"Shape {shape_id} in {path} has no '{paint_attr}' attribute to rewrite")


class UnknownTemplateAttributeError(TemplateWriteError):
    """The requested SVG attribute is not one the template writer supports."""

    def __init__(self, attribute: str, allowed: tuple[str, ...]) -> None:
        self.attribute = attribute
        self.allowed = allowed
        super().__init__(
            f"Unknown template attribute '{attribute}'. Use one of: {', '.join(allowed)}."
        )


class TemplateAttributeFamilyError(TemplateWriteError):
    """A placeholder/value family does not match the target attribute space."""

    def __init__(self, attribute: str, family: str, allowed: tuple[str, ...]) -> None:
        self.attribute = attribute
        self.family = family
        self.allowed = allowed
        super().__init__(
            f"Attribute '{attribute}' cannot carry {family}; use one of: {', '.join(allowed)}."
        )


class InvalidTemplateOpacityValueError(TemplateWriteError):
    """A literal written to an opacity attribute is not a numeric value in [0, 1]."""

    def __init__(self, value: str) -> None:
        self.value = value
        super().__init__(f"Opacity value '{value}' must be a numeric literal in [0, 1]")


class TemplatePlaceholderRequestError(TemplateWriteError):
    """The request must carry exactly one of a placeholder name or a literal value."""

    def __init__(self) -> None:
        super().__init__("Pass exactly one of a placeholder name or a numeric opacity value")


__all__ = [
    "ColorSchemeKeyNotFoundError",
    "ColorSchemeNotFoundError",
    "ConfigResolutionError",
    "DuplicateManifestEntryError",
    "IconNotFoundError",
    "IconRendererError",
    "InvalidManifestFieldError",
    "InvalidOpacityValueError",
    "InvalidPlaceholderNameError",
    "InvalidTemplateOpacityValueError",
    "InvalidYamlError",
    "MappedVariantDeleteError",
    "MappingEntryNotFoundError",
    "MissingMappingError",
    "TemplateAttributeFamilyError",
    "TemplateNotFoundError",
    "TemplatePaintAttributeError",
    "TemplatePlaceholderRequestError",
    "TemplateWriteError",
    "UnknownTemplateAttributeError",
    "UnknownTemplateShapeError",
    "UnknownPlaceholderError",
    "UnknownTokenError",
    "VariantNotFoundError",
]
