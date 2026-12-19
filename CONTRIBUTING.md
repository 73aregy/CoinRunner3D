# Contributing to CoinRunner3D

Thanks for helping improve CoinRunner3D. The project is a Defold 3D endless runner. Its architecture and quality gates are documented in `AGENTS.md`, `docs/QUALITY_LIFECYCLE.md` and `docs/BUILDING.md`.

## Before changing code

1. Read `AGENTS.md` and the relevant module/tests.
2. Keep changes focused; reuse the current Defold project and asset pipeline.
3. Avoid new runtime dependencies and native extensions unless justified by a concrete requirement.
4. For gameplay rules, write deterministic Lua tests before/alongside the change.

## Required local checks

```bash
python3 tools/validate_project.py
lua5.4 tests/run_tests.lua
for file in main/*.lua main/*.script gui/*.gui_script tests/*.lua; do
  luac5.4 -p "$file"
done
python3 tools/generate_collection.py
git diff --exit-code -- main/main.collection
```

If you change workflows, parse/lint the YAML and retain read-only permissions, timeouts, immutable action SHA pins and signing-secret cleanup. If you change assets, use the pinned Pillow version, regenerate them, inspect the resulting images and review the binary diff.

## Pull request evidence

Include the problem and reproduction steps, the smallest fix, tests run and exact results, changed assets and licence/source evidence, performance/security impact, and remaining checks. Mark Bob build, Android installation, device gameplay or store validation as **not run** unless you have direct evidence.

## Scope

Do not reformat or regenerate unrelated files. Do not include keystores, passwords, tokens, `.env` files, build products or private user data in a pull request.
