---
id: REQ-006
title: "Mapping unset verb (remove a color-mapping pin)"
kind: requirement
status: in-progress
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

- [ ] `itr mapping unset ICONS --icon G --placeholder P` removes `P` from
  `G.color_mappings` and leaves every other group key and every variant
  untouched.
- [ ] `itr mapping unset ICONS --icon G --variant V --placeholder P` removes
  `P` only from `V`'s override; the group mapping and sibling variants are
  untouched.
- [ ] A variant `color_mappings` emptied by the removal is dropped entirely
  (the corpus format), and an empty group map is normalized the same way.
- [ ] Unknown group, unknown variant and unknown placeholder are named errors
  (exit 1) that leave the file byte-identical; a typo is visible rather than a
  silent no-op.
- [ ] `--dry-run` leaves the file byte-identical and `--diff` prints the
  removed line; both behave like `mapping set`.
- [ ] Round-trip: `set` then `unset` returns the original semantic YAML (and
  comments/order/quoting survive every edit).
- [ ] Existing verbs are unchanged; `--version` stays
  `0.6.1 contract 0.2.0`; `make gates` and `make build` are green;
  `v0.6.1` is tagged and merged to `main`.

## What changed

| Path | Lines | Change |
| --- | --- | --- |
| `src/icon_templates_renderer/domain/models.py` | pending | `MappingUnsetRequest` / `MappingUnsetResult` |
| `src/icon_templates_renderer/domain/exceptions.py` | pending | `MappingEntryNotFoundError` |
| `src/icon_templates_renderer/ports/mapping_writer.py` | pending | `unset_mapping` port method |
| `src/icon_templates_renderer/adapters/ruamel_mapping_writer.py` | pending | `unset_mapping` surgical delete |
| `src/icon_templates_renderer/adapters/icon_renderer.py` | pending | `mapping_unset` orchestration |
| `src/icon_templates_renderer/cli/mapping.py` | pending | `mapping unset` command |
| `src/icon_templates_renderer/adapters/output/` | pending | result projection |
| `tests/` | pending | writer, renderer and CLI coverage |
| `README.md`, `CHANGELOG.md` | pending | docs + release notes |
| `pyproject.toml`, `uv.lock` | pending | version `0.6.1` |

## Evidence

Baseline: `main` at `3e6fbfd` (top tag `v0.6.0`), clean.

| Claim | Command | Observed |
| --- | --- | --- |
| worktree + branch | `bash scripts/worktree-guard.sh create REQ-006 mapping-unset-verb` | exit 0; `worktree=.worktrees/REQ-006/`, `branch=ticket/REQ-006-mapping-unset-verb` |
| gap | `rg -n "unset_mapping|mapping unset" src tests` | pending |
| targeted suite | pending | pending |
| full gates | `make gates` | pending |
| build | `make build` | pending |
| version | `uv run itr --version` | pending |
| tag | `git rev-parse v0.6.1^{commit}` | pending |

## Deviations

Pending.

## Closeout

Pending.
