# Proposal: mapping unset verb

## Why

The Icon Workbench can write a color-mapping pin with `itr mapping set`, but it
cannot remove one. Resetting a placeholder to "computed — no pin" has no write
path, so the old group or variant pin survives.

Evidence: `src/icon_templates_renderer/cli/mapping.py:67-110` exposes only
`mapping set`; `src/icon_templates_renderer/adapters/ruamel_mapping_writer.py:55-82`
only assigns `mappings[placeholder] = token`. `rg -n "unset_mapping|mapping unset"
src tests` returns no match at `v0.6.0`.

## What

Add one additive `mapping` verb:

```console
itr mapping unset ICONS_YAML --icon GROUP --placeholder TOKEN
itr mapping unset ICONS_YAML --icon GROUP --variant VARIANT --placeholder TOKEN
```

- Without `--variant`, delete `TOKEN` from `GROUP.color_mappings`.
- With `--variant`, delete `TOKEN` from that variant's `color_mappings` only.
- Drop an emptied `color_mappings` mapping (variant or group) so the file keeps
  the corpus shape.
- Unknown group, variant or placeholder is a named error that writes nothing.
- `--dry-run` and `--diff` behave exactly like `mapping set`.
- The edit is a comment-preserving Ruamel round-trip; the rest of the file is
  untouched.

Existing verbs are unchanged.

## Out of scope

- Rendering/substitution semantics.
- Bulk, wildcard or placeholder-family removal.
- Consumer pins and the invocation contract version.
- Moving or deleting `v0.6.0`.

## Evidence / Verify

- Gap: `src/icon_templates_renderer/cli/mapping.py:67-110`;
  `src/icon_templates_renderer/adapters/ruamel_mapping_writer.py:55-82`.
- Neighbouring write shape: `mapping set` request/result
  (`src/icon_templates_renderer/domain/models.py:172-193`) and its CLI wiring.
- Verify: `uv run pytest tests/unit/adapters/test_ruamel_mapping_writer.py
  tests/unit/adapters/test_icon_renderer.py tests/integration/test_mapping_unset_integration.py -q`
  -> exit 0; `make gates` -> exit 0.
