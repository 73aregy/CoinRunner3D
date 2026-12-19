# CoinRunner3D Android Lifecycle and CI Hardening Design

## Intent

Continue the existing CoinRunner3D v1.2.1 Defold project without replacing its engine, gameplay architecture, touch system, or generated assets. The audit found that native multi-touch is already bound and handled through `main/touch_guard.lua`; the important gap is stale GUI touch state across application focus changes, plus a missing Android pull-request packaging gate.

## Goals

- Preserve Defold 1.14.2, the existing Lua modules, scene, object pools, meshes, sounds, icons, and Android-first build pipeline.
- Keep the existing single-touch action `touch`, multi-touch action `touch_multi`, and tested `main/touch_guard.lua`; do not add a duplicate implementation.
- Reset controller and HUD touch state on both focus loss and focus regain.
- Keep a paused run paused after returning to the app; focus regain must never auto-resume gameplay.
- Run Android APK packaging on pull requests as well as pushes and manual dispatch.
- Make the Termux publish helper run the project validator and available Lua 5.4 tests before staging, and reject staged whitespace errors.
- Extend the project validator to enforce the lifecycle reset route, full SHA-pinned external Actions, the Android PR gate, and publish preflight requirements.
- Update version metadata and release documentation consistently.

## Non-goals

- No engine migration, project rewrite, runtime dependency, plugin SDK, analytics SDK, or native extension.
- No claim that Bob compiled the Android app or that an APK was tested on a physical phone until CI and device evidence exist.
- No iOS release workflow or signing changes in this phase.

## Approaches considered

1. **Reuse the current touch guard and send one lifecycle cancellation message (chosen).** The project already has `TOUCH_MULTI`, `touch_guard.lua`, controller/HUD input routing, and tests. A `cancel_touch` message clears the second independent guard on the HUD. This is the smallest and safest fix.
2. Add a new input helper or third-party virtual-control extension. Rejected because it would duplicate a tested implementation and increase project size/maintenance.
3. Rewrite the controller or migrate engines. Rejected because it discards functioning gameplay, pools, assets, and tests without solving an architectural problem.

## Design

### Touch and lifecycle

Preserve `input/game.input_binding`'s distinct bindings: mouse/single-touch `touch` and `TOUCH_MULTI` `touch_multi`. Preserve `touch_guard.update()` and `touch_guard.accept_single()` behavior. Add `HASH_CANCEL_TOUCH` in the controller. On focus lost and gained, reset controller state with `clear_touch_tracking()` and send `cancel_touch` to `/hud#hud`. The HUD handles this message by resetting its `touch_guard` state and clearing any in-progress pause-button press. On focus loss the controller still pauses/checkpoints the active run. On focus regain it only clears stale input; it does not resume the run.

### CI and supply chain

Keep all external GitHub Actions pinned to full immutable commit SHAs and preserve least-privilege `contents: read` permissions. Keep Defold Bob 1.14.2 and Java 25 pinned. Add `pull_request` to the Android APK workflow so Android packaging is checked before merge rather than only after a push to the default branch. Before a Termux publish, run the Python project validator and Lua 5.4 tests when the interpreter is available; warn rather than blocking only when Lua is not installed, because the GitHub validation workflow remains mandatory. Run `git diff --cached --check` before committing.

### Versioning and documents

Increment project and bundle versions from 1.2.1 to 1.2.2, and Android `version_code` from 4 to 5. Update the changelog, README, build guide, quality lifecycle, and review record. Label 1.2.2 as a candidate until Bob's Android build passes and the APK completes a physical-device smoke test.

## Constraints and acceptance

- Keep runtime dependencies at zero.
- Keep the generated asset set unchanged.
- Existing Lua tests must remain green; the existing `touch_guard` tests cover the multi-touch cancellation/rearm contract.
- The Python validator must check the cancel message in both controller and HUD, and require handling of both focus events.
- Every external GitHub Action reference must be a 40-character commit SHA.
- The Android build workflow must run for pull requests and fail if no APK is produced.
- Static checks are not a substitute for a Bob Android build or device test.
