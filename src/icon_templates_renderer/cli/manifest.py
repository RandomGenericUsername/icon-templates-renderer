from __future__ import annotations

import json
from pathlib import Path

import typer

from icon_templates_renderer.adapters.icon_renderer import IconRenderer
from icon_templates_renderer.adapters.ruamel_mapping_writer import RuamelMappingWriter
from icon_templates_renderer.domain.exceptions import (
    IconRendererError,
    InvalidManifestFieldError,
)
from icon_templates_renderer.domain.manifest import SURFACE_CLASSES
from icon_templates_renderer.factory import CliDependencies

manifest_app = typer.Typer(
    help=(
        "Create, select and delete schema_major 2 icons.yaml rows"
        " (styles, categories, variants, surface styles)."
    )
)

GROUP_OPT: str = typer.Option(..., "--group", help="Icon group / category name")  # noqa: B008
SURFACE_OPT: str = typer.Option(  # noqa: B008
    ...,
    "--surface",
    help=f"Default surface class: {', '.join(SURFACE_CLASSES)}",
)
SERVES_OPT: list[str] | None = typer.Option(  # noqa: B008
    None,
    "--serves",
    help="Surface the group serves (repeatable; defaults to --surface)",
)
STYLE_OPT: str = typer.Option(..., "--style", help="Style on the group's styles axis")  # noqa: B008
TARGET_SURFACE_OPT: str = typer.Option(  # noqa: B008
    ...,
    "--surface",
    help=f"Surface whose style is selected: {', '.join(SURFACE_CLASSES)}",
)
SELECTED_STYLE_OPT: str | None = typer.Option(  # noqa: B008
    None,
    "--style",
    help="Declared style the surface renders (required unless --unset)",
)
TARGET_CATEGORY_OPT: str = typer.Option(  # noqa: B008
    ...,
    "--category",
    help="Consumer category whose drawing is selected: bar or panel",
)
CELL_OPT: str = typer.Option(  # noqa: B008
    ...,
    "--cell",
    help="Missing cell as '<state>/<style>'",
)
TARGET_STYLE_OPT: str | None = typer.Option(  # noqa: B008
    None,
    "--to",
    help="'not_drawn' or a declared style drawn for that state (required unless --unset)",
)
UNSET_OPT: bool = typer.Option(  # noqa: B008
    False,
    "--unset",
    help="Remove the surface's selection (falls back to the first declared style)",
)
VARIANT_OPT: str = typer.Option(..., "--variant", help="Variant row name")  # noqa: B008
TEMPLATE_OPT: str = typer.Option(  # noqa: B008
    ...,
    "--template",
    help="Template path relative to the group's template root",
)
OUTPUT_OPT: str = typer.Option(..., "--output", help="Rendered output file name")  # noqa: B008
STATE_OPT: str | None = typer.Option(  # noqa: B008
    None,
    "--state",
    help="State key the row draws (defaults to the variant name)",
)
MAPPING_OPT: list[str] | None = typer.Option(  # noqa: B008
    None,
    "--mapping",
    help="TOKEN=VALUE row token (repeatable; family-typed before writing)",
)
VOCABULARY_OPT: Path | None = typer.Option(  # noqa: B008
    None,
    "--vocabulary",
    help="Optional vocabulary.json: COLOR_* roles must be declared there",
)


def _parse_mappings(entries: list[str] | None) -> dict[str, str]:
    mappings: dict[str, str] = {}
    for entry in entries or []:
        token, separator, value = entry.partition("=")
        if not separator or not token.strip() or not value.strip():
            raise InvalidManifestFieldError("--mapping", entry, "expected TOKEN=VALUE")
        mappings[token.strip()] = value.strip()
    return mappings


def _load_vocabulary(path: Path | None) -> tuple[set[str] | None, set[tuple[str, str, str]] | None]:
    if path is None:
        return None, None
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InvalidManifestFieldError(
            "--vocabulary", str(path), f"must be a readable JSON document: {exc}"
        ) from None
    roles = data.get("roles") if isinstance(data, dict) else None
    if not isinstance(roles, list) or not all(isinstance(role, str) for role in roles):
        raise InvalidManifestFieldError(
            "--vocabulary", str(path), "must carry a `roles` list of strings"
        )
    raw_baseline = data.get("phase_a_legacy_baseline") if isinstance(data, dict) else None
    entries = raw_baseline.get("entries") if isinstance(raw_baseline, dict) else None
    baseline = {
        (str(entry.get("scope")), str(entry.get("token")), str(entry.get("value")))
        for entry in entries or []
        if isinstance(entry, dict)
    }
    return set(roles), baseline


def _apply(path: Path, new_text: str, message: str, deps: CliDependencies) -> None:
    IconRenderer._atomic_write(Path(path).resolve(), new_text)
    deps.output_adapter.message(message)


@manifest_app.command("add-group")
def add_group_command(
    ctx: typer.Context,
    manifest_file: Path = typer.Argument(..., help="Path to the icons YAML file"),  # noqa: B008
    group: str = GROUP_OPT,
    surface: str = SURFACE_OPT,
    serves: list[str] | None = SERVES_OPT,
    mapping: list[str] | None = MAPPING_OPT,
    vocabulary: Path | None = VOCABULARY_OPT,
) -> None:
    """Create a category row: surface + serves (its variants are added next)."""
    deps: CliDependencies = ctx.obj["deps"]
    try:
        path = Path(manifest_file).resolve()
        roles, baseline = _load_vocabulary(vocabulary)
        new_text = RuamelMappingWriter().add_group(
            path,
            group,
            surface,
            serves,
            _parse_mappings(mapping),
            roles=roles,
            baseline_keys=baseline,
        )
        resolved_serves = ", ".join(serves or [surface])
        _apply(
            path,
            new_text,
            f"Added group '{group}' (surface {surface}; serves {resolved_serves}) to"
            f" {manifest_file}.",
            deps,
        )
    except IconRendererError as exc:
        deps.output_adapter.error(exc)
        raise typer.Exit(code=1) from None


@manifest_app.command("add-style")
def add_style_command(
    ctx: typer.Context,
    manifest_file: Path = typer.Argument(..., help="Path to the icons YAML file"),  # noqa: B008
    group: str = GROUP_OPT,
    style: str = STYLE_OPT,
) -> None:
    """Declare a style on a group's styles axis."""
    deps: CliDependencies = ctx.obj["deps"]
    try:
        path = Path(manifest_file).resolve()
        new_text = RuamelMappingWriter().add_style(path, group, style)
        _apply(
            path, new_text, f"Added style '{style}' to group '{group}' in {manifest_file}.", deps
        )
    except IconRendererError as exc:
        deps.output_adapter.error(exc)
        raise typer.Exit(code=1) from None


@manifest_app.command("set-surface-style")
def set_surface_style_command(
    ctx: typer.Context,
    manifest_file: Path = typer.Argument(..., help="Path to the icons YAML file"),  # noqa: B008
    group: str = GROUP_OPT,
    surface: str = TARGET_SURFACE_OPT,
    style: str | None = SELECTED_STYLE_OPT,
    unset: bool = UNSET_OPT,
) -> None:
    """Select which declared style a served surface renders (or clear it)."""
    deps: CliDependencies = ctx.obj["deps"]
    try:
        if unset and style is not None:
            raise InvalidManifestFieldError(
                "--style", style, "cannot be combined with --unset"
            )
        if not unset and style is None:
            raise InvalidManifestFieldError(
                "--style", "", "is required unless --unset is passed"
            )
        path = Path(manifest_file).resolve()
        new_text = RuamelMappingWriter().set_surface_style(
            path, group, surface, style, unset=unset
        )
        if unset:
            message = (
                f"Removed surface_styles[{surface!r}] from group '{group}' in"
                f" {manifest_file}."
            )
        else:
            message = (
                f"Set surface_styles[{surface!r}] = {style!r} for group '{group}' in"
                f" {manifest_file}."
            )
        _apply(path, new_text, message, deps)
    except IconRendererError as exc:
        deps.output_adapter.error(exc)
        raise typer.Exit(code=1) from None



@manifest_app.command("set-category-style")
def set_category_style_command(
    ctx: typer.Context,
    manifest_file: Path = typer.Argument(..., help="Path to the icons YAML file"),  # noqa: B008
    group: str = GROUP_OPT,
    category: str = TARGET_CATEGORY_OPT,
    style: str | None = SELECTED_STYLE_OPT,
    unset: bool = UNSET_OPT,
) -> None:
    """Select which declared style a consumer category renders (or clear it)."""
    deps: CliDependencies = ctx.obj["deps"]
    try:
        if unset and style is not None:
            raise InvalidManifestFieldError(
                "--style", style, "cannot be combined with --unset"
            )
        if not unset and style is None:
            raise InvalidManifestFieldError(
                "--style", "", "is required unless --unset is passed"
            )
        path = Path(manifest_file).resolve()
        new_text = RuamelMappingWriter().set_category_style(
            path, group, category, style, unset=unset
        )
        if unset:
            message = (
                f"Removed category_styles[{category!r}] from group '{group}' in"
                f" {manifest_file}."
            )
        else:
            message = (
                f"Set category_styles[{category!r}] = {style!r} for group '{group}' in"
                f" {manifest_file}."
            )
        _apply(path, new_text, message, deps)
    except IconRendererError as exc:
        deps.output_adapter.error(exc)
        raise typer.Exit(code=1) from None


@manifest_app.command("set-default-style")
def set_default_style_command(
    ctx: typer.Context,
    manifest_file: Path = typer.Argument(..., help="Path to the icons YAML file"),  # noqa: B008
    group: str = GROUP_OPT,
    style: str | None = SELECTED_STYLE_OPT,
    unset: bool = UNSET_OPT,
) -> None:
    """Select the icon's default drawing (or clear it back to styles[0])."""
    deps: CliDependencies = ctx.obj["deps"]
    try:
        if unset and style is not None:
            raise InvalidManifestFieldError(
                "--style", style, "cannot be combined with --unset"
            )
        if not unset and style is None:
            raise InvalidManifestFieldError(
                "--style", "", "is required unless --unset is passed"
            )
        path = Path(manifest_file).resolve()
        new_text = RuamelMappingWriter().set_default_style(
            path, group, style, unset=unset
        )
        if unset:
            message = f"Removed default_style from group '{group}' in {manifest_file}."
        else:
            message = f"Set default_style = {style!r} for group '{group}' in {manifest_file}."
        _apply(path, new_text, message, deps)
    except IconRendererError as exc:
        deps.output_adapter.error(exc)
        raise typer.Exit(code=1) from None


@manifest_app.command("substitution-set")
def substitution_set_command(
    ctx: typer.Context,
    manifest_file: Path = typer.Argument(..., help="Path to the icons YAML file"),  # noqa: B008
    group: str = GROUP_OPT,
    cell: str = CELL_OPT,
    target: str = TARGET_STYLE_OPT,
) -> None:
    """Answer a missing '<state>/<style>' cell with a style or 'not_drawn'."""
    deps: CliDependencies = ctx.obj["deps"]
    try:
        path = Path(manifest_file).resolve()
        new_text = RuamelMappingWriter().set_substitution(path, group, cell, target)
        _apply(
            path,
            new_text,
            f"Set substitutions[{cell!r}] = {target!r} for group '{group}' in {manifest_file}.",
            deps,
        )
    except IconRendererError as exc:
        deps.output_adapter.error(exc)
        raise typer.Exit(code=1) from None


@manifest_app.command("substitution-unset")
def substitution_unset_command(
    ctx: typer.Context,
    manifest_file: Path = typer.Argument(..., help="Path to the icons YAML file"),  # noqa: B008
    group: str = GROUP_OPT,
    cell: str = CELL_OPT,
) -> None:
    """Clear a substitution: the cell prefills the default drawing again."""
    deps: CliDependencies = ctx.obj["deps"]
    try:
        path = Path(manifest_file).resolve()
        new_text = RuamelMappingWriter().set_substitution(path, group, cell, unset=True)
        _apply(
            path,
            new_text,
            f"Removed substitutions[{cell!r}] from group '{group}' in {manifest_file}.",
            deps,
        )
    except IconRendererError as exc:
        deps.output_adapter.error(exc)
        raise typer.Exit(code=1) from None


@manifest_app.command("add-variant")
def add_variant_command(
    ctx: typer.Context,
    manifest_file: Path = typer.Argument(..., help="Path to the icons YAML file"),  # noqa: B008
    group: str = GROUP_OPT,
    variant: str = VARIANT_OPT,
    template: str = TEMPLATE_OPT,
    output: str = OUTPUT_OPT,
    style: str | None = typer.Option(  # noqa: B008
        None, "--style", help="Style for the row (required when the group declares styles)"
    ),
    state: str | None = STATE_OPT,
    mapping: list[str] | None = MAPPING_OPT,
    vocabulary: Path | None = VOCABULARY_OPT,
) -> None:
    """Append one state x style variant row to an existing group."""
    deps: CliDependencies = ctx.obj["deps"]
    try:
        path = Path(manifest_file).resolve()
        roles, baseline = _load_vocabulary(vocabulary)
        new_text = RuamelMappingWriter().add_variant_row(
            path,
            group,
            variant,
            template,
            output,
            style,
            state,
            _parse_mappings(mapping),
            roles=roles,
            baseline_keys=baseline,
        )
        _apply(
            path,
            new_text,
            f"Added variant '{variant}' to group '{group}' in {manifest_file}.",
            deps,
        )
    except IconRendererError as exc:
        deps.output_adapter.error(exc)
        raise typer.Exit(code=1) from None


@manifest_app.command("delete-variant")
def delete_variant_command(
    ctx: typer.Context,
    manifest_file: Path = typer.Argument(..., help="Path to the icons YAML file"),  # noqa: B008
    group: str = GROUP_OPT,
    variant: str = VARIANT_OPT,
) -> None:
    """Delete a variant row unless bar_mappings.states selects it."""
    deps: CliDependencies = ctx.obj["deps"]
    try:
        path = Path(manifest_file).resolve()
        new_text = RuamelMappingWriter().delete_variant(path, group, variant)
        _apply(
            path,
            new_text,
            f"Deleted variant '{variant}' from group '{group}' in {manifest_file}.",
            deps,
        )
    except IconRendererError as exc:
        deps.output_adapter.error(exc)
        raise typer.Exit(code=1) from None
