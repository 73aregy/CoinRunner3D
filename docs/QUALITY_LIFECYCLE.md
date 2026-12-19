# CoinRunner3D — Quality and Release Lifecycle

## الحالة الحالية

- Project: `1.2.2`, Android `version_code = 5`.
- Engine: Defold `1.14.2` (pinned in all Bob workflows), Java `25`.
- Android: `targetSdkVersion = 36`, the Google Play minimum for new apps and updates submitted from 31 August 2026.
- Runtime dependencies: no third-party Lua modules and no native extensions.
- Content: procedural low-poly primitives and generated short mono WAV effects. App icons/store art are derived from `art-source/icon_emblem.png`; its rights evidence still needs to be documented (see asset provenance).
- Gameplay: fixed pools for coins, obstacles and scenery; no per-run factory creation.

## Gates before a public release

| Gate | Automated evidence | Remaining manual evidence |
| --- | --- | --- |
| Source integrity | project validator, Lua test suite, Lua syntax, reproducible collection generation | none for static checks |
| Defold compatibility | Bob headless resource build in `Validate` | open in Defold Editor and run scene |
| Android packaging | APK workflow creates and uploads an Artifact only after bundle exists | install APK on a physical device |
| Gameplay acceptance | deterministic pure-Lua tests for movement, collision rules, spawn fairness, save normalization, swipe classification and multitouch gate | actual touch, HUD, sound, pause/resume, background/foreground, collision feel |
| Performance | static object/pool limits, low asset footprint, 60 Hz project setting | profile low/mid/high Android devices; verify sustained frame pacing and thermal behavior |
| Store release | signed AAB workflow with required secrets and cleanup | verify Play Console policy/target API, signing key backup, listing, screenshots and privacy declarations |
| Other platforms | source assets for iOS/macOS/Windows | no CI build/sign/release workflow is currently provided for those platforms |

## Risks and disposition

### High — no successful Bob build or device smoke test recorded for this candidate

The static checks do not prove that Bob compiles the project or that a specific Android GPU renders it correctly. Treat `1.2.2` as a quality candidate until the GitHub `Validate` and `Build Android APK` runs succeed and the downloaded APK is installed and played on a real phone.

### High — source illustration rights are not yet evidenced

`art-source/icon_emblem.png` is the source for the app icons and store feature graphic, but its creator and usage permissions are not yet recorded. The repository MIT file is not proof that this illustration may be commercially redistributed. Before commercial distribution, record creator/source and terms or replace it with a project-owned/licensed source; see `docs/ASSET_PROVENANCE.md`.

### Medium — art is deliberately low-poly and visually inconsistent with store key art

The in-game player is composed from simple cube/sphere meshes. The result is lightweight and avoids adding runtime assets, but is a prototype/stylized visual set, not a final character rig. The store feature graphic is more detailed than the shipped player and is promotional art rather than an actual gameplay screenshot. Align the marketing image with the game before store publication.

### Medium — scene object capacity is nearly full

The current scene has 157 embedded instances against `[collection] max_instances = 160`, leaving only three spare slots. Do not add scene instances casually; if the design needs more, increase the limit deliberately and rerun validation/Bob build.

### Medium — interface localization is not complete

The HUD strings are English. Arabic README/project notes do not mean the in-game interface is Arabic-ready. Add a string table and right-to-left layout review before marketing the game as bilingual.

### Medium — device performance is not measured yet

The project is configured for 60 Hz, MSAA 2x, bounded object pools and small meshes/audio. Those are design constraints, not a measured FPS guarantee. Capture frame-time, memory and thermal behavior on real devices before choosing quality tiers.

### Low — asset regeneration environment

`Pillow==12.3.0` is pinned for reproducible generated images. Keep the version stable when regenerating and review binary diffs before committing.

### Low — release credentials

Never commit signing stores, private keys, passwords or `.env` files. Keep an offline backup of the production keystore and recovery details. Do not generate a new production key after publishing the app unless the platform supports the intended key-rotation flow.

## Multi-touch contract

`MOUSE_BUTTON_LEFT` remains bound to `touch` for single touch and desktop mouse. `TOUCH_MULTI` uses the separate `touch_multi` action. If a second finger arrives, the current swipe/tap is cancelled and the controller remains blocked through the final release event. A new independent press re-arms touch input. The HUD applies the same guard so a cancelled two-finger gesture cannot accidentally press the pause button. On focus lost and focus gained, the controller sends `cancel_touch` to the HUD; both guards and any pressed pause-button state are reset. Focus regain never auto-resumes the game.

## AI coding agents and repository automation

- `AGENTS.md` is the shared contract for Codex and other coding agents.
- `.github/copilot-instructions.md` and scoped `.github/instructions/` files provide GitHub Copilot with repository and path-specific context.
- `CONTRIBUTING.md` and the pull-request template require reproducible test evidence and an explicit release-risk review.
- `tools/publish_github.sh` provides a guarded Termux publish path. It checks `gh` authentication, repository identity and remote history, sets any inferred noreply Git identity in repository-local config only, and never force-pushes.
- Superpowers is connected and was used for brainstorming, systematic debugging, implementation planning, TDD and verification. Repository instruction files remain usable by other compatible agents independently; no separate sub-agent dispatch runtime was available in this session.

## Release sequence

1. Make one focused change; do not rewrite the project or upgrade multiple unrelated engine dependencies in the same patch.
2. Run `python3 tools/validate_project.py`, `lua5.4 tests/run_tests.lua`, and Lua syntax checks.
3. Regenerate the collection and ensure `main/main.collection` has no unreviewed diff. When regenerating images, use the pinned Pillow requirement and visually inspect icon/store assets.
4. Use `tools/publish_github.sh` from Termux for the guarded push. It runs the project validator, runs Lua 5.4 tests when installed, checks staged whitespace, rejects unexpected remote history and never force-pushes. Require `Validate` (including Bob headless) to pass. `Build Android APK` also runs on pull requests and must pass before merge.
5. Download the `Build Android APK` artifact, install it, and execute the acceptance checklist above.
6. Only after smoke-test acceptance, configure GitHub Actions signing secrets and run `Release Android AAB`.
7. Increment `version_code` for every Android release candidate accepted by distribution; keep the bundle versions aligned with the project version.
8. Keep the release notes, CI logs, artifact checksum, and the tested commit SHA together.

## Acceptance checklist

- [ ] Fresh install launches and reaches the ready screen.
- [ ] Tap starts; swipe left/right changes one lane; swipe up jumps; swipe down slides.
- [ ] Two simultaneous fingers cancel the current gesture; the final release does not start/retry/pause the game.
- [ ] Pause button, P/Esc, Android Back, resume and app focus loss/regain work; returning from background does not auto-resume or retain stale touch IDs.
- [ ] Coin pickup increments once; barrier/overhead/block outcomes match jump/slide states.
- [ ] Best score survives process termination and app restart.
- [ ] Sound is audible and not duplicated; orientation/safe areas do not hide controls.
- [ ] No crashes, visual clipping or persistent frame-time spikes during a 10-minute run.
- [ ] CI validates and Bob builds the Android APK; the artifact installs on the target device.
