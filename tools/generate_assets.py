#!/usr/bin/env python3
"""Regenerate CoinRunner3D binary assets.

Generated files are committed to the repository, so players and CI do not
need to run this script. It exists so every mesh, icon and sound has a
reviewable source instead of being an opaque binary with no provenance.

Requires Pillow for icons:  python3 -m pip install pillow

The committed emblem source is art-source/icon_emblem.png. It is cropped,
resized and colour-quantised by this script; do not replace the generated
icons by hand or the next regeneration will silently revert them.
"""
import base64
import json
import math
import pathlib
import struct
import wave

ROOT = pathlib.Path(__file__).resolve().parents[1]


def write_gltf(path, name, positions, normals, uvs, indices):
    pos = b"".join(struct.pack("<3f", *v) for v in positions)
    nor = b"".join(struct.pack("<3f", *v) for v in normals)
    uv = b"".join(struct.pack("<2f", *v) for v in uvs)
    idx = b"".join(struct.pack("<H", i) for i in indices)
    blob = pos + nor + uv + idx
    mins = [min(v[i] for v in positions) for i in range(3)]
    maxs = [max(v[i] for v in positions) for i in range(3)]
    gltf = {
        "asset": {"version": "2.0", "generator": "CoinRunner3D tools/generate_assets.py"},
        "scene": 0,
        "scenes": [{"name": name, "nodes": [0]}],
        "nodes": [{"name": name, "mesh": 0}],
        "meshes": [{
            "name": name,
            "primitives": [{
                "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                "indices": 3,
                "material": 0,
                "mode": 4,
            }],
        }],
        "materials": [{
            "name": "default",
            "doubleSided": False,
            "pbrMetallicRoughness": {
                "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                "metallicFactor": 0.0,
                "roughnessFactor": 0.85,
            },
        }],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(positions), "type": "VEC3", "min": mins, "max": maxs},
            {"bufferView": 1, "componentType": 5126, "count": len(normals), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": len(uvs), "type": "VEC2"},
            {"bufferView": 3, "componentType": 5123, "count": len(indices), "type": "SCALAR"},
        ],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(pos), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos), "byteLength": len(nor), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos) + len(nor), "byteLength": len(uv), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos) + len(nor) + len(uv), "byteLength": len(idx), "target": 34963},
        ],
        "buffers": [{
            "byteLength": len(blob),
            "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode("ascii"),
        }],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(gltf, indent=2) + "\n", encoding="utf-8")


def cube():
    faces = [
        ((0, 0, 1), [(-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)]),
        ((0, 0, -1), [(.5,-.5,-.5),(-.5,-.5,-.5),(-.5,.5,-.5),(.5,.5,-.5)]),
        ((1, 0, 0), [(.5,-.5,.5),(.5,-.5,-.5),(.5,.5,-.5),(.5,.5,.5)]),
        ((-1, 0, 0), [(-.5,-.5,-.5),(-.5,-.5,.5),(-.5,.5,.5),(-.5,.5,-.5)]),
        ((0, 1, 0), [(-.5,.5,.5),(.5,.5,.5),(.5,.5,-.5),(-.5,.5,-.5)]),
        ((0, -1, 0), [(-.5,-.5,-.5),(.5,-.5,-.5),(.5,-.5,.5),(-.5,-.5,.5)]),
    ]
    positions, normals, uvs, indices = [], [], [], []
    for normal, verts in faces:
        base = len(positions)
        positions.extend(verts)
        normals.extend([normal] * 4)
        uvs.extend([(0, 1), (1, 1), (1, 0), (0, 0)])
        indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    return positions, normals, uvs, indices


def sphere(radius=0.5, segments=14, rings=10):
    positions = [(0.0, radius, 0.0)]
    normals = [(0.0, 1.0, 0.0)]
    uvs = [(0.5, 0.0)]
    indices = []

    for ring in range(1, rings):
        phi = math.pi * ring / rings
        for seg in range(segments + 1):
            theta = 2 * math.pi * seg / segments
            x = radius * math.sin(phi) * math.cos(theta)
            y = radius * math.cos(phi)
            z = radius * math.sin(phi) * math.sin(theta)
            positions.append((x, y, z))
            length = max(0.0001, math.sqrt(x*x + y*y + z*z))
            normals.append((x / length, y / length, z / length))
            uvs.append((seg / segments, ring / rings))

    bottom = len(positions)
    positions.append((0.0, -radius, 0.0))
    normals.append((0.0, -1.0, 0.0))
    uvs.append((0.5, 1.0))

    def ring_start(ring):
        return 1 + (ring - 1) * (segments + 1)

    first = ring_start(1)
    for seg in range(segments):
        indices.extend([0, first + seg + 1, first + seg])
    for ring in range(1, rings - 1):
        a0 = ring_start(ring)
        b0 = ring_start(ring + 1)
        for seg in range(segments):
            a = a0 + seg
            b = b0 + seg
            indices.extend([a, b, a + 1, a + 1, b, b + 1])
    last = ring_start(rings - 1)
    for seg in range(segments):
        indices.extend([last + seg, bottom, last + seg + 1])
    return positions, normals, uvs, indices

def quad():
    positions = [(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)]
    normals = [(0,0,1)] * 4
    uvs = [(0,1),(1,1),(1,0),(0,0)]
    indices = [0,1,2,0,2,3]
    return positions, normals, uvs, indices


def write_model(name):
    text = f"""scene: "/assets/meshes/{name}.gltf"
materials {{
  name: "default"
  material: "/builtins/materials/model.material"
  textures {{
    sampler: "tex0"
    texture: "/assets/images/white.png"
  }}
}}
"""
    path = ROOT / "assets" / "models" / f"{name}.model"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load_artwork():
    """Fail before writing anything if icon inputs are unavailable."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise SystemExit(
            "Pillow is required before asset generation: "
            "python3 -m pip install pillow") from exc
    emblem_path = ROOT / "art-source" / "icon_emblem.png"
    if not emblem_path.is_file():
        raise SystemExit(f"missing emblem source: {emblem_path}")
    emblem = Image.open(emblem_path).convert("RGBA")
    bbox = emblem.getchannel("A").getbbox()
    if bbox:
        emblem = emblem.crop(bbox)
    return emblem


def save_quantised(image, path, colors=160):
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").quantize(
        colors=colors, method=Image.MEDIANCUT).save(path, optimize=True)


def make_icon(emblem, size=1024):
    from PIL import Image, ImageDraw
    icon = Image.new("RGB", (size, size), (10, 42, 96))
    draw = ImageDraw.Draw(icon, "RGBA")
    for i in range(16):
        y = i * size // 16
        draw.rectangle(
            [0, y, size, (i + 1) * size // 16],
            fill=(10 + i * 2, 42 + i * 5, 96 + i * 6, 255))
    # A restrained track wedge grounds the emblem without competing with it.
    draw.polygon(
        [(size * 0.20, size), (size * 0.80, size),
         (size * 0.62, size * 0.62), (size * 0.38, size * 0.62)],
        fill=(18, 28, 44, 150))
    art = emblem.copy()
    art.thumbnail((round(size * 0.98), round(size * 0.98)), Image.LANCZOS)
    icon.paste(art, ((size - art.width) // 2, (size - art.height) // 2), art)
    return icon


def write_pngs_and_icons(emblem):
    from PIL import Image
    white = Image.new("RGB", (4, 4), (255, 255, 255))
    path = ROOT / "assets" / "images" / "white.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    white.save(path, optimize=True)

    icon = make_icon(emblem, 1024)
    icon_dir = ROOT / "assets" / "app_icons"
    icon_dir.mkdir(parents=True, exist_ok=True)
    # Android legacy icons, every Defold iOS app-icon slot and the Google
    # Play 512 listing icon. The 1024 master lives once, in the iOS asset
    # catalog below, instead of being duplicated in app_icons.
    for icon_size in (36, 48, 57, 72, 76, 96, 114, 120, 144, 152, 167, 180, 192, 512):
        colors = 192 if icon_size >= 512 else 128
        save_quantised(
            icon.resize((icon_size, icon_size), Image.LANCZOS),
            icon_dir / f"icon_{icon_size}.png", colors=colors)
    stale_master = icon_dir / "icon_1024.png"
    if stale_master.exists():
        stale_master.unlink()

    # Source catalog for the proprietary Assets.car that only Xcode/actool
    # can compile on macOS. tools/build_apple_assets_macos.sh consumes this.
    xcassets = ROOT / "assets" / "ios" / "Assets.xcassets"
    appiconset = xcassets / "AppIcon.appiconset"
    appiconset.mkdir(parents=True, exist_ok=True)
    save_quantised(icon, appiconset / "icon_1024.png", colors=192)
    contents = {
        "images": [
            {
                "filename": "icon_1024.png",
                "idiom": "universal",
                "platform": "ios",
                "size": "1024x1024",
            }
        ],
        "info": {"author": "xcode", "version": 1},
    }
    (appiconset / "Contents.json").write_text(
        json.dumps(contents, indent=2) + "\n", encoding="utf-8")
    (xcassets / "Contents.json").write_text(
        json.dumps({"info": {"author": "xcode", "version": 1}}, indent=2) + "\n",
        encoding="utf-8")

    # Windows .ico with every size Defold's bundler can substitute.
    windows_dir = ROOT / "assets" / "windows"
    windows_dir.mkdir(parents=True, exist_ok=True)
    icon.quantize(colors=128, method=Image.MEDIANCUT).save(
        windows_dir / "app_icon.ico", format="ICO",
              sizes=[(256, 256), (128, 128), (64, 64), (48, 48),
                     (32, 32), (24, 24), (16, 16)])

    # macOS .iconset source; iconutil (macOS only) compiles it to .icns in
    # tools/build_apple_assets_macos.sh.
    iconset = ROOT / "assets" / "macos" / "AppIcon.iconset"
    iconset.mkdir(parents=True, exist_ok=True)
    for points, scale in ((16, 1), (16, 2), (32, 1), (32, 2), (128, 1),
                          (128, 2), (256, 1), (256, 2), (512, 1), (512, 2)):
        pixels = points * scale
        suffix = "" if scale == 1 else "@2x"
        save_quantised(
            icon.resize((pixels, pixels), Image.LANCZOS),
            iconset / f"icon_{points}x{points}{suffix}.png",
            colors=192 if pixels >= 512 else 128)

    write_feature_graphic(emblem)


def write_feature_graphic(emblem):
    """Google Play feature graphic (1024x500) using the same emblem."""
    from PIL import Image, ImageDraw, ImageFont

    width, height = 1024, 500
    graphic = Image.new("RGB", (width, height), (10, 42, 96))
    draw = ImageDraw.Draw(graphic, "RGBA")
    for i in range(12):
        y = i * height // 12
        draw.rectangle(
            [0, y, width, (i + 1) * height // 12],
            fill=(10 + i * 3, 42 + i * 7, 96 + i * 8, 255))
    draw.polygon([(300, 500), (900, 500), (760, 250), (470, 250)],
                 fill=(18, 28, 44, 145))
    art = emblem.copy()
    art.thumbnail((650, 470), Image.LANCZOS)
    graphic.paste(art, (width - art.width - 18, (height - art.height) // 2), art)

    try:
        title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 58)
        subtitle_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 30)
    except OSError as exc:
        raise SystemExit(
            "DejaVuSans-Bold.ttf is required for a reproducible feature "
            "graphic; install fonts-dejavu-core") from exc
    draw.text((42, 176), "CoinRunner", font=title_font,
              fill=(255, 255, 255, 255), stroke_width=3,
              stroke_fill=(8, 28, 58, 255))
    draw.text((42, 242), "3D", font=title_font,
              fill=(255, 224, 92, 255), stroke_width=3,
              stroke_fill=(8, 28, 58, 255))
    draw.text((44, 330), "RUN  JUMP  SLIDE", font=subtitle_font,
              fill=(255, 255, 255, 255), stroke_width=2,
              stroke_fill=(8, 28, 58, 255))
    store_dir = ROOT / "assets" / "store"
    save_quantised(graphic, store_dir / "feature_graphic.png", colors=192)

def tone_samples(duration, fn, sample_rate=22050):
    count = int(duration * sample_rate)
    samples = []
    for i in range(count):
        t = i / sample_rate
        envelope = min(1.0, i / 160) * max(0.0, 1.0 - i / count) ** 0.65
        value = max(-1.0, min(1.0, fn(t, i) * envelope))
        samples.append(int(value * 32767))
    return samples


def write_wav(name, samples, sample_rate=22050):
    path = ROOT / "assets" / "sounds" / f"{name}.wav"
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(b"".join(struct.pack("<h", s) for s in samples))


def write_sound(name, gain):
    text = f"""sound: "/assets/sounds/{name}.wav"
looping: 0
group: "sfx"
gain: {gain}
pan: 0.0
speed: 1.0
"""
    path = ROOT / "assets" / "sounds" / f"{name}.sound"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_sounds():
    write_wav("coin", tone_samples(0.18, lambda t, i: 0.55 * math.sin(2*math.pi*(1320 if t < 0.08 else 1760)*t)))
    write_wav("jump", tone_samples(0.20, lambda t, i: 0.42 * math.sin(2*math.pi*(320 + 1500*t)*t)))
    write_wav("slide", tone_samples(0.20, lambda t, i: 0.30 * math.sin(2*math.pi*(520 - 900*t)*t)))
    write_wav("swipe", tone_samples(0.10, lambda t, i: 0.24 * math.sin(2*math.pi*(700 + 1800*t)*t)))
    write_wav("click", tone_samples(0.07, lambda t, i: 0.38 * math.sin(2*math.pi*840*t)))
    seed = 987654321
    def noise(t, i):
        nonlocal seed
        seed = (1103515245 * seed + 12345) % 2147483648
        return ((seed / 2147483648) * 2 - 1) * 0.55 + 0.35 * math.sin(2*math.pi*82*t)
    write_wav("crash", tone_samples(0.38, noise))
    for name, gain in (("coin",0.75),("jump",0.65),("slide",0.55),("swipe",0.45),("click",0.6),("crash",0.85)):
        write_sound(name, gain)


def main():
    emblem = load_artwork()
    write_gltf(ROOT / "assets/meshes/cube.gltf", "cube", *cube())
    write_gltf(ROOT / "assets/meshes/sphere.gltf", "sphere", *sphere())
    write_gltf(ROOT / "assets/meshes/quad.gltf", "quad", *quad())
    for name in ("cube", "sphere", "quad"):
        write_model(name)
    write_pngs_and_icons(emblem)
    write_sounds()
    print("Assets generated in", ROOT / "assets")


if __name__ == "__main__":
    main()
