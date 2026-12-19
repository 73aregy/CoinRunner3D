# CoinRunner3D — instructions for coding agents

## Mission and guardrails

- Continue the existing Defold project. Do not rebuild it from scratch, replace the engine, or remove working systems without a demonstrated defect and a migration plan.
- Preserve the current project structure, generated asset pipeline, save compatibility and Android package ID (`com.coinrunner3d.game`).
- Prefer the smallest safe change that fixes a measured or reproducible problem. Do not add runtime dependencies or native extensions unless the benefit clearly outweighs size, maintenance and platform risk.
- Never claim that a Bob build, APK, AAB, device test, store review or external upload succeeded unless its actual result is available.

## Sources of truth

- Engine/Bob: Defold `1.14.2`; Bob CI uses Java `25`. Do not silently upgrade either.
- App version: `[project] version` in `game.project`; keep iOS/macOS `bundle_version` aligned.
- Android release ordering: increment `[android] version_code` for every submitted update.
- Gameplay constants: `main/config.lua`.
- Gameplay rules: `main/gesture_input.lua`, `main/touch_guard.lua`, `main/player_logic.lua`, `main/spawn_logic.lua`, `main/save_logic.lua`.
- Scene counts and layout: `tools/generate_collection.py` + `main/main.collection`. Edit counts in `main/config.lua`, regenerate the collection, then review the diff.
- Art source: `art-source/icon_emblem.png`. Generated assets are outputs; do not hand-edit generated files unless the source generator is updated too.
- Release and quality risks: `docs/QUALITY_LIFECYCLE.md` and `docs/ASSET_PROVENANCE.md`.

## Required workflow

1. Read this file, `README.md`, `docs/QUALITY_LIFECYCLE.md`, and the relevant source/tests before changing code.
2. State the problem, evidence, smallest change and regression test before implementation.
3. Add or update a deterministic Lua test for every pure-logic fix. Keep gameplay rules outside Defold callbacks where practical.
4. Run:
   - `python3 tools/validate_project.py`
   - `lua5.4 tests/run_tests.lua` (or `lua tests/run_tests.lua`)
   - `luac5.4 -p` on every `main/*.lua`, `main/*.script`, `gui/*.gui_script` and `tests/*.lua`
   - YAML parse/lint for changed workflows
   - `python3 tools/generate_collection.py` and verify `git diff --exit-code -- main/main.collection`
5. If generated artwork changes, install the pinned `Pillow` version from `tools/requirements-assets.txt`, regenerate, inspect the images and review every binary diff.
6. Review security, licence/provenance, Android versioning, object/pool capacity and device impact.
7. Report exact pass/fail output and explicitly list checks that require Bob, GitHub Actions or a real device.

## Defold/Lua engineering rules

- Use Defold APIs only when their current documentation or an existing working project example confirms the signature and lifecycle.
- Keep modules dependency-light and deterministic. Do not access engine globals from pure modules.
- Use bounded pools; avoid per-frame tables, vectors, strings and object creation in hot paths when a reusable value or pool is suitable.
- Maintain unique embedded instance IDs and respect `[collection]`, `[model]`, `[gui]` and `[sound]` capacity limits.
- Keep `touch` (mouse/single touch) and `touch_multi` (TOUCH_MULTI) as separate action IDs. A second finger cancels the current gesture; do not interpret the final release as another tap.
- Preserve HUD input priority so the pause button consumes its own touch without swallowing gameplay gestures elsewhere.
- Keep save data normalized and backward-readable. Never reset user best-score data as part of unrelated refactoring.

## Release/security rules

- Keep external GitHub Actions pinned to full commit SHAs; retain version comments for Dependabot.
- Use least-privilege workflow permissions, timeouts, and `persist-credentials: false` for checkout.
- Never commit keystores, private keys, passwords, `.env` files, tokens or generated build products.
- Never put signing secrets in logs, documentation examples or issue comments.
- Do not state that the art source is MIT-compatible until its author/source and commercial rights are recorded in `docs/ASSET_PROVENANCE.md`.
- An automated test pass is not a substitute for Bob build validation, Android installation, gameplay acceptance, FPS/memory profiling or store-policy review.
