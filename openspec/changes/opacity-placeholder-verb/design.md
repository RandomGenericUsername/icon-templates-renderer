# Design: opacity placeholder authoring

## Decisions

1. **Extend `set-placeholder` instead of a sibling verb.** The work is the same
   shape-selection + attribute rewrite; a sibling would duplicate shape
   resolution, atomic writes and the analyze result. New flags are optional, so
   every existing `set-placeholder` invocation is byte-identical.
   Evidence: `src/icon_templates_renderer/cli/template.py:62-77`;
   `src/icon_templates_renderer/adapters/file_template_writer.py:56-77`.

2. **Family selects the attribute space; an explicit `--attr` must agree.**
   `COLOR_*`/`OTHER` may target `fill` or `stroke`; `OPACITY_*` and `--value`
   may target `fill-opacity`, `stroke-opacity` or `opacity`. A mismatch raises
   before the body is written. This prevents the old
   `fill="{{OPACITY_*}}"` bug. Defaults: inferred paint attribute for colour
   (unchanged), `fill-opacity` for opacity.
   Evidence: `domain/tokens.py` `token_family`, `parse_opacity_literal`;
   `domain/services.py` `_extract`.

3. **OPACITY attributes are add-or-replace; paint attributes stay
   replace-only.** An SVG may omit `fill-opacity` entirely (the dimmed-arc
   case), so the writer inserts it into the opening tag. `fill`/`stroke`
   keep the existing "attribute must exist" contract
   (`TemplatePaintAttributeError`) so COLOR behaviour does not change.
   The insertion scans the opening tag respecting quoted values, so a `>` in an
   attribute value is not mistaken for the tag end.

4. **`--value` reuses the renderer's literal grammar.** `parse_opacity_literal`
   is the single `0..1` grammar; an invalid literal raises
   `InvalidTemplateOpacityValueError` before `_atomic_write`. The authored
   spelling is preserved (`0.50` stays `0.50`), matching rendering.

5. **Analysis reports opacity separately.** `TemplateShape` gains optional
   `opacity_attr` / `opacity_placeholder` / `opacity_literal` fields (default
   `None`, so existing equality and JSON keys remain valid). One opacity
   attribute is reported per shape in the order `opacity`, `fill-opacity`,
   `stroke-opacity`; `classify` is templated when either the paint or opacity
   value is a placeholder. This keeps the bench's post-edit analyze truthful.

## Verification plan

- Writer suite: `uv run pytest tests/unit/adapters/test_file_template_writer.py -q`
  -> exit 0; add/replace/refusal/idempotence/XML-validity cases.
- Analysis suite: `uv run pytest tests/unit/domain/test_template_analysis.py -q`
  -> exit 0; opacity extraction + templated classification.
- CLI suite: `uv run pytest tests/test_template_cli_integration.py -q`
  -> exit 0; fill-opacity/stroke-opacity/opacity, numeric value, refusals.
- Full gates: `make gates && make build` -> exit 0.
