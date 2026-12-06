# Design: mapping unset verb

## Decisions

1. **A sibling `mapping unset` verb, not a flag on `mapping set`.** `set`
   requires a `--token` value; `unset` has no value, so a flag would make one
   command carry two mutually exclusive request shapes. The sibling reuses the
   same `--icon` / `--variant` / `--placeholder` / `--dry-run` / `--diff`
   surface, so the workbench can swap the subcommand and drop `--token`.
   Evidence: `src/icon_templates_renderer/cli/mapping.py:67-110`;
   `src/icon_templates_renderer/ports/mapping_writer.py:8-18`.

2. **A missing entry is a named error, not a silent no-op.** The consumer sets
   a placeholder back to "computed — no pin" and needs to know the old pin was
   really removed; a typo in a group, variant or placeholder should be visible.
   Missing group raises `IconNotFoundError`, missing variant
   `VariantNotFoundError`, and a missing placeholder key a new
   `MappingEntryNotFoundError`. All raise before `_dump`, so the source file is
   byte-identical. Idempotent no-op was considered and rejected.

3. **Delete the key through the existing Ruamel round-trip.** Reuse `_load` /
   `_dump`, which already preserves comments, key order, quotes and indentation
   and avoids re-wrapping long scalars. No whole-file reformat.
   Evidence: `src/icon_templates_renderer/adapters/ruamel_mapping_writer.py:467-489`.

4. **Drop an emptied `color_mappings` map at either scope.** The corpus leaves
   an absent optional map rather than `color_mappings: {}`; after deleting the
   last entry the key is removed. This matches the variant rule the consumer
   asked for and keeps group output in the same canonical shape.

5. **No color-scheme requirement.** Unlike `set`, unset validates no token, so
   `mapping_unset` does not load the palette. `--dry-run` and `--diff` are the
   same compute/diff/write sequence as `mapping set`
   (`src/icon_templates_renderer/adapters/icon_renderer.py:202-228`).

## Verification plan

- Writer suite: `uv run pytest tests/unit/adapters/test_ruamel_mapping_writer.py -q`
  -> exit 0; group removal, variant-only removal, emptied-map drop, unknown
  group/variant/placeholder, comments/order untouched, round-trip.
- Renderer/CLI suite:
  `uv run pytest tests/unit/adapters/test_icon_renderer.py tests/integration/test_mapping_unset_integration.py -q`
  -> exit 0; dry-run/diff, byte-identical refusals, version flag.
- Full gates: `make gates && make build` -> exit 0.
