# Design: manifest row verbs

## Decisions

1. **A new `manifest` sub-app, not more `mapping` verbs.** `mapping` owns token
   values (`set`, `set-default`) and already carries `register`; row shapes
   (surface, serves, styles, state x style, delete) are the schema_major 2
   manifest surface. `manifest <verb>` matches the existing noun-verb shape and
   keeps every existing verb byte-for-byte unchanged.
   Evidence: `src/icon_templates_renderer/cli/main.py` (`mapping`, `template`
   sub-apps); `cli/mapping.py` (`register`).

2. **Ruamel edits stay in `RuamelMappingWriter`.** The class is the existing
   contract for comment/order/quote-preserving edits; the new methods return
   text and the CLI performs the same `IconRenderer._atomic_write` used by
   `register`. A refusal therefore never touches the file.
   Evidence: `adapters/ruamel_mapping_writer.py`; `cli/mapping.py` register.

3. **Rules are pure and mirrored from the contract.** `domain/manifest.py`
   carries the surface enum and the style/state/output/role grammars exactly as
   `dotfiles-assets/scripts/validate-icons.py` states them, plus token-family
   value checks using the existing `domain/tokens.py`. `--vocabulary` optionally
   adds declared-role membership; without it a role must still be plain
   snake_case and not a `colorN` carrier or a producer alias.
   Evidence: `dotfiles-assets/scripts/validate-icons.py:95-107` (patterns);
   `domain/tokens.py`.

4. **Adding a style to an unstyled group backfills `style: default`.** Schema
   major 2 requires every row of a styled group to declare a style. A bare
   `styles: [bold]` would invalidate every existing row, so the verb writes
   `[default, bold]` and stamps the existing rows. `default` stays the state
   table's resolution style (`styles[0]`).
   Evidence: `dotfiles-assets/icons/schema.json` `group_entry.styles` /
   `variant_entry.style`; validator `styles` branch.

5. **The delete guard reads `bar_mappings.states` values, not names.** The table
   is the consumer's fixed state selector; a row it names is live and cannot be
   removed. Style rows and other unmapped rows are deletable, which is exactly
   the workbench's guarded-delete case.

## Verification plan

- Writer refusals: `uv run pytest tests/unit/adapters/test_manifest_row_writer.py -q`
  -> exit 0; each refusal asserts the file is byte-identical.
- CLI threading: `uv run pytest tests/integration/test_manifest_cli_integration.py -q`
  -> exit 0.
- Round-trip: the same writer suite re-loads the emitted document with PyYAML
  and asserts the schema-major-2 shapes; a local `dotfiles-assets` v1.0.0 copy
  is run through `scripts/validate-icons.py` after a style insert and an
  unmapped delete (recorded in the ticket evidence).
- Full gates: `make gates && make build` -> exit 0.
