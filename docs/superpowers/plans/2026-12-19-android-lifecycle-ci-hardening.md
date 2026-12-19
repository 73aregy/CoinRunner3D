# Android Lifecycle and CI Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix stale HUD/controller input after app focus transitions and harden Android CI without replacing the current Defold game or adding runtime dependencies.

**Architecture:** Reuse the existing, tested `main/touch_guard.lua` multi-touch state machine. Add one `cancel_touch` message from the controller to reset HUD input state on focus changes. Retain verified immutable workflow action pins and run Android debug packaging on pull requests.

**Tech Stack:** Defold 1.14.2, Lua 5.4, Python 3, GitHub Actions, Bob, Java 25.

**Spec:** `docs/superpowers/specs/2026-12-19-android-lifecycle-and-ci-hardening-design.md`

## Global Constraints

- Preserve the existing Defold 1.14.2 project and all existing game assets.
- Add no runtime libraries, native extensions, or new engine.
- Keep existing actions `touch` and `touch_multi` distinct; preserve `main/touch_guard.lua`.
- Focus changes reset stale input, and focus regain never automatically resumes a paused run.
- Keep Java 25 and Bob 1.14.2 pinned for CI.
- Increment Android version code from 4 to 5 for project version 1.2.2.

## Review Focus

- Focus is lost while a pause-button press is in progress; no stale click may fire on return.
- The app is backgrounded during a multi-touch gesture; stale finger IDs must not block the next independent gesture.
- Focus regain must leave a previously running game paused until the user resumes it.
- Single-touch input must continue working after the `touch_multi` workflow wiring is checked.
- All external workflow actions must remain pinned after Dependabot updates.

---

### Task 1: Reproduce and validate the stale HUD input lifecycle gap

**Files:**
- Modify: `tools/validate_project.py`
- Modify: `tests/run_tests.lua` only if a new pure `touch_guard` regression case is needed.

**Interfaces:**
- Consumes: existing `touch_guard.new()`, `touch_guard.update()`, and `touch_guard.accept_single()`.
- Produces: validator checks for the touch-guard resource, distinct binding actions, focus lost/gained handling, and HUD cancellation handling.

- [x] Step 1: Add validator assertions that `main/touch_guard.lua` is required, `TOUCH_MULTI` uses `touch_multi` rather than `touch`, controller handles focus gained/lost and sends `cancel_touch`, and HUD resets guard/pressed state on `cancel_touch`.
- [x] Step 2: Ran the validator before implementation; it reported the missing focus-gained/HUD-cancel wiring. The regression was reproduced at the static integration boundary.
- [x] Step 3: Confirmed the existing `touch_guard` suite already covers blocked multi-touch, all-fingers-released, and independent-press re-arm; no duplicate module or redundant test was added.
- [x] Step 4: Ran the Lua suite and validator after the changes (5,217 Lua checks; 840 project checks at final review).

### Task 2: Reset controller and HUD input on focus changes

**Files:**
- Modify: `main/game_controller.script`
- Modify: `gui/hud.gui_script`

**Interfaces:**
- Consumes: existing `clear_touch_tracking(self)` and `touch_guard.new()`.
- Produces: `cancel_touch` message handled by the HUD; focus-lost and focus-gained events clear both tracking states; focus loss still pauses/checkpoints.

- [x] Step 1: Implemented `HASH_CANCEL_TOUCH` and send it to `/hud#hud` after clearing controller input state on `WINDOW_EVENT_FOCUS_LOST` and `WINDOW_EVENT_FOCUS_GAINED`.
- [x] Step 2: Kept `pause_game(self, false)` on focus loss; focus gained only clears stale input and never auto-resumes.
- [x] Step 3: Added HUD handling for `cancel_touch` that calls `clear_pause_touch(self)` and assigns `self.touch_state = touch_guard.new()`.
- [x] Step 4: Lua syntax, full Lua suite, and project validator passed in the final run.

### Task 3: Harden GitHub Actions and validate Android on PRs

**Files:**
- Modify: `.github/workflows/build-android.yml`
- Modify: `tools/validate_project.py`
- Review and retain: `.github/workflows/validate.yml`, `.github/workflows/release-android.yml`, `.github/dependabot.yml`

**Interfaces:**
- Produces: immutable action references (full 40-character SHA) and Android debug packaging on `pull_request`.

- [x] Step 1: Added validator assertions that each external `uses:` reference is pinned to a full 40-character SHA.
- [x] Step 2: Verified the baseline was missing the Android PR trigger; all current action pins are immutable SHAs.
- [x] Step 3: Retained verified checkout v7.0.1 (`3d3c42e5…`), setup-java v6.3.0 (`d1374f8a…`), and upload-artifact v7.0.2 (`cf430e03…`) commit pins; added `pull_request` to Android debug build triggers. Existing minimal permissions and signing-secret handling remain.
- [x] Step 4: Validator and YAML parsing passed; all external actions use full pinned SHAs and Android packaging runs on pull requests.

### Task 4: Version, release notes, and final verification

**Files:**
- Modify: `game.project`
- Modify: `CHANGELOG.md`
- Modify: `README.md`
- Modify: `docs/BUILDING.md`
- Modify: `docs/REVIEW_2026-12-19.md`
- Modify: `docs/QUALITY_LIFECYCLE.md`

**Interfaces:**
- Produces: project version 1.2.2 and Android version code 5, plus an auditable release checklist.

- [x] Step 1: Updated project, iOS and macOS bundle versions to 1.2.2 and Android version code to 5; recorded the focus input reset and CI change in the changelog.
- [x] Step 2: Updated README, build guide, lifecycle, changelog and review record; static checks, APK artifacts, signing secrets and device acceptance are described as separate gates.
- [x] Step 3: Final validator (840 checks), Lua suite (5,217 checks), syntax checks (9 files), YAML parsing, generated-asset reproducibility, and ZIP integrity passed.
- [x] Step 4: Reviewed the changes. Bob resource/Android build and physical-device testing were not run in this container; GitHub Actions and a device smoke test remain release gates.

### Task 5: Add safe publish preflight for Termux

**Files:**
- Modify: `tools/publish_github.sh`
- Modify: `tools/validate_project.py`
- Modify: `README.md`
- Modify: `docs/BUILDING.md`
- Modify: `docs/QUALITY_LIFECYCLE.md`
- Modify: `docs/REVIEW_2026-12-19.md`

**Interfaces:**
- Produces: a publish helper that verifies source validity before staging, runs Lua 5.4 tests when available, warns clearly if they are not installed, and rejects staged whitespace errors.

- [x] Step 1: Added validator assertions for local project validation, optional Lua 5.4 tests, and `git diff --cached --check`; observed three expected failures before changing the publish helper.
- [x] Step 2: Added preflight checks before repository initialization/staging and a staged whitespace check; updated the stale v1.2.1 error message.
- [x] Step 3: Ran `bash -n tools/publish_github.sh` and `python3 tools/validate_project.py`; both passed (840 checks).


### Final candidate evidence

- [x] Re-ran the project validator: 840 checks passed.
- [x] Re-ran Lua 5.4 runtime suite: 5,217 checks passed; syntax valid for 9 Lua/script files.
- [x] Parsed all workflow and Dependabot YAML successfully.
- [x] Confirmed generated assets and `main/main.collection` are byte-for-byte reproducible across a second generation pass.
- [x] Confirmed the publishing helper runs the validator, optional Lua 5.4 tests, whitespace checks, validates remote ancestry, and never force-pushes.
- [x] Packaged this work as `CoinRunner3D-v1.2.2-RC1.zip`; Bob/Android bundle and device tests remain open release gates.


### Task 6: Keep inferred Git identity repository-local

**Files:**
- Modify: `tools/publish_github.sh`
- Modify: `tools/validate_project.py`
- Modify: `docs/BUILDING.md`

**Interfaces:**
- Produces: a first-publish flow that initializes Git before writing `user.name` and `user.email`, and uses `git config --local` only.

- [x] Step 1: Added regression assertions for local identity and initialization ordering; the validator failed with the two expected errors (840 checks).
- [x] Step 2: Moved Git initialization before identity setup and changed both identity writes to `git config --local`.
- [x] Step 3: Updated Termux documentation and re-ran the validator (840 checks) plus `bash -n tools/publish_github.sh`.

### Final review

- Final review: self-review (no independent sub-agent dispatch tool was available in this session); reviewed changed controller/HUD lifecycle, input bindings, publish-helper ordering, GitHub workflow permissions/pins, release secret handling, licensing scope and documentation.
- No remaining Critical/Important defect was found in the implemented focus-reset and guarded-publish changes after the isolated publish dry-run.
- Open release gates remain explicit: Bob/Android CI build, physical-device acceptance, commercial rights evidence for the emblem-derived artwork, and Arabic localization/RTL font validation.
