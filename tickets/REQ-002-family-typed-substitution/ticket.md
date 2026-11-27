---
id: REQ-002
title: "Family-typed placeholder substitution and family-aware write verbs"
kind: requirement
status: in-progress
lane: direct
links:
  openspec: family-typed-substitution
  bmad: none
worktree: .worktrees/REQ-002/
branch: ticket/REQ-002-family-typed-substitution
---

# Family-typed placeholder substitution and family-aware write verbs

## Requirement

`itr` is slice 2 of the `dotfiles-v3` REQ-149 icon-workbench train
(`openspec/changes/add-icon-workbench/design.md` §8 item 2,
`inputs/icon-architecture.md` §4.2 + §9). The schema_major 2 contract gives the
placeholder grammar a second family with a typed value space
(`^OPACITY_[A-Z0-9_]+$` -> numeric literal `0..1`); `COLOR_*` keeps today's
behaviour (declared role via the scheme, or `#hex` pass-through). `itr` must
render the new family **before** the `dotfiles-assets` schema/validator slice
lands, and its write verbs must not emit a value the future validator rejects.

The slice is bounded to rendering + mapping writes. It does not migrate the
corpus, change the shared ICME fidelity fixture (slice 4 owns that), or add a
new template-edit surface.

## Acceptance

- [ ] `PlaceholderSubstitutionService.substitute` resolves `{{OPACITY_*}}` to
  its numeric literal after validating `0 <= value <= 1`; `{{COLOR_*}}` and
  every non-family placeholder keep today's role/`#hex` behaviour unchanged.
- [ ] Unsafe mode for numeric families is specified and tested: an unresolved
  or out-of-range `OPACITY_*` token is left verbatim, never emitted as an
  invalid number.
- [ ] `mapping set` and `mapping set-default` reject an `OPACITY_*` value
  outside `0..1` and a `COLOR_*` value that is neither a scheme role nor
  `#hex`, before writing; valid values write.
- [ ] `mapping register` and `template set-placeholder` are audited: they write
  no mapping value, and the family grammar is accepted where a name is written.
- [ ] `mapping show` does not report a valid `OPACITY_*` numeric as a missing
  palette token.
- [ ] `make gates && make build` green; `make ci-gates-parity` green; annotated
  tag cut; the v1 (`COLOR_*`-only) suite stays green.

## Scope

In: `PlaceholderSubstitutionService`, the family/value guard used by the write
verb orchestrator, `mapping show`'s missing-token report, tests, spec/docs.

Out: the `dotfiles-assets` schema/validator (slice 3), the ICME TypeScript
mirror and `tests/fixtures/substitution.json` (slice 4), the workbench GUI,
pin bumps in any other repo (the parent session owns them), and any new
template-writer capability (opacity attributes stay authoring work).
