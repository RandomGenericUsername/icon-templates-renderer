---
id: REQ-007
title: "Style-level color mappings (`style_mappings`) authoring, resolution and origin"
kind: requirement
status: done
lane: direct
links:
  openspec: style-mappings-scope
  bmad: none
worktree: .worktrees/REQ-007/
branch: ticket/REQ-007-style-mappings-scope
---

# Style-level color mappings (`style_mappings`) authoring, resolution and origin

## Requirement

`dotfiles-assets` schema_major 3 v2.1.0 introduces the optional group key
`style_mappings: {<style>: {TOKEN: value}}`: a persistent style-level token
layer keyed by a style declared in the group's `styles`. `itr` must author,
validate, resolve and report this layer:

- `mapping set` gains `--style <name>` (mutually exclusive with `--variant`,
  refused when the group declares no `styles` or the style is not declared),
  writing `group.style_mappings[style][placeholder] = token`.
- `mapping unset` gains `--style <name>` similarly; it removes the entry, drops
  an emptied style map, and drops an emptied `style_mappings` map.
- `mapping show` reports the new origin `style` and resolves each variant
  through `defaults < group < style_mappings[variant.style] < variant`.
- The loader/schema parses group `styles`, `style_mappings` and variant
  `style`; it refuses reserved surface-ink tokens (`COLOR_FOREGROUND`,
  `COLOR_JOIN`) in `style_mappings`, unknown style keys, unknown variant styles
  and invalid token/value forms.
- Absent `styles`, `style_mappings` and variant `style` preserves prior
  behavior (no style layer).
- Renderer resolution uses the same 3-layer merge automatically.

## Acceptance

- [x] `mapping set --style` writes `style_mappings[style][placeholder]`; style
  not declared / no styles axis / reserved ink / `--style` + `--variant` are
  named errors that leave the file byte-identical.
- [x] `mapping unset --style` removes only the style entry and drops emptied
  maps; unknown style/placeholder errors leave the file unchanged.
- [x] `mapping show` reports origin `style` and precedence defaults < group <
  style < variant.
- [x] Loader rejects reserved ink, unknown style keys, invalid token/value forms
  in `style_mappings`; absent keys keep prior behavior.
- [x] `make gates` and `make build` green; `v0.7.5` annotated tag pushed.

## What changed

| Path | Change |
| --- | --- |
| `domain/enums.py` | `MappingOrigin.STYLE = "style"` |
| `domain/models.py` | `Variant.style`, `IconGroup.styles` / `style_mappings`, 3-layer `resolve_mappings`, style on mapping set/unset request/result |
| `domain/services.py` | optional style layer in `merge` / `merge_with_origin` with `STYLE` origin |
| `domain/manifest.py` | `RESERVED_INK_TOKENS`, `validate_style_token_map` |
| `domain/exceptions.py` | `MappingEntryNotFoundError` style scope |
| `adapters/schemas/icons_config_schema.py` | variant `style`, group `styles` / `style_mappings`, numeric value normalization |
| `adapters/yaml_icon_config_loader.py` | parse style fields; validate style axis, unknown keys, reserved ink, token/value forms; wrap schema errors |
| `ports/mapping_writer.py` | optional `style` on set/unset methods |
| `adapters/ruamel_mapping_writer.py` | style-targeted set/unset with empty-map cleanup and refusals |
| `adapters/icon_renderer.py` | style layer in show, set/unset threading, style in shadows |
| `cli/options.py`, `cli/mapping.py` | `--style` option and mutual exclusion with `--variant` |
| `adapters/output/projectors.py` | style target label and optional JSON `style` field |
| `README.md` | mapping `--style` scope and merge order |
| `tests/` | domain/writer/schema-loader/renderer/CLI integration coverage |

## Evidence

Baseline: `main` at `7eb38ba` (top tag `v0.7.4`), clean.

| Claim | Command | Observed |
| --- | --- | --- |
| worktree + branch | `bash scripts/worktree-guard.sh check-clean && bash scripts/worktree-guard.sh create REQ-007 style-mappings-scope` | exit 0; `worktree=.worktrees/REQ-007/`, `branch=ticket/REQ-007-style-mappings-scope` |
| planning artifacts | `openspec validate style-mappings-scope --strict` | exit 0; `Change 'style-mappings-scope' is valid` |
| targeted new tests | `uv run pytest tests/unit/domain/test_style_mappings.py tests/unit/adapters/test_style_mapping_writer.py tests/unit/adapters/test_style_mapping_schema_loader.py tests/unit/adapters/test_style_mapping_renderer.py tests/integration/test_style_mappings_integration.py -q -rs` | exit 0; `607 passed` full suite after the fix |
| full gates on release commit | `make gates` | exit 0; test `607 passed`, lint `All checks passed!`, hermetic `607 passed`, lock-check `Resolved 26 packages` |
| build | `make build` | exit 0; `icon_templates_renderer-0.7.5.tar.gz` + `icon_templates_renderer-0.7.5-py3-none-any.whl` |
| CI parity | `make ci-gates-parity` | exit 0; `PASS gates=[...] jobs=[...]` |
| version | `uv run itr --version` | exit 0; `0.7.5 contract 0.2.0` |

## Deviations / open questions

1. **Dead-pin/restatement validation is not added.** The assets gate rejects a
   style pin equal to its inherited value and a variant pin restating the style
   layer; this CLI slice implements only the named rules (reserved ink, unknown
   style keys, token/value forms) and leaves the corpus dead-pin gate to
   `dotfiles-assets`. Recorded as out of scope in the proposal.
2. **Loader `style_mappings` COLOR values accept scheme keys.** `itr`'s color
   scheme uses `color0..color15` and hyphenated semantic keys, so the loader
   accepts `^[a-z][a-z0-9_-]*$` or `#rrggbb` rather than assets vocabulary
   membership (which requires a vocabulary the loader does not load).
3. **No OpenSpec archive yet.** Change `openspec/changes/style-mappings-scope/`
   remains in-tree (as prior slices do) pending archive.

## Closeout

Commits on `ticket/REQ-007-style-mappings-scope`: `dffe6b3` (ticket + spec),
`b3b0205` (implementation + tests + README), `5ba93bd` (v0.7.5 release).
Annotated tag `v0.7.5` cut after merge; consumer pin bump in `dotfiles-v3` and
runtime/icme slices are owned by the parent session.
