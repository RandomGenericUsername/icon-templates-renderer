from __future__ import annotations

from pydantic import BaseModel, field_validator


def _stringify_numeric_values(value: object) -> object:
    if not isinstance(value, dict):
        return value
    return {
        str(key): str(item)
        if isinstance(item, (int, float)) and not isinstance(item, bool)
        else item
        for key, item in value.items()
    }


class _StringMappingsModel(BaseModel):
    """Base for models carrying ``color_mappings``.

    YAML authors may write an ``OPACITY_*`` value as a quoted literal
    (``'0.5'``) or as an unquoted numeric scalar (``0.5``). Both mean the same
    numeric literal; normalize the numeric scalar to its text form so the rest
    of the pipeline sees the string value space roles already use.
    """

    color_mappings: dict[str, str] = {}

    @field_validator("color_mappings", mode="before")
    @classmethod
    def _stringify_numeric_values(cls, value: object) -> object:
        return _stringify_numeric_values(value)


class VariantSchema(_StringMappingsModel):
    name: str
    template: str
    output: str
    style: str | None = None


class IconGroupSchema(_StringMappingsModel):
    template_dir: str = "."
    output_dir: str = "."
    unsafe: bool = False
    styles: list[str] | None = None
    style_mappings: dict[str, dict[str, str]] = {}
    variants: list[VariantSchema]

    @field_validator("style_mappings", mode="before")
    @classmethod
    def _stringify_style_mapping_values(cls, value: object) -> object:
        if not isinstance(value, dict):
            return value
        return {key: _stringify_numeric_values(item) for key, item in value.items()}
