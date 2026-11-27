---
id: REQ-002
title: "Family-typed placeholder substitution and family-aware write verbs"
kind: requirement
status: done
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

- [x] `PlaceholderSubstitutionService.substitute` resolves `{{OPACITY_*}}` to
  its numeric literal after validating `0 <= value <= 1`; `{{COLOR_*}}` and
  every non-family placeholder keep today's role/`#hex` behaviour unchanged.
- [x] Unsafe mode for numeric families is specified and tested: an unresolved
  or out-of-range `OPACITY_*` token is left verbatim, never emitted as an
  invalid number.
- [x] `mapping set` and `mapping set-default` reject an `OPACITY_*` value
  outside `0..1` and a `COLOR_*` value that is neither a scheme role nor
  `#hex`, before writing; valid values write.
- [x] `mapping register` and `template set-placeholder` are audited: they write
  no mapping value, and the family grammar is accepted where a name is written.
- [x] `mapping show` does not report a valid `OPACITY_*` numeric as a missing
  palette token.
- [x] `make gates && make build` green; `make ci-gates-parity` green; annotated
  tag cut; the v1 (`COLOR_*`-only) suite stays green.

## Scope

In: `PlaceholderSubstitutionService`, the family/value guard used by the write
verb orchestrator, `mapping show`'s missing-token report, tests, spec/docs.

Out: the `dotfiles-assets` schema/validator (slice 3), the ICME TypeScript
mirror and `tests/fixtures/substitution.json` (slice 4), the workbench GUI,
pin bumps in any other repo (the parent session owns them), and any new
template-writer capability (opacity attributes stay authoring work).

## Evidence

Baseline before any edit: `main` at `dc02932` (clean), `make gates` exit 0 with
`290 passed`.

| Claim | Command | Observed |
| --- | --- | --- |
| worktree + branch | `bash scripts/worktree-guard.sh create REQ-002 family-typed-substitution` | exit 0; `worktree=.worktrees/REQ-002/`, `branch=ticket/REQ-002-family-typed-substitution` |
| planning artifacts validate | `openspec validate family-typed-substitution --strict` | `Change 'family-typed-substitution' is valid`, exit 0 |
| valid `OPACITY_*` renders verbatim | `uv run itr render /tmp/opencode/req002-cli/icons.yaml --template-dir … --color-scheme … --output-dir …` | exit 0; output `<path fill="#e0e0e0" fill-opacity="0.5"/>` |
| safe invalid `OPACITY_*` fails | same render with `OPACITY_BAR_1: "1.5"` | exit 1; `Error: Mapping for 'OPACITY_BAR_1' must be a numeric literal in [0, 1], got '1.5'` |
| unsafe leaves the token visible | same render `--unsafe` | exit 0; output `fill-opacity="{{OPACITY_BAR_1}}"` |
| write guard rejects no-write | `uv run itr mapping set … --placeholder OPACITY_BAR_1 --token 1.5` | exit 1; file still `OPACITY_BAR_1: "0.5"` |
| family unit tests | `uv run pytest tests/unit/domain/test_tokens.py tests/unit/domain/test_services.py tests/unit/adapters/test_icon_renderer.py -q` | `137 passed` |
| full suite (all gates) | `make gates` | exit 0; `380 passed` (test), `All checks passed!` (lint), `380 passed` (hermetic), `Resolved 26 packages` (lock-check) |
| unquoted numeric YAML scalar | render with `OPACITY_BAR_1: 0.5` (no quotes) | exit 0; output `fill-opacity="0.5"` |
| workflow ↔ Makefile parity | `make ci-gates-parity` | exit 0; `PASS gates=['docs-check', 'hermetic', 'lint', 'lock-check', 'test'] jobs=[…] exempt=['ci-gates-parity', 'release']` |
| OpenSpec strict | `openspec validate family-typed-substitution --strict` | `Change 'family-typed-substitution' is valid`, exit 0 |
| packaging | `make build` | exit 0; `dist/icon_templates_renderer-0.3.2.tar.gz` + `…-0.3.2-py3-none-any.whl` |
| version surface | `uv run itr --version` | `0.3.2 contract 0.2.0` |
| release tag | `git describe --tags` | `v0.3.2` |

## Deviations

1. **Planning landed on the ticket branch, not `main` first** (as in OPS-002):
   `scripts/worktree-guard.sh create` refuses a dirty tree, so the ticket,
   INDEX entry, OpenSpec change and `docs/TOKEN-FAMILIES.md` were written
   inside the worktree and committed there (`4529ebb`). `main` never held an
   uncommitted planning edit.
2. **`mapping register` and `template set-placeholder` received no value guard**
   because neither writes a mapping value: `register` writes a variant row and
   `set-placeholder` writes a placeholder name into an existing `fill`/`stroke`.
   The brief said "whatever this repo actually exposes — verify, don't assume";
   the audit is recorded in `docs/TOKEN-FAMILIES.md` and pinned by tests. Adding
   `fill-opacity`/`stroke-opacity` authoring would be a new template-edit
   capability, deliberately out of scope.
3. **The shared ICME fixture was not touched.** `tests/fixtures/icme-substitution.json`
   is contract-coupled to `ags-icme`; slice 4 updates both copies. Editing only
   the vendored copy here would break byte-identity mid-train. New family cases
   live in `tests/unit/domain/test_services.py` instead.
4. **Minor version (0.3.0), then two patch follow-ups (0.3.1, 0.3.2).** This
   adds a capability (the numeric family and the family-aware write guard), so
   the initial release bumped minor. Exercising the natural hand-authored form
   (`OPACITY_BAR_1: 0.5`, unquoted) then found a pydantic string-type
   traceback: the config loader now normalizes numeric YAML scalars to their
   text form, cut as `v0.3.1`. The spec edit that recorded it then tripped the
   OpenSpec `--strict` 500-character requirement warning; splitting the
   requirement shipped as the docs-only `v0.3.2`. No tag was moved (AGENTS.md
   §6).

## Closeout

Commits on `ticket/REQ-002-family-typed-substitution`: `4529ebb` (planning),
`188468e` (implementation + tests), `c259188` (v0.3.0 release metadata),
`6d1886c` (v0.3.0 closeout), `3817fab` + `0396e49` + `02db6b5` (v0.3.1
unquoted-numeric fix), `7ab13c0` (v0.3.1 closeout), `5f9ab30` (strict-spec
split), `a307b8e` (v0.3.2 release metadata). Gates, build, parity and OpenSpec
strict are green on the final tree; annotated tags `v0.3.0`, `v0.3.1` and
`v0.3.2` are cut, and `v0.3.2` is the consumer pin. The pin bump in
`dotfiles-v3` (`dotfiles/provisioning/cli-tools.yaml` + the pinned
`dotfiles-provision` engine) is a separate commit owned by the parent session
and is not made here.
