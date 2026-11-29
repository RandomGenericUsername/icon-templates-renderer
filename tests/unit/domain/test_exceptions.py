from __future__ import annotations

from pathlib import Path

from icon_templates_renderer.domain.exceptions import (
    ColorSchemeKeyNotFoundError,
    ColorSchemeNotFoundError,
    ConfigResolutionError,
    DuplicateManifestEntryError,
    IconNotFoundError,
    IconRendererError,
    InvalidManifestFieldError,
    InvalidYamlError,
    MappedVariantDeleteError,
    MissingMappingError,
    TemplateNotFoundError,
)


def test_hierarchy() -> None:
    for exc in (
        InvalidYamlError("x"),
        IconNotFoundError("nope", Path("/icons.yaml")),
        TemplateNotFoundError(Path("/t.svg")),
        ColorSchemeNotFoundError("x"),
        MissingMappingError("k"),
        ColorSchemeKeyNotFoundError("k", "v"),
        ConfigResolutionError("templates_dir", ("--template-dir",)),
        DuplicateManifestEntryError("Style", "bold", "in group 'network'"),
        InvalidManifestFieldError("surface", "glass", "must be a surface"),
        MappedVariantDeleteError("battery", "battery-0", ("discharging-0",)),
    ):
        assert isinstance(exc, IconRendererError)


def test_duplicate_manifest_entry_message() -> None:
    exc = DuplicateManifestEntryError("Style", "bold", "in group 'network'")
    assert str(exc) == "Style 'bold' already exists in group 'network'"


def test_invalid_manifest_field_message() -> None:
    exc = InvalidManifestFieldError("surface", "glass", "must be a surface class")
    assert str(exc) == "Invalid manifest field 'surface' value 'glass': must be a surface class"


def test_mapped_variant_delete_message() -> None:
    exc = MappedVariantDeleteError("battery", "battery-0", ("discharging-0", "charging-0"))
    message = str(exc)
    assert "battery-0" in message
    assert "discharging-0, charging-0" in message
    assert "retarget bar_mappings.states" in message


def test_icon_not_found_message() -> None:
    exc = IconNotFoundError("nope", Path("/icons.yaml"))
    assert str(exc) == "Icon 'nope' not found in /icons.yaml"


def test_template_not_found_message() -> None:
    exc = TemplateNotFoundError(Path("/t.svg"))
    assert str(exc) == "Template not found: /t.svg"


def test_missing_mapping_message() -> None:
    exc = MissingMappingError("unknown_color")
    assert str(exc) == "Placeholder '{{unknown_color}}' has no entry in color_mappings"


def test_color_scheme_key_not_found_message() -> None:
    exc = ColorSchemeKeyNotFoundError("k", "missing_key")
    expected = (
        "color_mappings entry for 'k' references color scheme key"
        " 'missing_key' which does not exist"
    )
    assert str(exc) == expected


def test_invalid_yaml_message() -> None:
    assert str(InvalidYamlError("YAML file not found: /x")) == "YAML file not found: /x"


def test_config_resolution_error_message() -> None:
    exc = ConfigResolutionError(
        "color_scheme",
        ("--color-scheme", "ICON_RENDERER__COLOR_SCHEME__PATH", "discovery"),
    )
    msg = str(exc)
    assert "color_scheme" in msg
    assert "--color-scheme" in msg
    assert "ICON_RENDERER__COLOR_SCHEME__PATH" in msg
    assert "discovery" in msg


def test_config_resolution_error_attributes() -> None:
    exc = ConfigResolutionError("templates_dir", ("--template-dir", "discovery"))
    assert exc.name == "templates_dir"
    assert exc.levers == ("--template-dir", "discovery")
