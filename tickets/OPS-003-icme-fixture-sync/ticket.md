---
id: OPS-003
title: "Sync the vendored ICME substitution fixture to ags-icme v0.7.0 (16 cases)"
kind: ops-task
status: done
lane: direct
links:
  openspec: none
  bmad: none
worktree: .worktrees/OPS-003/
branch: ticket/OPS-003-icme-fixture-sync
---

# Sync the vendored ICME substitution fixture to ags-icme v0.7.0 (16 cases)

> `ops-task` MAY be read as `chore` (Shortcut mapping); the file MUST still declare `kind: ops-task`.
> An `ops-task` SHALL NOT declare a `parent:`. Trivial ops tasks may skip OpenSpec/BMAD ceremony but never skip git discipline (main-clean check + worktree + ticket branch).

## Work

`ags-icme` v0.7.0 ships the byte-identical family-typed substitution mirror and
extends `tests/fixtures/substitution.json` from 8 to 16 cases (valid, quoted
`'0.50'`, unquoted-normalized `0.5`, no scheme lookup, out-of-range,
non-numeric, hex-is-not-opacity, `COLOR_*` rejects a number, mixed).

`tests/fixtures/icme-substitution.json` is the vendored byte-identical copy of
that file (`tests/unit/domain/test_substitution_agreement.py` docstring pins the
coupling), so it must be refreshed or `itr` and the editor silently drift on the
numeric family.

1. Copy `ags-icme@v0.7.0:tests/fixtures/substitution.json` over the vendored
   fixture.
2. Consume the new keys in the agreement test: the fixture's documented
   `message` (safe-mode error text) and `unsafe_expected` (`--unsafe` output)
   were unasserted, and its `InvalidOpacityValueError` case was not in the test's
   error map, so the unmodified test failed the three invalid-opacity cases.
3. No `src/` change: v0.3.0 already implements the family-typed rule.

**No OpenSpec change** (recorded choice, `links.openspec: none`): the fixture is
a test artifact; `openspec/changes/family-typed-substitution` already specifies
the behaviour. REQ-002 deliberately deferred the shared-fixture sync to slice 4.

**No version bump / tag** (recorded choice, same rule as OPS-002): no package
surface, schema or CLI behaviour changes — a tests-only sync ships on `main`
without a patch tag, so the `dotfiles-v3` `cli-tools.yaml` pin stays `v0.3.2`.

## Evidence

- Source fixture: `ags-icme` v0.7.0, 16 cases.
  `md5 feca5c47fbf46d446c9ac14f5b5224ad` on both copies after the copy
  (`md5sum tests/fixtures/icme-substitution.json ags-icme/tests/fixtures/substitution.json`;
  `ags-icme` `git show v0.7.0:tests/fixtures/substitution.json | md5sum` → same,
  `git diff v0.7.0 HEAD -- tests/fixtures/substitution.json` empty).
- Unmodified agreement test against the 16-case file:
  `uv run --frozen pytest tests/unit/domain/test_substitution_agreement.py -q`
  → `3 failed, 13 passed`, `KeyError: 'InvalidOpacityValueError'` (the icme
  agent's "16/16 with the unmodified itr test" claim does not hold here).
- After the test change: same command → `23 passed` (16 safe-mode cases +
  7 `unsafe_expected` cases); `--collect-only` → `23 tests collected`.
- Gates on the ticket branch and again on `main` after the fast-forward:
  `make gates` → `395 passed` (test + hermetic), `All checks passed!` (ruff),
  `uv lock --check` clean, docs-check silent → exit 0;
  `make ci-gates-parity` → `PASS gates=[...]` exit 0.
- Implementation commit `d789917`; opened by `00abf21`; fast-forwarded to
  `main` (no merge commit, matching the repo's linear history).

## Done-when

The vendored fixture is byte-identical to `ags-icme` v0.7.0, the agreement test
asserts all 16 cases in safe mode plus every `unsafe_expected` case, and
`make gates` is green on the ticket branch. **Met** (see Evidence).
