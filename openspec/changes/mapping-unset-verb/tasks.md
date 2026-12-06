# Tasks: mapping unset verb

- [ ] 1.1 Add `MappingUnsetRequest` / `MappingUnsetResult` and
      `MappingEntryNotFoundError`; add `unset_mapping` to the writer and
      renderer ports. Check: `uv run pytest tests/unit/ports -q`.
- [ ] 1.2 `RuamelMappingWriter.unset_mapping`: delete the placeholder, drop an
      emptied `color_mappings` map, refuse an unknown group/variant/placeholder
      before dumping. Check: writer suite.
- [ ] 1.3 `IconRenderer.mapping_unset`: compute text, optional diff, atomic
      write unless `--dry-run`. Check: renderer suite.
- [ ] 2.1 Wire `itr mapping unset` CLI (required `--icon` and `--placeholder`,
      optional `--variant`, `--dry-run`, `--diff`). Check: `itr mapping unset
      --help`; integration suite.
- [ ] 2.2 Integration tests: group removal, variant-only removal, emptied map,
      nonexistent-entry refusal, other keys untouched, round-trip, dry-run/diff,
      `0.6.1 contract 0.2.0`. Check: targeted pytest.
- [ ] 3.1 README public surface + mapping section; CHANGELOG v0.6.1 entry.
      Check: `make docs-check`.
- [ ] 3.2 Full gates + build. Check: `make gates` and `make build` exit 0.
- [ ] 4.1 Version `0.6.1`, annotated tag `v0.6.1`, fast-forward merge to
      `main`, push. Check: `git tag -n3 v0.6.1`; `make gates` on `main`.
