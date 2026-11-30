# Design: surface style selection verb

## Decisions

1. **A `manifest` verb, not a `mapping` verb.** `surface_styles` is a group row
   shape (schema_major 2), the same family as `add-style` / `add-variant`.
   `mapping` owns token values. Adding `set-surface-style` to the existing
   `manifest` sub-app keeps every existing verb byte-for-byte unchanged.
   Evidence: `src/icon_templates_renderer/cli/main.py:107-109`;
   `src/icon_templates_renderer/cli/manifest.py`.

2. **`RuamelMappingWriter.set_surface_style` returns text; the CLI writes
   atomically.** This mirrors the v0.4.0 row verbs: validation happens before
   `_dump`, so a refusal raises before `IconRenderer._atomic_write` and the file
   is untouched. Evidence: `adapters/ruamel_mapping_writer.py`
   (`add_group`/`add_style`/`delete_variant`); `cli/manifest.py` `_apply`.

3. **The writer owns the four validations.** Group exists
   (`_require_group`), the group declares a non-empty `styles` list, `SURFACE`
   is in `serves` (or is the group's `surface` when `serves` is absent), and
   `STYLE` is a declared style. This keeps the rule testable without a CLI and
   makes any refusal happen before text is produced.

4. **No row-placement check.** The corrected v1.1.1 contract makes the map a
   pure surface -> declared-style selector: any declared style is legal on any
   served surface. The v1.1.0 validator's "the selected style's rows sit on that
   surface" and "the default surface selects `styles[0]`" checks are not
   enforced. Evidence: request contract for v1.1.1; current v1.1.0 checker
   `dotfiles-assets/scripts/validate-icons.py:1018-1049` (the rules being
   retired).

5. **`--unset` removes the last entry's map too.** An empty `surface_styles`
   mapping is invalid in the v1.1.0 corpus and the map is optional in v1.1.1,
   so deleting the last entry deletes the key. An absent entry is an idempotent
   success (the surface already falls back to `styles[0]`).

6. **Canonical key position.** A new map is inserted before `color_mappings`
   (falling back to before `variants`), matching the corpus order
   `styles`, `surface_styles`, `color_mappings`, `variants`.
   Evidence: `dotfiles-assets/icons/mappings/icons.yaml:523-539`.

## Verification plan

- Writer suite: `uv run pytest tests/unit/adapters/test_manifest_row_writer.py -q`
  -> exit 0; write/update/unset/refusal + structural round-trip cases.
- CLI suite: `uv run pytest tests/integration/test_manifest_cli_integration.py -q`
  -> exit 0; byte-identical refusals through the command.
- Full gates: `make gates && make build` -> exit 0.
- Validator round-trip is deferred: `dotfiles-assets` is at `v1.1.0` and no
  `v1.1.1` corpus exists locally. When it lands, run
  `scripts/validate-icons.py` on a corpus copy after flipping a
  `surface_styles` entry; it must PASS under the corrected contract.
