# Proposal: surface style selection verb

## Why

The Icon Workbench can read `surface_styles` (per-group surface -> declared
style) but cannot write the choice. Selecting a declared style is preview-only
because `itr` has no verb for it: the owner feature "in a particular part (bar
vs panel) set either icon drawing of the category" has no YAML writer.

Evidence: `dotfiles-assets/icons/mappings/icons.yaml:523-539` (the map and its
comment); `dotfiles-assets/icons/README.md:70-85` (the resolution rule);
`dotfiles-assets/icons/tests/test_icons.py:126-133` (the corpus assertion).

The contract is being corrected to v1.1.1 in parallel: keys are served surfaces
(`serves`/`surface`), values are declared `styles`, **any** declared style is
selectable on **any** served surface, the map is optional, and
`bar_mappings.states` is untouched.

## What

Add one additive manifest verb:

```console
itr manifest set-surface-style ICONS --group G --surface S --style X
itr manifest set-surface-style ICONS --group G --surface S --unset
```

It writes/updates `surface_styles[S] = X` or removes the entry. The edit is a
comment-preserving Ruamel write, identical in shape to the v0.4.0 manifest
verbs; a refusal leaves the file byte-identical.

Existing verbs are unchanged.

## Out of scope

- Editing `serves`, `styles`, `surface`, variant rows or `bar_mappings.states`.
- The retired v1.1.0 row-placement rule (a surface's style rows must sit on
  that surface). The v1.1.1 correction removes it, so the verb accepts any
  declared style on any served surface.
- Consumer pins and the assets corpus.

## Evidence / Verify

- Gap: `dotfiles-assets/icons/schema.json:54` describes `surface_styles`, but
  `itr` has no `manifest` verb that writes it (`itr manifest --help`, v0.4.0).
- Contract correction: `dotfiles-assets` is at tag `v1.1.0`; no `v1.1.1` tag or
  commit exists locally, so the corrected corpus is not yet available.
- Verify: `make gates` -> exit 0; the writer and CLI tests named in `tasks.md`.
