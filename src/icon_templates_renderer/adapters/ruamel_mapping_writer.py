from __future__ import annotations

import difflib
import re
from io import StringIO
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap

from icon_templates_renderer.domain.exceptions import (
    DuplicateManifestEntryError,
    IconNotFoundError,
    InvalidManifestFieldError,
    InvalidYamlError,
    MappedVariantDeleteError,
    MappingEntryNotFoundError,
    UnknownPlaceholderError,
    VariantNotFoundError,
)
from icon_templates_renderer.domain.manifest import (
    RESERVED_INK_TOKENS,
    validate_group_name,
    validate_output_name,
    validate_serves,
    validate_state_name,
    validate_style_name,
    validate_surface,
    validate_template_path,
    validate_token_map,
    validate_variant_name,
)

_INDENT_RE = re.compile(r"^( +)\S")


def _infer_indent(text: str) -> int:
    """Infer the mapping indent width from the file; fall back to 2."""
    widths = {
        match.group(1).__len__()
        for line in text.splitlines()
        if (match := _INDENT_RE.match(line)) is not None
    }
    widths.discard(0)
    return min(widths) if widths else 2


class RuamelMappingWriter:
    """Surgical comment-preserving YAML edits for color_mappings.

    Round-trip load/dump preserves comments, key order, quoting, and the
    indentation of existing nodes; inferred indent settings apply only to
    newly created ``color_mappings`` blocks.
    """

    def set_mapping(
        self,
        yaml_path: Path,
        group: str,
        variant: str | None,
        placeholder: str,
        token: str,
        style: str | None = None,
    ) -> str:
        if variant is not None and style is not None:
            raise InvalidManifestFieldError(
                "style", style, "cannot be combined with --variant"
            )
        data, yaml = self._load(yaml_path)
        if group not in data:
            raise IconNotFoundError(group, yaml_path)
        group_node = data[group]
        if group_node is None:
            group_node = CommentedMap()
            data[group] = group_node
        if not isinstance(group_node, dict):
            raise InvalidYamlError(f"Icon '{group}' must be a mapping in {yaml_path}")
        if style is not None:
            if placeholder in RESERVED_INK_TOKENS:
                raise InvalidManifestFieldError(
                    f"style_mappings[{style!r}].{placeholder}",
                    token,
                    "is a reserved surface-ink token (COLOR_FOREGROUND/COLOR_JOIN) and"
                    " is never pinnable at style level",
                )
            style_map = self._style_mapping_map(group_node, group, style, yaml_path)
            style_map[placeholder] = token
            return self._dump(data, yaml)
        target: dict[str, Any] = group_node
        if variant is not None:
            target = self._find_variant(group_node, group, variant, yaml_path)
        mappings = target.get("color_mappings")
        if mappings is None:
            mappings = CommentedMap()
            target["color_mappings"] = mappings
        if not isinstance(mappings, dict):
            raise InvalidYamlError(f"'color_mappings' must be a mapping in {yaml_path}")
        mappings[placeholder] = token
        return self._dump(data, yaml)

    def unset_mapping(
        self,
        yaml_path: Path,
        group: str,
        variant: str | None,
        placeholder: str,
        style: str | None = None,
    ) -> str:
        """Remove one color-mapping pin, dropping a map emptied by the edit."""
        if variant is not None and style is not None:
            raise InvalidManifestFieldError(
                "style", style, "cannot be combined with --variant"
            )
        data, yaml = self._load(yaml_path)
        group_node = self._require_group(data, group, yaml_path)
        if style is not None:
            self._require_declared_style(group_node, group, style, yaml_path)
            style_mappings = group_node.get("style_mappings")
            if style_mappings is None:
                raise MappingEntryNotFoundError(
                    placeholder, group, yaml_path=yaml_path, style=style
                )
            if not isinstance(style_mappings, dict):
                raise InvalidYamlError(
                    f"'style_mappings' must be a mapping in {yaml_path}"
                )
            style_map = style_mappings.get(style)
            if style_map is None:
                raise MappingEntryNotFoundError(
                    placeholder, group, yaml_path=yaml_path, style=style
                )
            if not isinstance(style_map, dict):
                raise InvalidYamlError(
                    f"'style_mappings[{style!r}]' must be a mapping in {yaml_path}"
                )
            if placeholder not in style_map:
                raise MappingEntryNotFoundError(
                    placeholder, group, yaml_path=yaml_path, style=style
                )
            del style_map[placeholder]
            if not style_map:
                del style_mappings[style]
            if not style_mappings:
                del group_node["style_mappings"]
            return self._dump(data, yaml)
        target: dict[str, Any] = group_node
        if variant is not None:
            target = self._find_variant(group_node, group, variant, yaml_path)
        mappings = target.get("color_mappings")
        if mappings is None:
            raise MappingEntryNotFoundError(placeholder, group, variant, yaml_path)
        if not isinstance(mappings, dict):
            raise InvalidYamlError(f"'color_mappings' must be a mapping in {yaml_path}")
        if placeholder not in mappings:
            raise MappingEntryNotFoundError(placeholder, group, variant, yaml_path)
        del mappings[placeholder]
        if not mappings:
            del target["color_mappings"]
        return self._dump(data, yaml)

    def _style_mapping_map(
        self,
        group_node: dict[str, Any],
        group: str,
        style: str,
        yaml_path: Path,
    ) -> dict[str, Any]:
        self._require_declared_style(group_node, group, style, yaml_path)
        style_mappings = group_node.get("style_mappings")
        if style_mappings is None:
            style_mappings = CommentedMap()
            self._insert_before(group_node, "variants", "style_mappings", style_mappings)
        elif not isinstance(style_mappings, dict):
            raise InvalidYamlError(f"'style_mappings' must be a mapping in {yaml_path}")
        style_map = style_mappings.get(style)
        if style_map is None:
            style_map = CommentedMap()
            style_mappings[style] = style_map
        elif not isinstance(style_map, dict):
            raise InvalidYamlError(f"'style_mappings[{style!r}]' must be a mapping in {yaml_path}")
        return style_map

    @staticmethod
    def _require_declared_style(
        group_node: dict[str, Any], group: str, style: str, yaml_path: Path
    ) -> None:
        styles = group_node.get("styles")
        if styles is None:
            raise InvalidManifestFieldError(
                "style",
                style,
                f"is not declared by group '{group}': the group declares no `styles` axis",
            )
        if not isinstance(styles, list):
            raise InvalidYamlError(f"'styles' must be a list in {yaml_path}")
        declared = [str(item) for item in styles]
        if style not in declared:
            raise InvalidManifestFieldError(
                "style",
                style,
                f"is not declared by group '{group}' ({', '.join(declared)})",
            )

    def set_default(self, yaml_path: Path, placeholder: str, token: str) -> str:
        data, yaml = self._load(yaml_path)
        defaults = data.get("defaults") if isinstance(data, dict) else None
        if not isinstance(defaults, dict):
            raise InvalidYamlError(
                f"Vocabulary file must contain a 'defaults' mapping: {yaml_path}"
            )
        if placeholder not in defaults:
            raise UnknownPlaceholderError(placeholder, yaml_path)
        defaults[placeholder] = token
        return self._dump(data, yaml)

    def add_variant(
        self,
        yaml_path: Path,
        group: str,
        variant: str,
        template: str,
        output: str,
    ) -> str:
        data, yaml = self._load(yaml_path)
        group_node = data.get(group)
        if group_node is None:
            group_node = CommentedMap()
            data[group] = group_node
        if not isinstance(group_node, dict):
            raise InvalidYamlError(f"Icon '{group}' must be a mapping in {yaml_path}")
        variants = group_node.get("variants")
        if variants is None:
            variants = []
            group_node["variants"] = variants
        if not isinstance(variants, list):
            raise InvalidYamlError(f"'variants' must be a list in {yaml_path}")
        for entry in variants:
            if isinstance(entry, dict) and entry.get("name") == variant:
                raise InvalidYamlError(f"Variant '{variant}' already exists in {yaml_path}")
        variants.append(CommentedMap({"name": variant, "template": template, "output": output}))
        return self._dump(data, yaml)

    def add_group(
        self,
        yaml_path: Path,
        group: str,
        surface: str,
        serves: list[str] | None = None,
        mappings: dict[str, str] | None = None,
        *,
        roles: set[str] | None = None,
        baseline_keys: set[tuple[str, str, str]] | None = None,
    ) -> str:
        """Append a category row (``surface`` + ``serves``) with no variants yet."""
        data, yaml = self._load(yaml_path)
        validate_group_name(group)
        validate_surface(surface)
        resolved_serves = validate_serves(surface, serves)
        resolved_mappings = validate_token_map(
            mappings, scope=group, roles=roles, baseline_keys=baseline_keys
        )
        if group in data:
            raise DuplicateManifestEntryError("Group", group, f"in {yaml_path}")
        entry = CommentedMap()
        entry["surface"] = surface
        entry["serves"] = list(resolved_serves)
        if resolved_mappings:
            entry["color_mappings"] = CommentedMap(resolved_mappings)
        entry["variants"] = []
        data[group] = entry
        return self._dump(data, yaml)

    def add_style(self, yaml_path: Path, group: str, style: str) -> str:
        """Declare a style on a group, keeping an unstyled group's rows valid."""
        data, yaml = self._load(yaml_path)
        validate_style_name(style)
        group_node = self._require_group(data, group, yaml_path)
        styles = group_node.get("styles")
        if styles is None:
            missing_states = self._states_missing_rows(group_node)
            if missing_states:
                raise InvalidManifestFieldError(
                    "styles",
                    style,
                    f"group '{group}' has a bar_mappings.states table keyed differently"
                    f" from the state(s) its rows draw ({', '.join(missing_states)});"
                    " styling it would leave those states unselected",
                )
            styles = ["default"] if style == "default" else ["default", style]
            self._insert_before(group_node, "variants", "styles", styles)
            variants = group_node.get("variants")
            if isinstance(variants, list):
                for entry in variants:
                    if isinstance(entry, dict) and "style" not in entry:
                        entry["style"] = "default"
            return self._dump(data, yaml)
        if not isinstance(styles, list):
            raise InvalidYamlError(f"'styles' must be a list in {yaml_path}")
        if style in styles:
            raise DuplicateManifestEntryError("Style", style, f"in group '{group}'")
        styles.append(style)
        return self._dump(data, yaml)

    def set_category_style(
        self,
        yaml_path: Path,
        group: str,
        category: str,
        style: str | None = None,
        *,
        unset: bool = False,
    ) -> str:
        """Select the style a consumer category renders (``category_styles``).

        A place's drawing follows where it lives: ``bar`` (the wallpaper band)
        or ``panel`` (glass). ``style`` must be declared by the group; with
        ``unset`` the override is removed (the category falls back to
        ``default_style``, else ``styles[0]``) and the map is dropped when the
        last entry goes.
        """
        data, yaml = self._load(yaml_path)
        group_node = self._require_group(data, group, yaml_path)
        if category not in ("bar", "panel"):
            raise InvalidManifestFieldError(
                "category", category, "must be 'bar' or 'panel'"
            )
        declared_styles = self._declared_styles(group_node, group, yaml_path)
        if not unset and style is not None and style not in declared_styles:
            raise InvalidManifestFieldError(
                "style",
                style,
                f"is not declared by group '{group}' ({', '.join(declared_styles)})",
            )

        target = group_node.get("category_styles")
        if target is not None and not isinstance(target, dict):
            raise InvalidYamlError(f"'category_styles' must be a mapping in {yaml_path}")

        if unset:
            if target is None or category not in target:
                if target is not None and not target:
                    del group_node["category_styles"]
                    return self._dump(data, yaml)
                return yaml_path.read_text(encoding="utf-8")
            del target[category]
            if not target:
                del group_node["category_styles"]
            return self._dump(data, yaml)

        if target is None:
            target = {}
            group_node["category_styles"] = target
        target[category] = style
        return self._dump(data, yaml)

    def set_default_style(
        self,
        yaml_path: Path,
        group: str,
        style: str | None = None,
        *,
        unset: bool = False,
    ) -> str:
        """Select the icon's default drawing (``default_style``).

        Every icon has a default drawing; the bar and panel rows can override
        it. With ``unset`` the key is removed and the schema fallback
        (``styles[0]``) applies again.
        """
        data, yaml = self._load(yaml_path)
        group_node = self._require_group(data, group, yaml_path)
        if unset:
            if "default_style" not in group_node:
                return yaml_path.read_text(encoding="utf-8")
            del group_node["default_style"]
            return self._dump(data, yaml)
        declared_styles = self._declared_styles(group_node, group, yaml_path)
        if style is None or style not in declared_styles:
            raise InvalidManifestFieldError(
                "style",
                style or "",
                f"is not declared by group '{group}' ({', '.join(declared_styles)})",
            )
        group_node["default_style"] = style
        return self._dump(data, yaml)

    def set_substitution(
        self,
        yaml_path: Path,
        group: str,
        cell: str,
        target: str | None = None,
        *,
        unset: bool = False,
    ) -> str:
        """Answer a missing ``<state>/<style>`` cell (``substitutions``).

        ``target`` is ``not_drawn`` (the honest empty) or a declared style
        drawn for that state. With ``unset`` the entry is removed (the cell
        prefills the default drawing again).
        """
        data, yaml = self._load(yaml_path)
        group_node = self._require_group(data, group, yaml_path)
        state, sep, style = cell.partition("/")
        if not sep or not state or not style or "/" in style:
            raise InvalidManifestFieldError(
                "cell", cell, "must be '<state>/<style>'"
            )
        declared_styles = self._declared_styles(group_node, group, yaml_path)
        if style not in declared_styles:
            raise InvalidManifestFieldError(
                "style",
                style,
                f"is not declared by group '{group}' ({', '.join(declared_styles)})",
            )
        if not unset:
            if target is None:
                raise InvalidManifestFieldError(
                    "target", "", "is required unless --unset is passed"
                )
            if target != "not_drawn" and target not in declared_styles:
                raise InvalidManifestFieldError(
                    "target",
                    target,
                    f"must be 'not_drawn' or a declared style ({', '.join(declared_styles)})",
                )

        existing = group_node.get("substitutions")
        if existing is not None and not isinstance(existing, dict):
            raise InvalidYamlError(f"'substitutions' must be a mapping in {yaml_path}")

        if unset:
            if existing is None or cell not in existing:
                if existing is not None and not existing:
                    del group_node["substitutions"]
                    return self._dump(data, yaml)
                return yaml_path.read_text(encoding="utf-8")
            del existing[cell]
            if not existing:
                del group_node["substitutions"]
            return self._dump(data, yaml)

        if existing is None:
            existing = {}
            group_node["substitutions"] = existing
        existing[cell] = target
        return self._dump(data, yaml)

    def set_surface_style(
        self,
        yaml_path: Path,
        group: str,
        surface: str,
        style: str | None = None,
        *,
        unset: bool = False,
    ) -> str:
        """Select the style a surface renders (``surface_styles[surface]``).

        ``surface`` must be one the group serves and ``style`` one the group
        declares; any declared style is selectable on any served surface. With
        ``unset`` the entry is removed (the surface falls back to ``styles[0]``)
        and the map itself is removed when the last entry goes.
        """
        data, yaml = self._load(yaml_path)
        group_node = self._require_group(data, group, yaml_path)
        validate_surface(surface)
        declared_styles = self._declared_styles(group_node, group, yaml_path)
        served = self._served_surfaces(group_node, yaml_path)
        if surface not in served:
            raise InvalidManifestFieldError(
                "surface",
                surface,
                f"is not a served surface of group '{group}' ({', '.join(served)})",
            )

        target = group_node.get("surface_styles")
        if target is not None and not isinstance(target, dict):
            raise InvalidYamlError(f"'surface_styles' must be a mapping in {yaml_path}")

        if unset:
            if target is None:
                if "surface_styles" in group_node:
                    # `surface_styles:` with no entries is an empty optional map.
                    del group_node["surface_styles"]
                    return self._dump(data, yaml)
                # Idempotent: an absent entry is already the fallback state.
                return yaml_path.read_text(encoding="utf-8")
            if surface not in target:
                if not target:
                    del group_node["surface_styles"]
                    return self._dump(data, yaml)
                # Idempotent: the map holds other surfaces only.
                return yaml_path.read_text(encoding="utf-8")
            del target[surface]
            if not target:
                del group_node["surface_styles"]
            return self._dump(data, yaml)

        if style is None:
            raise InvalidManifestFieldError(
                "style", "", "is required unless --unset is passed"
            )
        validate_style_name(style)
        if style not in declared_styles:
            raise InvalidManifestFieldError(
                "style",
                style,
                f"is not a declared style of group '{group}'"
                f" ({', '.join(declared_styles)})",
            )
        if target is None:
            target = CommentedMap()
            if "surface_styles" in group_node:
                group_node["surface_styles"] = target
            else:
                self._insert_before_any(
                    group_node, ("color_mappings", "variants"), "surface_styles", target
                )
        target[surface] = style
        return self._dump(data, yaml)

    @staticmethod
    def _declared_styles(
        group_node: dict[str, Any], group: str, yaml_path: Path
    ) -> tuple[str, ...]:
        styles = group_node.get("styles")
        if styles is None:
            raise InvalidManifestFieldError(
                "styles",
                "",
                f"group '{group}' declares no styles axis; surface_styles needs a"
                " style to select",
            )
        if not isinstance(styles, list):
            raise InvalidYamlError(f"'styles' must be a list in {yaml_path}")
        if not styles:
            raise InvalidManifestFieldError(
                "styles",
                "",
                f"group '{group}' declares an empty styles axis; surface_styles needs"
                " a style to select",
            )
        return tuple(str(item) for item in styles)

    @staticmethod
    def _served_surfaces(group_node: dict[str, Any], yaml_path: Path) -> tuple[str, ...]:
        serves = group_node.get("serves")
        if serves is None:
            surface = group_node.get("surface")
            return (surface,) if isinstance(surface, str) else ()
        if not isinstance(serves, list):
            raise InvalidYamlError(f"'serves' must be a list in {yaml_path}")
        return tuple(str(item) for item in serves)

    def add_variant_row(
        self,
        yaml_path: Path,
        group: str,
        variant: str,
        template: str,
        output: str,
        style: str | None = None,
        state: str | None = None,
        mappings: dict[str, str] | None = None,
        *,
        roles: set[str] | None = None,
        baseline_keys: set[tuple[str, str, str]] | None = None,
    ) -> str:
        """Append one ``state x style`` variant row to an existing group."""
        data, yaml = self._load(yaml_path)
        validate_variant_name(variant)
        validate_template_path(template)
        validate_output_name(output)
        group_node = self._require_group(data, group, yaml_path)
        styles = group_node.get("styles")
        if styles is not None and not isinstance(styles, list):
            raise InvalidYamlError(f"'styles' must be a list in {yaml_path}")
        declared_styles = list(styles or [])
        if declared_styles:
            if style is None:
                raise InvalidManifestFieldError(
                    "style",
                    "",
                    f"is required because group '{group}' declares styles {declared_styles!r}",
                )
            validate_style_name(style)
            if style not in declared_styles:
                raise InvalidManifestFieldError(
                    "style",
                    style,
                    f"is not declared in group '{group}' styles {declared_styles!r}",
                )
        else:
            if style is not None:
                raise InvalidManifestFieldError(
                    "style",
                    style,
                    f"group '{group}' declares no styles axis",
                )
        effective_state = validate_state_name(state if state is not None else variant)
        default_style = declared_styles[0] if declared_styles else "default"
        cell_style = style if style is not None else default_style
        resolved_mappings = validate_token_map(
            mappings, scope=f"{group}/{variant}", roles=roles, baseline_keys=baseline_keys
        )

        variants = group_node.get("variants")
        if variants is None:
            variants = []
            group_node["variants"] = variants
        if not isinstance(variants, list):
            raise InvalidYamlError(f"'variants' must be a list in {yaml_path}")
        for entry in variants:
            if isinstance(entry, dict) and entry.get("name") == variant:
                raise DuplicateManifestEntryError("Variant", variant, f"in group '{group}'")
        for entry in variants:
            if not isinstance(entry, dict):
                continue
            entry_state = entry.get("state", entry.get("name"))
            entry_style = entry.get("style", default_style)
            if (entry_state, entry_style) == (effective_state, cell_style):
                raise DuplicateManifestEntryError(
                    "Variant cell",
                    f"({effective_state}, {cell_style})",
                    f"in group '{group}'",
                )
        row = CommentedMap({"name": variant})
        if state is not None or declared_styles:
            row["state"] = effective_state
        if style is not None:
            row["style"] = style
        row["template"] = template
        row["output"] = output
        if resolved_mappings:
            row["color_mappings"] = CommentedMap(resolved_mappings)
        variants.append(row)
        return self._dump(data, yaml)

    def delete_variant(self, yaml_path: Path, group: str, variant: str) -> str:
        """Remove a variant row unless ``bar_mappings.states`` maps a state to it."""
        data, yaml = self._load(yaml_path)
        group_node = self._require_group(data, group, yaml_path)
        variants = group_node.get("variants")
        if not isinstance(variants, list):
            raise InvalidYamlError(f"'variants' must be a list in {yaml_path}")
        index = next(
            (
                position
                for position, entry in enumerate(variants)
                if isinstance(entry, dict) and entry.get("name") == variant
            ),
            None,
        )
        if index is None:
            raise VariantNotFoundError(variant, group)
        mapped = self._mapped_states(group_node, variant)
        if mapped:
            raise MappedVariantDeleteError(group, variant, mapped)
        del variants[index]
        return self._dump(data, yaml)

    @staticmethod
    def _states_missing_rows(group_node: dict[str, Any]) -> list[str]:
        bar_mappings = group_node.get("bar_mappings")
        if not isinstance(bar_mappings, dict):
            return []
        states = bar_mappings.get("states")
        if not isinstance(states, dict) or not states:
            return []
        variants = group_node.get("variants")
        if not isinstance(variants, list):
            return []
        missing: list[str] = []
        for entry in variants:
            if not isinstance(entry, dict):
                continue
            state = str(entry.get("state", entry.get("name")))
            if state not in states and state not in missing:
                missing.append(state)
        return missing

    @staticmethod
    def _mapped_states(group_node: dict[str, Any], variant: str) -> tuple[str, ...]:
        bar_mappings = group_node.get("bar_mappings")
        if not isinstance(bar_mappings, dict):
            return ()
        states = bar_mappings.get("states")
        if not isinstance(states, dict):
            return ()
        return tuple(sorted(str(key) for key, value in states.items() if value == variant))

    @staticmethod
    def _require_group(data: dict[str, Any], group: str, yaml_path: Path) -> dict[str, Any]:
        group_node = data.get(group)
        if group_node is None:
            raise IconNotFoundError(group, yaml_path)
        if not isinstance(group_node, dict):
            raise InvalidYamlError(f"Icon '{group}' must be a mapping in {yaml_path}")
        return group_node

    @staticmethod
    def _insert_before(node: dict[str, Any], before: str, key: str, value: Any) -> None:
        if before in node:
            node.insert(list(node.keys()).index(before), key, value)
        else:
            node[key] = value

    @staticmethod
    def _insert_before_any(
        node: dict[str, Any], before: tuple[str, ...], key: str, value: Any
    ) -> None:
        for candidate in before:
            if candidate in node:
                node.insert(list(node.keys()).index(candidate), key, value)
                return
        node[key] = value

    def diff(self, yaml_path: Path, new_text: str) -> str:
        old_text = yaml_path.read_text(encoding="utf-8")
        if old_text == new_text:
            return ""
        return "".join(
            difflib.unified_diff(
                old_text.splitlines(keepends=True),
                new_text.splitlines(keepends=True),
                fromfile=str(yaml_path),
                tofile=str(yaml_path),
            )
        )

    def _load(self, yaml_path: Path) -> tuple[dict[str, Any], YAML]:
        try:
            text = yaml_path.read_text(encoding="utf-8")
        except OSError:
            raise InvalidYamlError(f"YAML file not found: {yaml_path}") from None
        yaml = YAML(typ="rt")
        yaml.preserve_quotes = True
        data = yaml.load(text)
        if data is None:
            raise InvalidYamlError(f"YAML file is empty: {yaml_path}")
        if not isinstance(data, dict):
            raise InvalidYamlError(f"YAML file must contain a mapping: {yaml_path}")
        mapping_indent = _infer_indent(text)
        yaml.indent(mapping=mapping_indent, sequence=mapping_indent * 2, offset=mapping_indent)
        # Never re-wrap long scalars: the emitter default folds lines near
        # 80 columns, which would reformat unrelated entries on every write.
        yaml.width = 1_000_000
        return data, yaml

    def _dump(self, data: dict[str, Any], yaml: YAML) -> str:
        buffer = StringIO()
        yaml.dump(data, buffer)
        return buffer.getvalue()

    @staticmethod
    def _find_variant(
        group_node: dict[str, Any], group: str, variant: str, yaml_path: Path
    ) -> dict[str, Any]:
        variants = group_node.get("variants")
        if not isinstance(variants, list):
            raise VariantNotFoundError(variant, group)
        for entry in variants:
            if isinstance(entry, dict) and entry.get("name") == variant:
                return entry
        raise VariantNotFoundError(variant, group)
