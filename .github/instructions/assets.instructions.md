---
applyTo: "assets/**/*,art-source/**/*,tools/generate_assets.py,tools/generate_collection.py"
---

Follow `AGENTS.md` and `docs/ASSET_PROVENANCE.md`.

- Treat `art-source/` as editable source and generated `assets/` as outputs.
- Regenerate with the pinned requirements in `tools/requirements-assets.txt`.
- Keep Android/iOS/macOS icon dimensions, formats and alpha constraints aligned with `game.project` and `tools/validate_project.py`.
- Do not claim source illustration rights are cleared until creator/source and commercial permissions are recorded.
- Keep meshes low-poly and compact; do not add large textures or external asset packs without a size and licence review.
- Review generated image/mesh diffs visually and with the project validator.
