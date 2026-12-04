# Counterfactual verification

Per the workspace law, every new regression suite was checked by deliberately breaking the behavior it claims to pin. These are mutation probes, not extra gates; they were run on 2026-12-04 and restored afterwards.

| Suite / behavior pinned | Deliberate break | Observed result |
|---|---|---|
| `test_catalog.py` — required fields rejected | Replace `load_catalog` with a permissive stub | Assertion fails: a catalog missing `x-magi-*` fields would be accepted |
| `test_planner.py` — byte-identical plans | Inject `time.time()` into the planner's JSON serializer | Two plans from the same input differ; determinism assertion fails |
| `test_gate_scripts.py` / `check_generated_fresh.py` — content drift detected | Make `compare_trees` return no findings | Drift assertion fails; stale generated files would pass |
| `test_validation.py` — invalid plugin manifest rejected | Make `validate_plugin_manifest` always return clean | A schema-violating manifest would pass |
| `test_install.py` — checksums verified before copy | Make `verify_checksums` always return clean | A tampered release would install silently |
| `test_install.py` — no unlisted release files | Add a file to `dist/plugins/magi-core/` that has no `checksums.txt` entry | `verify_checksums` reports `unlisted release file` and install aborts |
| `test_install.py` — paths stay inside the release | Set `plugin_path` to `../outside` in the install map | `InstallError: unsafe plugin path`; nothing is copied outside `dist` |
| `test_install.py` — symlinks cannot smuggle files | Symlink a directory and a file inside `dist` to an external payload | `unsafe release entry` for each link; install aborts before copy |
| `test_install.py` — symlinked `checksums.txt` rejected | Replace `checksums.txt` with a symlink to an external file | `unsafe release entry: checksums.txt` |
| `test_install.py` — normalized checksum paths | Prefix checksum paths with `./` | Verification still clean; no false `unlisted release file` findings |
| `test_install.py` — source/target overlap | Install with `--target dist` and with a target inside `dist` | `InstallError: target overlaps the release directory` |
| `test_install.py` — special files rejected | Add an unlisted FIFO inside a plugin directory | `unsafe release entry`; install aborts before any copy |
| `test_install.py` — copy failures wrapped | Force `shutil.Error` during copytree | `InstallError: copy failed`, no raw traceback |
| `test_release_archive.py` — deterministic archive | Build the release ZIP twice from the same tree | Byte-identical output, fixed timestamps |
| `test_install.py` — destination conflicts | Plant a different `plugin.json`, a directory, or a symlink in the target | `InstallError: destination conflict`; existing content untouched, no marker written |
| `test_install.py` — conflict atomicity | Conflict only in the skill destination | Install aborts before copying the plugin too |
| `test_install.py` — symlinked parents | Symlink `plugins/`, `plugins/magi-core/`, `skills/` or a skill dir inside the target | `destination parent is a symlink`; nothing written outside the target |
| `test_gate_scripts.py` — coverage floor | Set `--cov-fail-under=99` in a temp config | Gate prints `FAIL: coverage gate — coverage gate 99% is below the 100% floor` and exits 1 |
| `test_gate_scripts.py` — `.env` gate | Report every path as ignored | An unignored `.env` would pass |
| `test_template_surface.py` — env ignore rule | Remove `.env` from a temp `.gitignore` | Gate reports the secret file as NOT ignored |
| CLI fail paths | Remove `generated/` from a temp repo | `magi-artifacts validate` exits 1 with `missing generated file` |

Observed mutation run (abridged):

```text
M1 planner determinism: test FAILS as expected (AssertionError)
M2 catalog required fields: test FAILS as expected (AssertionError: missing fields accepted)
M3 generated freshness: test FAILS as expected (AssertionError)
M4 plugin schema: test FAILS as expected (AssertionError)
M5 checksum verification: test FAILS as expected (AssertionError)
M6 coverage gate floor: test FAILS as expected (AssertionError: 99% gate accepted)
M7 env ignore gate: test FAILS as expected (AssertionError)
FAIL: coverage gate
  - coverage gate 99% is below the 100% floor
```

All mutants were reverted; the committed suite passes at 100% line coverage. No gate was lowered to obtain a green run.

## External installer evidence

The external-installer acceptance criterion was satisfied by executing:

```text
npx --yes skills@latest add magitech-ai/magi-artifacts --skill magi-artifacts
```

It installed `.agents/skills/magi-artifacts/` successfully. No `agentplugins` CLI was available locally (the `agentplugins` npm package does not exist), so compatibility with that client is asserted only from the canonical Agent Plugins layout and is explicitly marked unverified in README.md and D-002.
