---
id: REQ-007
title: "Style-level color mappings (`style_mappings`) authoring, resolution and origin"
kind: requirement
status: in-progress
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

- [ ] `mapping set --style` writes `style_mappings[style][placeholder]`; style
  not declared / no styles axis / reserved ink / `--style` + `--variant` are
  named errors that leave the file byte-identical.
- [ ] `mapping unset --style` removes only the style entry and drops emptied
  maps; unknown style/placeholder errors leave the file unchanged.
- [ ] `mapping show` reports origin `style` and precedence defaults < group <
  style < variant.
- [ ] Loader rejects reserved ink, unknown style keys, invalid token/value forms
  in `style_mappings`; absent keys keep prior behavior.
- [ ] `make gates` and `make build` green; `v0.7.5` annotated tag pushed.

## Evidence

MISSING — filled at closeout.
