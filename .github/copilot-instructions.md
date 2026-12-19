# Repository instructions for GitHub Copilot

Read the root `AGENTS.md` before changing anything. It defines the project architecture, source-of-truth files, minimal-change policy, required tests, release gates and security rules.

Also consult:
- `docs/QUALITY_LIFECYCLE.md` for release status and unresolved risks.
- `docs/ASSET_PROVENANCE.md` before changing, licensing or distributing art.
- `docs/BUILDING.md` before changing Bob, Android packaging or signing workflows.

Do not introduce a new engine, third-party runtime dependency, native extension or large asset bundle without a written justification and review of size/licensing/platform impact. Do not claim a build/device check passed unless its log or test evidence exists.
