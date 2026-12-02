# Proposal: opacity placeholder authoring

## Why

The Icon Workbench can add a `COLOR_*` placeholder to a shape, but it cannot
add an opacity placeholder to a dimmed element. `itr template set-placeholder`
only rewrites the shape's inferred paint attribute (`fill` or `stroke`), so an
`{{OPACITY_*}}` name lands in a colour attribute and renders invalid art.

Evidence: `src/icon_templates_renderer/adapters/file_template_writer.py:56-77`
(the only write target is `shape.paint_attr`); the pre-change CLI test
`tests/test_template_cli_integration.py::TestSetPlaceholderIntegration::test_opacity_family_name_accepted`
asserted `fill="{{OPACITY_BAR_1}}"`.

The consumer's manifest program needs the bench to author a token on
`fill-opacity` / `stroke-opacity` / `opacity`, and a validated numeric literal
where no token is wanted.

## What

Extend the existing verb (additive flags; the existing invocation is unchanged):

```console
itr template set-placeholder SVG --shape N --name COLOR_X [--attr fill|stroke]
itr template set-placeholder SVG --shape N --name OPACITY_X \
                                  [--attr fill-opacity|stroke-opacity|opacity]
itr template set-placeholder SVG --shape N --value 0.5 \
                                  [--attr fill-opacity|stroke-opacity|opacity]
```

- `COLOR_*` (and every non-`OPACITY_*` name) keeps the old target: the shape's
  inferred `fill`/`stroke`, or an explicit `--attr fill|stroke`.
- `OPACITY_*` defaults to `fill-opacity`, or the chosen opacity attribute.
- `--value` writes a numeric literal in `[0, 1]` to an opacity attribute.
- A token whose family does not match the chosen attribute is refused before
  any write; the file stays byte-identical.
- A missing opacity attribute is added to the shape's opening tag; an existing
  one is replaced. Re-running the edit is a no-op byte-for-byte.
- `template analyze` reports the selected opacity attribute, its placeholder or
  literal, and classifies a shape with only an opacity placeholder as
  templated.

## Out of scope

- Rendering changes: `{{OPACITY_*}}` already resolves to a numeric literal
  (`src/icon_templates_renderer/domain/services.py` `PlaceholderSubstitutionService`).
- Editing `color_mappings` / the icons YAML (`mapping set` owns that).
- The invocation contract version / `--version` string.
- Consumer pins.

## Evidence / Verify

- Gap: `src/icon_templates_renderer/adapters/file_template_writer.py:56-77` +
  `src/icon_templates_renderer/domain/services.py` `_extract` (only paint).
- Required value grammar: `src/icon_templates_renderer/domain/tokens.py`
  `parse_opacity_literal` (strict numeric literal, `0..1`).
- Verify: `uv run pytest tests/unit/adapters/test_file_template_writer.py
  tests/unit/domain/test_template_analysis.py tests/test_template_cli_integration.py -q`
  -> exit 0; `make gates` -> exit 0.
