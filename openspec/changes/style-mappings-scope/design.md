# Design: style-level color mappings (`style_mappings`)

## Decisions

1. **Style layer is data on `IconGroup`, selected by `Variant.style`.**
   `IconGroup.style_mappings` holds the per-style token maps and `Variant.style`
   names the layer to apply. `resolve_mappings` merges
   `vocab_defaults < group < style_mappings.get(variant.style) < variant`.
   Absent `style`/`style_mappings` yields an empty layer, preserving prior
   behavior. Evidence: `domain/models.py`.

2. **Same merge in the origin-reporting service.** `MappingResolutionService`
   accepts an optional `style_mappings` layer and reports
   `MappingOrigin.STYLE` (`"style"`) for entries that resolve there.
   Evidence: `domain/services.py`, `domain/enums.py`,
   `adapters/icon_renderer.py::mapping_show`.

3. **Writer stays a surgical Ruamel round-trip.** `set_mapping` / `unset_mapping`
   accept an optional `style` target. Style writes require the group to declare
   `styles` and the style to be one of them; unset drops an emptied style map
   and an emptied `style_mappings` map. Reserved ink is refused at style scope.
   Evidence: `adapters/ruamel_mapping_writer.py`, `ports/mapping_writer.py`.

4. **Loader parses and validates the style slice without changing legacy
   inputs.** Pydantic schema reads `styles`, `style_mappings` and
   `VariantSchema.style` (numeric opacity scalars are stringified like
   `color_mappings`). The loader validates style declarations, style keys,
   variant styles, token grammar, opacity range, color value shape and reserved
   surface ink. Missing keys are a no-op. Evidence:
   `adapters/schemas/icons_config_schema.py`,
   `adapters/yaml_icon_config_loader.py`, `domain/manifest.py`.

5. **CLI mutual exclusion is explicit.** `--style` with `--variant` exits 1
   with a named error before any write. Evidence: `cli/mapping.py`.

## Verification plan

- Writer suite: `uv run pytest tests/unit/adapters/test_ruamel_mapping_writer.py -q`.
- Domain/schema/loader suite: `uv run pytest tests/unit/domain tests/unit/adapters/schemas tests/unit/adapters/test_yaml_icon_config_loader.py -q`.
- CLI/integration suite: `uv run pytest tests/integration/test_mapping_set_integration.py tests/integration/test_mapping_unset_integration.py tests/integration/test_mapping_show_integration.py tests/unit/cli/test_commands.py -q`.
- Full gates: `make gates && make build`.
