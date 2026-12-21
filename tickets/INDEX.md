# Ticket index

> Counting rule: completeness checks cover item files (`tickets/<id>-<slug>/ticket.md`) only.
> `tickets/_template/` (and any `tickets/_fixtures/`) are excluded from INDEX completeness counting.
> Entry format: link — title | `status` | execution links. Epics add `done/total children done`, done-when, and one nested line per child. Bugs add severity. Spikes add timebox state.

## Active epics

(none)

## Requirements

- [REQ-003-manifest-row-verbs](./REQ-003-manifest-row-verbs/ticket.md) — Manifest row verbs: style, category and guarded delete (schema_major 2) | `done` | openspec: manifest-row-verbs; tag `v0.4.0`
- [REQ-004-surface-style-verb](./REQ-004-surface-style-verb/ticket.md) — Surface style selection verb (`surface_styles` write) | `done` | openspec: surface-style-verb; tag `v0.5.0`
- [REQ-005-opacity-placeholder-verb](./REQ-005-opacity-placeholder-verb/ticket.md) — Opacity placeholder authoring on template shapes | `done` | openspec: opacity-placeholder-verb; tag `v0.6.0`
- [REQ-006-mapping-unset-verb](./REQ-006-mapping-unset-verb/ticket.md) — Mapping unset verb (remove a color-mapping pin) | `done` | openspec: mapping-unset-verb; tag `v0.6.1`
- [REQ-007-style-mappings-scope](./REQ-007-style-mappings-scope/ticket.md) — Style-level color mappings (`style_mappings`) authoring, resolution and origin | `done` | openspec: style-mappings-scope; tag `v0.7.5`

## Bugs

(none)

## Ops tasks

(none)

## Spikes

(none)

## Tasks

(none)

## Done (links only, newest last)

- [REQ-001-repo-birth](./REQ-001-repo-birth/ticket.md) — Birth the icon-templates-renderer repo (mu-strict, `itr`) and cut v0.1.0 | `done` | openspec: repo-birth (archived 2026-10-21 → `openspec/changes/archive/2026-10-21-repo-birth`)
- [OPS-001-contract-0-2-0](./OPS-001-contract-0-2-0/ticket.md) — Re-pin `cli-invocation-contract` (contracts) v0.2.0 and release `itr` v0.2.0 | `done` | openspec: none (pin + release bump, no capability change); tag `v0.2.0`
- [OPS-002-contract-conformance-test](./OPS-002-contract-conformance-test/ticket.md) — Prove itr's own side of the CLI invocation contract in the test suite and CI | `done` | openspec: none (test-only slice)
- [REQ-002-family-typed-substitution](./REQ-002-family-typed-substitution/ticket.md) — Family-typed placeholder substitution and family-aware write verbs | `done` | openspec: family-typed-substitution; tags `v0.3.0`, `v0.3.1`, `v0.3.2`
- [OPS-003-icme-fixture-sync](./OPS-003-icme-fixture-sync/ticket.md) — Sync the vendored ICME substitution fixture to `ags-icme` v0.7.0 (16 cases) | `done` | openspec: none (tests-only slice, no tag)
