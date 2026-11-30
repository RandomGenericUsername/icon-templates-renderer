# Tasks: surface style selection verb

- [ ] 1.1 `RuamelMappingWriter.set_surface_style` + declared-style and
      served-surface helpers. Check: writer suite covers write/update/unset.
- [ ] 1.2 Refusals before `_dump` for missing group, no `styles`, unserved
      surface, undeclared style and invalid names. Check: each case asserts the
      source file is byte-identical.
- [ ] 1.3 `--unset` removes an entry and removes the map when it becomes empty;
      an absent entry is a no-op. Check: structural assertion on the emitted
      YAML.
- [ ] 2.1 Wire `itr manifest set-surface-style` with `--group`, `--surface`,
      `--style`, `--unset`. Check: `itr manifest --help` lists the verb;
      integration suite green.
- [ ] 2.2 Corrected-contract assertion: a declared style is accepted on a
      served surface even when its rows sit elsewhere, and
      `bar_mappings.states` is unchanged. Check: unit test passes.
- [ ] 3.1 README public surface + manifest section; CHANGELOG v0.5.0 entry.
      Check: `make docs-check` exit 0.
- [ ] 3.2 Full gates + build. Check: `make gates` and `make build` exit 0.
- [ ] 4.1 Version `0.5.0`, annotated tag `v0.5.0`, fast-forward merge to
      `main`, push. Check: `git tag -n3 v0.5.0`; `make gates` on `main`.
