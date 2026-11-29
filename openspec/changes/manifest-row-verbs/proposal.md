# Proposal: manifest row verbs (schema_major 2)

## Why

`ags-icme` v0.8.0 stages `icons.yaml` rows (create style, style-art variant, new
category, delete variant) but cannot write them: the pinned `itr` has only
`mapping set` (token values) and `mapping register` (a group-less variant row).
Its save executor throws `UnsupportedRowError` before writing anything.

Evidence: `ags-icme/ui/workbench/save-gio.ts` (`UnsupportedRowError`);
`ags-icme/tickets/REQ-010-icon-workbench/ticket.md` "Remaining work";
`dotfiles-assets/icons/schema.json` `shape.group_entry` / `variant_entry`
(schema_major 2).

## What

Add four minimal, Python-owned row verbs under a `manifest` sub-app:

- `manifest add-group` - `surface` + `serves`, empty `variants` list;
- `manifest add-style` - append to the group's `styles` axis;
- `manifest add-variant` - one `state x style` row with template/output;
- `manifest delete-variant` - refuse a variant `bar_mappings.states` maps to.

Every verb is a comment-preserving Ruamel edit like `mapping set`; a refusal
leaves the file byte-identical. The verbs accept repeatable `--mapping
TOKEN=VALUE` entries validated by token family, and an optional `--vocabulary`
for declared-role membership.

Existing verbs (`mapping set`, `set-default`, `register`, `template
set-placeholder`) are unchanged.

## Out of scope

- `bar_mappings.states` edits, variant `surface` overrides, template bytes,
  asset-corpus promotion, `ROLE-MIGRATION.md`, and consumer pins.
- A dry-run/diff mode (the workbench already renders its own staged diff).

## Evidence / Verify

- Source of the gap: `ags-icme/ui/workbench/save-gio.ts:27-40`.
- Contract: `dotfiles-assets/icons/schema.json` `shape` + `validation`.
- Verify: `make gates` -> exit 0; the new writer and CLI tests are listed in
  `tasks.md`.
