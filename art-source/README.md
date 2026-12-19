# Art source

`icon_emblem.png` is the project emblem source used by
`tools/generate_assets.py` for app icons and the store feature graphic.
The committed source is cropped, resized to 1024 px wide and colour-quantised
to keep the repository small while preserving the alpha channel.
Regenerate derived artwork with:

```bash
python3 tools/generate_assets.py
```
