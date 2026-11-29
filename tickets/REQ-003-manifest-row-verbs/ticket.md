---
id: REQ-003
title: "Manifest row verbs: style, category and guarded delete (schema_major 2)"
kind: requirement
status: in-progress
lane: direct
links:
  openspec: manifest-row-verbs
  bmad: none
worktree: .worktrees/REQ-003/
branch: ticket/REQ-003-manifest-row-verbs
---

# Manifest row verbs: style, category and guarded delete (schema_major 2)

## Requirement

The Icon Workbench (`ags-icme` v0.8.0) can write variant placeholder pins and
imported templates, but its staged `icons.yaml` rows for a created style, a
style-art variant, a new category and a delete hit `UnsupportedRowError` before
any write because `itr` has no manifest row verbs for them. This slice adds the
missing Python-owned YAML verbs (`mapping set` / `register` stay unchanged), per
the composition rule D5: the GUI shells out, Python owns YAML.

`dotfiles-assets` v1.0.0 (`schema_major 2`) is the contract: a group declares
`surface` + `serves` (+ optional `styles`), a variant row is `state x style`,
and `bar_mappings.states` is the fixed state -> variant selector that makes a
mapped variant non-deletable.

## Acceptance

- [ ] `itr manifest add-style` appends a style to a group; an unstyled group
  gains `styles: [default, <new>]` and its existing rows are stamped
  `style: default` so the result stays schema-valid.
- [ ] `itr manifest add-variant` writes a row (`name`, `state`, `style`,
  `template`, `output`, optional `color_mappings`); style is required for a
  styled group and refused for an unstyled one; `(state, style)` is unique.
- [ ] `itr manifest add-group` writes a category row (`surface`, `serves`,
  `variants: []`); invalid surfaces and a `serves` list missing `surface` are
  refused.
- [ ] `itr manifest delete-variant` removes an unmapped row and refuses a
  variant named by `bar_mappings.states`; every refusal leaves the file
  byte-identical.
- [ ] Written token maps are family-typed: `COLOR_*` is a role or `#rrggbb`
  (declared-role membership when `--vocabulary` is given), `OPACITY_*` is a
  numeric literal in `[0, 1]`; no invalid value can be written.
- [ ] Tests cover the happy paths, every refusal, and a structural round-trip;
  `make gates` and `make build` are green; `v0.4.0` is tagged and merged to
  `main`.

## Out of scope

- Editing `bar_mappings.states` (a fixed resolution table, not an editing
  surface), variant `surface` overrides, template file bytes, `ROLE-MIGRATION.md`
  coverage, and any pin in `dotfiles-v3`.
- Moving or deleting `v0.3.2`; a defect ships as a new tag.

## Evidence

Baseline: `main` at `415172b`, clean, top tag `v0.3.2`.

| Claim | Command | Observed |
| --- | --- | --- |
| worktree + branch | `bash scripts/worktree-guard.sh create REQ-003 manifest-row-verbs` | exit 0; `worktree=.worktrees/REQ-003/`, `branch=ticket/REQ-003-manifest-row-verbs` |

(Implementation evidence is recorded with the code commit and the closeout.)
