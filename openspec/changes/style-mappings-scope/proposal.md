# Proposal: style-level color mappings (`style_mappings`)

## Why

`dotfiles-assets` v2.1.0 (schema_major 3) adds the optional group key
`style_mappings: {<style>: {TOKEN: value}}`, a persistent style-level token
layer between group `color_mappings` and variant `color_mappings`
(`dotfiles-assets/icons/schema.json` `shape.group_entry.style_mappings` and
`shape.merge_order`). `itr` currently has no way to write, unset, resolve or
report that layer: `mapping set`/`unset` understand only group and variant
scopes, `MappingOrigin` has only vocabulary/group/variant, and the config
schema ignores `styles`, variant `style` and group `style_mappings`.

## What

- `itr mapping set ICONS --icon GROUP --style STYLE --placeholder P --token V`
  writes `GROUP.style_mappings[STYLE][P] = V`.
- `itr mapping unset ICONS --icon GROUP --style STYLE --placeholder P` removes
  it, dropping empty style maps and an empty `style_mappings` map.
- `--style` and `--variant` are mutually exclusive; a style must be declared in
  the group's `styles`; `COLOR_FOREGROUND` / `COLOR_JOIN` are refused at style
  scope.
- `mapping show` reports origin `style`; merge is
  `defaults < group < style_mappings[variant.style] < variant`.
- Loader/schema parse `styles`, `style_mappings`, variant `style` and validate
  style keys, token families/values and reserved ink. Absent keys remain a
  no-op.
- Renderer resolution uses the same merge automatically.

## Out of scope

- Assets schema/validator/corpus changes (already shipped in dotfiles-assets
  v2.1.0).
- Dead-pin/restatement validation beyond the named CLI rules.
- Workbench engine/UI changes (`ags-icme`) and runtime projection
  (`dotfiles-runtime`), which consume this tag in later slices.
- No container mode, subprocess to other CLIs, or new runtime dependencies.

## Evidence / Verify

- Gap: `src/icon_templates_renderer/cli/mapping.py:68-153`;
  `src/icon_templates_renderer/domain/models.py:26-53`;
  `src/icon_templates_renderer/domain/services.py:61-100`;
  `src/icon_templates_renderer/adapters/schemas/icons_config_schema.py:1-40`.
- Contract: `dotfiles-assets` tag `v2.1.0`, `icons/schema.json`
  `shape.group_entry.style_mappings` / `shape.merge_order`.
- Verify: `make gates` -> exit 0; targeted mapping/style tests pass.
