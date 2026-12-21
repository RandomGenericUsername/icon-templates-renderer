# Tasks: style-level color mappings (`style_mappings`)

- [ ] 1.1 Extend domain models/enums/services: `MappingOrigin.STYLE`,
      `Variant.style`, `IconGroup.styles`/`style_mappings`,
      `resolve_mappings` 3-layer merge, `MappingResolutionService` style layer
      and STYLE origin. Check: `uv run pytest tests/unit/domain -q`.
- [ ] 1.2 Extend schema/loader/manifest validation for `styles`,
      `style_mappings`, variant `style`, reserved ink, unknown styles and
      token/value forms. Check: loader/schema/domain suites.
- [ ] 1.3 Extend `MappingSetRequest`/`MappingUnsetRequest`/results, writer port
      and `RuamelMappingWriter` with optional `--style` target and map cleanup.
      Check: writer + ports suites.
- [ ] 1.4 Wire `IconRenderer` mapping set/unset/show and output projectors.
      Check: renderer and output tests.
- [ ] 2.1 Wire `itr mapping set --style` / `unset --style` with mutual
      exclusion against `--variant`. Check: CLI + integration tests.
- [ ] 2.2 Add tests: set/unset/show style, precedence, origin, reserved ink,
      undeclared style, mutual exclusion, absent-key backward compat.
- [ ] 3.1 Update README mapping section and CHANGELOG; bump version to 0.7.5.
- [ ] 3.2 `make gates`, `make build`, `make ci-gates-parity`; tag `v0.7.5`,
      merge worktree branch to main and push.
