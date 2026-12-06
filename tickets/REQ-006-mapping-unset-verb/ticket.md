---
id: REQ-006
title: "Mapping unset verb (remove a color-mapping pin)"
kind: requirement
status: done
lane: direct
links:
  openspec: mapping-unset-verb
  bmad: none
worktree: .worktrees/REQ-006/
branch: ticket/REQ-006-mapping-unset-verb
---

# Mapping unset verb (remove a color-mapping pin)

## Requirement

The Icon Workbench can write a color-mapping pin with `itr mapping set`, but
cannot remove one. When the workbench resets a placeholder to "computed — no
pin" it must delete the entry: the placeholder key in the group's
`color_mappings`, or the override key in one variant's `color_mappings`. Today
the bench silently writes nothing, so the previous pin persists.

Add one additive verb:

```console
itr mapping unset ICONS_YAML --icon GROUP --placeholder TOKEN
itr mapping unset ICONS_YAML --icon GROUP --variant VARIANT --placeholder TOKEN
```

It removes the entry as a comment-preserving Ruamel edit. `--dry-run` computes
the edit without writing and `--diff` prints the unified diff, matching
`mapping set`.

## Out of scope

- Rendering/substitution semantics; this only edits the icons YAML.
- A bulk reset, wildcard or placeholder-family operation.
- Consumer pins (`dotfiles-v3/dotfiles/provisioning/cli-tools.yaml` — reported,
  never edited here).
- Moving or deleting `v0.6.0`; an additive verb ships as `v0.6.1`.

## Acceptance

- [x] `itr mapping unset ICONS --icon G --placeholder P` removes `P` from
  `G.color_mappings` and leaves every other group key and every variant
  untouched.
- [x] `itr mapping unset ICONS --icon G --variant V --placeholder P` removes
  `P` only from `V`'s override; the group mapping and sibling variants are
  untouched.
- [x] A variant `color_mappings` emptied by the removal is dropped entirely
  (the corpus format), and an empty group map is normalized the same way.
- [x] Unknown group, unknown variant and unknown placeholder are named errors
  (exit 1) that leave the file byte-identical; a typo is visible rather than a
  silent no-op.
- [x] `--dry-run` leaves the file byte-identical and `--diff` prints the
  removed line; both behave like `mapping set`.
- [x] Round-trip: `set` then `unset` returns the original semantic YAML (and
  comments/order/quoting survive every edit).
- [x] Existing verbs are unchanged; `--version` stays
  `0.6.1 contract 0.2.0`; `make gates` and `make build` are green;
  `v0.6.1` is tagged and merged to `main`.

## What changed

| Path | Lines | Change |
| --- | --- | --- |
| `src/icon_templates_renderer/domain/models.py` | 196-214 | `MappingUnsetRequest` / `MappingUnsetResult` |
| `src/icon_templates_renderer/domain/exceptions.py` | 77-93 | `MappingEntryNotFoundError` |
| `src/icon_templates_renderer/ports/mapping_writer.py` | 17-23 | `unset_mapping` port method |
| `src/icon_templates_renderer/adapters/ruamel_mapping_writer.py` | 85-110 | `unset_mapping` surgical delete + empty-map drop |
| `src/icon_templates_renderer/adapters/icon_renderer.py` | 232-253 | `mapping_unset` orchestration |
| `src/icon_templates_renderer/cli/mapping.py` | 114-155 | `mapping unset` command |
| `src/icon_templates_renderer/adapters/output/` | `base.py:61-64`, `projectors.py:193-224` | result projection |
| `tests/` | writer/renderer/CLI/ports | writer, renderer and CLI coverage |
| `README.md`, `CHANGELOG.md` | mapping section / 0.6.1 | docs + release notes |
| `pyproject.toml`, `uv.lock` | version | `0.6.1` |

## Evidence

Baseline: `main` at `3e6fbfd` (top tag `v0.6.0`), clean.

| Claim | Command | Observed |
| --- | --- | --- |
| worktree + branch | `bash scripts/worktree-guard.sh create REQ-006 mapping-unset-verb` | exit 0; `worktree=.worktrees/REQ-006/`, `branch=ticket/REQ-006-mapping-unset-verb` |
| gap | `rg -n "unset_mapping|mapping unset" src tests` at `v0.6.0` | no match; only `mapping set` existed |
| targeted suite | `uv run pytest tests/unit/adapters/test_ruamel_mapping_writer.py tests/unit/adapters/test_icon_renderer.py tests/unit/cli/test_commands.py tests/integration/test_mapping_unset_integration.py -q -rs` | exit 0; `101 passed` |
| full gates | `make gates` | exit 0; `544 passed`, lint clean, hermetic `544 passed`, lock-check clean, docs-check clean |
| build | `make build` | exit 0; `icon_templates_renderer-0.6.1.tar.gz`, `...-0.6.1-py3-none-any.whl` |
| version | `uv run itr --version` | `0.6.1 contract 0.2.0` |
| CI parity | `make ci-gates-parity` | exit 0; `PASS gates=[...] jobs=[...]` |
| live CLI (dry-run) | `itr mapping unset icons.yaml --icon battery --placeholder COLOR_ACCENT --dry-run --diff` | exit 0; diff shows `-    COLOR_ACCENT: "color12"`; `cmp` before == after |
| live CLI (variant) | `itr mapping unset icons.yaml --icon battery --variant battery-50 --placeholder COLOR_ACCENT` | exit 0; `Unset battery.variants[battery-50].color_mappings.COLOR_ACCENT.`; variant `color_mappings` removed |
| live CLI (refusal) | `... --icon battery --placeholder NOPE` | exit 1; `Error: Mapping entry 'NOPE' not found in group 'battery': <path>` |
| tag | `git rev-parse v0.6.1^{commit}` | `0432a3a4f4c639c0e960e533aab35326efa85573` (annotated tag object `8798ca9`) |

## Deviations

1. **An emptied group `color_mappings` is dropped too.** The request explicitly
   required dropping an emptied variant map; the writer applies the same
   normalization at group scope so no `color_mappings: {}` empty optional map
   is left behind. Removing a group pin from a multi-entry map is unchanged.
2. **`mapping unset` does not load the color scheme.** It validates no token,
   so unlike `mapping set` it does not require the palette; the CLI still
   accepts the shared path flags so a common invocation keeps working.
3. **A release-version test pins `0.6.1`.** `test_release_version_is_0_6_1`
   asserts the exact `--version` string. This is the requested release check;
   the next release updates it with the version bump.

## Closeout

Commits on `ticket/REQ-006-mapping-unset-verb`: `ad2eb85` (ticket + OpenSpec),
`0315448` (writer + CLI + tests + docs), `0432a3a` (v0.6.1 release).
Annotated tag `v0.6.1` on `0432a3a`; merge to `main` and push.
Consumer pin the parent session needs:
`dotfiles-v3/dotfiles/provisioning/cli-tools.yaml` itr `tag: v0.6.0` -> `v0.6.1`.
The invocation contract stays `0.2.0` (`0.6.1 contract 0.2.0`), so the engine's
`contract 0.2.0` mirror check needs no change.
