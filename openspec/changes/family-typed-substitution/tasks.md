# Tasks — family-typed substitution

Each task ends with an observable check. Slices are ≤2h.

## 1. Contract and planning

- [x] 1.1 Ticket `REQ-002-family-typed-substitution` + worktree
  `.worktrees/REQ-002/` on `ticket/REQ-002-family-typed-substitution`.
  Verify: `git branch --show-current` → `ticket/REQ-002-family-typed-substitution`.
- [x] 1.2 This OpenSpec change (proposal, design, spec delta, tasks) and
  `docs/TOKEN-FAMILIES.md` recording the unsafe-mode decision.
  Verify: `openspec validate family-typed-substitution --strict` → exit 0.

## 2. Render path

- [x] 2.1 Add `domain/tokens.py` (`TokenFamily`, `token_family`,
  `parse_opacity_literal`, `is_hex_literal`) and
  `InvalidOpacityValueError`.
  Verify: `uv run pytest tests/unit/domain/test_tokens.py -q` → pass.
- [x] 2.2 `PlaceholderSubstitutionService.substitute` resolves `OPACITY_*`
  numerically, keeps `COLOR_*`/other unchanged, and applies the documented
  unsafe leave-token policy.
  Verify: `uv run pytest tests/unit/domain/test_services.py
  tests/unit/domain/test_substitution_agreement.py -q` → pass.

## 3. Write path

- [x] 3.1 Family-aware `_validate_mapping_value` used by `mapping_set` and
  `mapping_set_default`; unsafe bypass preserved.
  Verify: `uv run pytest tests/unit/adapters/test_icon_renderer.py -q` → pass.
- [x] 3.2 `mapping_show` does not report a valid `OPACITY_*` literal as a
  missing palette token.
  Verify: `uv run pytest tests/unit/adapters/test_icon_renderer.py -q -k missing_tokens`.
- [x] 3.3 Audit `mapping register` and `template set-placeholder`: no mapping
  value is written; both family names are accepted where a name is written.
  Verify: `uv run pytest tests/test_template_cli_integration.py
  tests/unit/cli/test_commands.py -q` → pass.

## 4. Integration and release

- [x] 4.1 Integration tests: render an `OPACITY_*` template (valid, invalid,
  unsafe) and write via `mapping set` / `set-default` (valid, invalid, unsafe).
  Verify: `uv run pytest tests/integration -q` → pass.
- [x] 4.2 `make gates && make build` and `make ci-gates-parity` green.
  Verify: exit 0; build artifacts in `dist/`.
- [x] 4.3 Version `0.3.2` in `pyproject.toml` + `CHANGELOG.md`, README pin
  examples, annotated tag `v0.3.2` (`v0.3.0` was cut first and is not moved;
  `v0.3.1` adds unquoted-numeric-scalar support, `v0.3.2` the strict-spec
  split).
  Verify: `git describe --tags` → `v0.3.2`.
