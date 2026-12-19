#!/usr/bin/env python3
"""Static validation for CoinRunner3D.

This does not replace a Defold/Bob build. It catches the mistakes that are
cheap to catch before CI: missing resources, broken references, pool count
drift, invalid assets, version drift and workflow security regressions.
The validator reports every problem it can instead of crashing on the first
missing or malformed file.
"""
import base64
import configparser
import json
import pathlib
import re
import struct
import sys
import wave

ROOT = pathlib.Path(__file__).resolve().parents[1]
ERRORS = []
CHECKS = 0


def check(condition, message):
    global CHECKS
    CHECKS += 1
    if not condition:
        ERRORS.append(message)
    return bool(condition)


def read(rel):
    path = ROOT / rel
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        check(False, f"cannot read {rel}: {exc}")
        return None


def png_info(path):
    try:
        data = path.read_bytes()[:26]
    except OSError:
        return None
    if len(data) < 26 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return width, height, data[25]  # colour type: 2=RGB, 3=palette, 6=RGBA


def resource_exists(resource):
    if resource.startswith("/builtins/"):
        return True
    rel = resource.lstrip("/")
    if (ROOT / rel).exists():
        return True
    return rel.endswith("c") and (ROOT / rel[:-1]).exists()


def config_value(parser, section, key):
    if not parser.has_section(section) or not parser.has_option(section, key):
        check(False, f"game.project missing [{section}] {key}")
        return None
    return parser.get(section, key)


def config_int(parser, section, key):
    value = config_value(parser, section, key)
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        check(False, f"game.project [{section}] {key} must be an integer")
        return None


def lua_number(text, name):
    match = re.search(rf"^M\.{name}\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*$",
                      text or "", flags=re.MULTILINE)
    check(match is not None, f"config.lua missing numeric constant {name}")
    return float(match.group(1)) if match else None


def main():
    required = [
        "game.project",
        "main/main.collection",
        "main/game_controller.script",
        "main/config.lua",
        "main/gesture_input.lua",
        "main/touch_guard.lua",
        "main/player_logic.lua",
        "main/spawn_logic.lua",
        "main/save_logic.lua",
        "main/camera.camera",
        "gui/hud.gui",
        "gui/hud.gui_script",
        "input/game.input_binding",
        "tests/run_tests.lua",
        ".github/workflows/validate.yml",
        ".github/workflows/build-android.yml",
        ".github/workflows/release-android.yml",
        ".github/dependabot.yml",
        ".gitignore",
        ".gitattributes",
        "README.md",
        "CHANGELOG.md",
        "LICENSE",
        "docs/REVIEW_2026-12-19.md",
        "docs/BUILDING.md",
        "docs/GAME_DESIGN.md",
        "docs/QUALITY_LIFECYCLE.md",
        "docs/ASSET_PROVENANCE.md",
        "tools/requirements-assets.txt",
        "tools/generate_assets.py",
        "tools/generate_collection.py",
        "tools/validate_project.py",
        "tools/build_apple_assets_macos.sh",
        "tools/publish_github.sh",
        "AGENTS.md",
        "CONTRIBUTING.md",
        ".github/copilot-instructions.md",
        ".github/instructions/defold-lua.instructions.md",
        ".github/instructions/assets.instructions.md",
        ".github/PULL_REQUEST_TEMPLATE.md",
        "art-source/icon_emblem.png",
        "art-source/README.md",
        "assets/images/white.png",
        "assets/store/feature_graphic.png",
        "assets/windows/app_icon.ico",
        "assets/ios/LaunchScreen.storyboard",
        "assets/ios/Assets.xcassets/Contents.json",
        "assets/ios/Assets.xcassets/AppIcon.appiconset/Contents.json",
        "assets/ios/Assets.xcassets/AppIcon.appiconset/icon_1024.png",
        "assets/app_icons/icon_512.png",
    ]
    for rel in required:
        check((ROOT / rel).is_file(), f"missing required file: {rel}")

    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        check(not re.search(r"_1\.[^.]+$", path.name),
              f"duplicate sync file must be removed: {rel}")
        check("__dot__" not in rel.parts and not path.name.startswith("__dot__"),
              f"encoded dotfile must be decoded before shipping: {rel}")

    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    try:
        parser.read(ROOT / "game.project", encoding="utf-8")
    except (OSError, configparser.Error) as exc:
        check(False, f"cannot parse game.project: {exc}")

    version = config_value(parser, "project", "version")
    check(config_value(parser, "project", "title") == "CoinRunner3D",
          "project title must be CoinRunner3D")
    check(version is not None and re.fullmatch(r"\d+\.\d+\.\d+", version) is not None,
          "project version must be semantic x.y.z")
    for section in ("ios", "osx"):
        check(config_value(parser, section, "bundle_version") == version,
              f"[{section}] bundle_version must match project version")
    changelog = read("CHANGELOG.md") or ""
    check(version is not None and f"## {version}" in changelog,
          "CHANGELOG.md must contain an entry for the project version")

    version_code = config_int(parser, "android", "version_code")
    minimum_sdk = config_int(parser, "android", "minimum_sdk_version")
    target_sdk = config_int(parser, "android", "target_sdk_version")
    check(version_code is not None and version_code >= 1,
          "Android version_code must be positive")
    check(minimum_sdk is not None and minimum_sdk >= 24,
          "Android minimum_sdk_version must be at least 24")
    check(target_sdk is not None and minimum_sdk is not None and target_sdk >= minimum_sdk,
          "Android target_sdk_version must be at least minimum_sdk_version")
    check(target_sdk is not None and target_sdk >= 36,
          "new Google Play submissions in 2026 require target API 36 or higher")
    main_collection = config_value(parser, "bootstrap", "main_collection")
    input_binding = config_value(parser, "input", "game_binding")
    check(main_collection is not None and resource_exists(main_collection),
          "main_collection does not resolve")
    check(input_binding is not None and resource_exists(input_binding),
          "input binding does not resolve")
    check(config_int(parser, "display", "width") == 720, "display width must stay 720")
    check(config_int(parser, "display", "height") == 1280, "display height must stay 1280")
    samples = config_int(parser, "display", "samples")
    check(samples is not None and samples <= 2, "display samples must stay at most 2")
    package = config_value(parser, "android", "package") or ""
    check(re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", package) is not None,
          "Android package id is invalid")

    for section in ("android", "ios"):
        if not parser.has_section(section):
            continue
        for key, value in parser.items(section):
            match = re.fullmatch(r"app_icon_(\d+)x(\d+)", key)
            if not match:
                continue
            expected = (int(match.group(1)), int(match.group(2)))
            path = ROOT / value.lstrip("/")
            check(path.is_file(), f"missing {section} icon {value}")
            if path.is_file():
                info = png_info(path)
                check(info is not None and info[:2] == expected,
                      f"{section} icon {value} must be {expected}")
                check(info is not None and info[2] in (2, 3),
                      f"{section} icon {value} must not carry an alpha channel")

    for section, key in (("ios", "icons_asset"), ("ios", "launch_screen"),
                         ("osx", "app_icon")):
        if parser.has_section(section) and parser.has_option(section, key):
            value = parser.get(section, key)
            check(resource_exists(value), f"[{section}] {key} does not resolve: {value}")

    # Every absolute Defold resource path in text resources must resolve.
    text_suffixes = {".collection", ".script", ".gui", ".gui_script",
                     ".model", ".sound", ".camera", ".lua"}
    resource_pattern = re.compile(r'"(/[A-Za-z0-9_./-]+\.[A-Za-z0-9_]+)"')
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix not in text_suffixes:
            continue
        if "tools" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        normalized = text.replace('\\"', '"')
        for resource in resource_pattern.findall(normalized):
            check(resource_exists(resource),
                  f"{path.relative_to(ROOT)} references missing {resource}")
        check(".dae" not in text,
              f"{path.relative_to(ROOT)} still references removed Collada format")
        check("TODO" not in text and "FIXME" not in text,
              f"{path.relative_to(ROOT)} contains TODO/FIXME")

    for path in list(ROOT.rglob("*.lua")) + list(ROOT.rglob("*.script")) + list(ROOT.rglob("*.gui_script")):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for module in re.findall(r'require\s*\(?\s*"([A-Za-z0-9_.]+)"', text):
            module_path = ROOT / (module.replace(".", "/") + ".lua")
            check(module_path.is_file(),
                  f"{path.relative_to(ROOT)} requires missing module {module}")

    config_text = read("main/config.lua") or ""
    collection_text = read("main/main.collection") or ""
    collection_ids = re.findall(r'embedded_instances \{\s+id: "([^"]+)"', collection_text)
    check(len(collection_ids) == len(set(collection_ids)),
          "collection instance ids must be unique")
    model_components = collection_text.count('component: \\"/assets/models/')
    max_instances = config_int(parser, "collection", "max_instances")
    max_models = config_int(parser, "model", "max_count")
    max_gui = config_int(parser, "gui", "max_count")
    max_sounds = config_int(parser, "sound", "max_component_count")
    check(max_instances is not None and len(collection_ids) <= max_instances,
          "collection instance count exceeds [collection] max_instances")
    check(max_models is not None and model_components <= max_models,
          "model component count exceeds [model] max_count")
    check(max_gui is not None and 1 <= max_gui <= 4, "[gui] max_count must stay small")
    check(max_sounds is not None and 6 <= max_sounds <= 16,
          "[sound] max_component_count must cover six sounds without excess")

    for constant, prefix in (("COIN_POOL_SIZE", "coin"),
                             ("OBSTACLE_POOL_SIZE", "obstacle"),
                             ("STRIPE_COUNT", "stripe"),
                             ("CLOUD_COUNT", "cloud")):
        expected = lua_number(config_text, constant)
        if expected is not None:
            actual = len([i for i in collection_ids if re.fullmatch(rf"{prefix}_\d+", i)])
            check(actual == int(expected), f"{prefix} count {actual} != config {constant} {expected:g}")
    for constant, prefixes in (("POST_COUNT_PER_SIDE", ("post_l", "post_r")),
                               ("BUSH_COUNT_PER_SIDE", ("bush_l", "bush_r"))):
        expected = lua_number(config_text, constant)
        if expected is not None:
            for prefix in prefixes:
                actual = len([i for i in collection_ids if re.fullmatch(rf"{prefix}_\d+", i)])
                check(actual == int(expected),
                      f"{prefix} count {actual} != config {constant} {expected:g}")
    for constant in ("STRIPE_SPACING", "POST_SPACING", "BUSH_SPACING",
                     "CLOUD_SPACING", "COIN_SPACING", "OBSTACLE_COIN_LEAD",
                     "PATTERN_CLEARANCE", "PLAYER_HALF_DEPTH", "PLAYER_HALF_WIDTH"):
        value = lua_number(config_text, constant)
        check(value is not None and value > 0, f"{constant} must be positive")

    for instance_id in ("controller", "camera", "hud", "ground", "track",
                        "player_body", "player_head", "player_cap"):
        check(instance_id in collection_ids, f"collection missing instance {instance_id}")

    gui_text = read("gui/hud.gui") or ""
    gui_ids = set(re.findall(r'^\s+id: "([^"]+)"', gui_text, flags=re.MULTILINE))
    gui_script = read("gui/hud.gui_script") or ""
    for node_id in re.findall(r'gui\.get_node\("([^"]+)"\)', gui_script):
        check(node_id in gui_ids, f"hud.gui_script references missing GUI node {node_id}")
    max_nodes_match = re.search(r"max_nodes:\s*(\d+)", gui_text)
    check(max_nodes_match is not None, "hud.gui missing max_nodes")
    if max_nodes_match:
        max_nodes = int(max_nodes_match.group(1))
        check(len(gui_ids) <= max_nodes <= 32,
              "hud.gui max_nodes must cover authored nodes without excess")
    check("/builtins/fonts/default.font" in gui_text,
          "HUD must use the supported built-in default font")
    check("clear_pause_touch" in gui_script,
          "HUD must clear stale pause-button touches")
    check('require "main.touch_guard"' in gui_script,
          "HUD must use the shared multi-touch guard")
    check("touch_guard.accept_single" in gui_script,
          "HUD must prevent multitouch from leaking into pause-button taps")
    check('HASH_CANCEL_TOUCH = hash("cancel_touch")' in gui_script,
          "HUD must define the controller touch-cancellation message")
    check("message_id == HASH_CANCEL_TOUCH" in gui_script,
          "HUD must handle controller touch-cancellation messages")
    cancel_handler = re.search(
        r"if message_id == HASH_CANCEL_TOUCH then(.*?)\n    end\n    if message_id ~= HASH_HUD_UPDATE",
        gui_script, flags=re.DOTALL)
    check(cancel_handler is not None and "clear_pause_touch(self)" in cancel_handler.group(1),
          "HUD must clear a pressed pause button on focus cancellation")
    check(cancel_handler is not None and "self.touch_state = touch_guard.new()" in cancel_handler.group(1),
          "HUD must reset its multi-touch tracker on focus cancellation")

    binding_text = read("input/game.input_binding") or ""
    bound_actions = set(re.findall(r'action: "([^"]+)"', binding_text))
    for action in ("left", "right", "up", "down", "jump", "pause", "restart", "touch", "touch_multi"):
        check(action in bound_actions, f"input action {action} is not bound")
    check("KEY_BACK" in binding_text, "Android KEY_BACK must be bound")
    mouse_trigger = re.search(
        r'mouse_trigger\s*\{[^}]*input:\s*MOUSE_BUTTON_LEFT[^}]*action:\s*"([^"]+)"',
        binding_text, flags=re.DOTALL)
    multi_trigger = re.search(
        r'touch_trigger\s*\{[^}]*input:\s*TOUCH_MULTI[^}]*action:\s*"([^"]+)"',
        binding_text, flags=re.DOTALL)
    check(mouse_trigger is not None, "single-touch mouse binding must exist")
    check(multi_trigger is not None, "TOUCH_MULTI must have its own binding")
    check(mouse_trigger is None or multi_trigger is None
          or mouse_trigger.group(1) != multi_trigger.group(1),
          "TOUCH_MULTI must not reuse the single-touch action")

    controller_text = read("main/game_controller.script") or ""
    for needle, message in (
        ("WINDOW_EVENT_FOCUS_LOST", "controller must auto-pause when the app loses focus"),
        ("WINDOW_EVENT_FOCUS_GAINED", "controller must clear stale touch state when focus returns"),
        ('HASH_CANCEL_TOUCH = hash("cancel_touch")', "controller must define the HUD touch-cancellation message"),
        ('msg.post("/hud#hud", HASH_CANCEL_TOUCH)', "controller must reset HUD touch state on focus changes"),
        ("reset_window_touch_state(self)", "controller must route focus transitions through one touch reset"),
        ("go.set_scale", "controller must use go.set_scale for non-uniform scale"),
        ("spawn_logic.is_fair(pattern)", "controller must check pattern fairness before planting"),
        ("pattern_counts(pattern)", "controller must preflight pool capacity"),
        ("next_gap(", "controller must clear the coin tail when scheduling"),
        ("checkpoint_best_score", "controller must checkpoint/retry best-score saves"),
        ("save_dirty", "controller must track failed best-score saves"),
        ('require "main.touch_guard"', "controller must use the shared multi-touch guard"),
        ("touch_guard.accept_single", "controller must block cancelled multi-touch gestures"),
        ("type(action.x) ~= \"number\"", "controller must guard missing pointer coordinates"),
    ):
        check(needle in controller_text, message)
    check("original_next_pattern" not in (read("main/spawn_logic.lua") or ""),
          "spawn_logic must not contain wrapper-patch code")
    check("pattern_extent" in (read("main/spawn_logic.lua") or ""),
          "spawn_logic must expose pattern_extent")

    # glTF assets, including degenerate-triangle detection.
    for name in ("cube", "sphere", "quad"):
        path = ROOT / f"assets/meshes/{name}.gltf"
        check(path.is_file(), f"missing mesh {name}.gltf")
        if not path.is_file():
            continue
        try:
            gltf = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            check(False, f"{name}.gltf is not valid JSON: {exc}")
            continue
        check(gltf.get("asset", {}).get("version") == "2.0",
              f"{name}.gltf must be glTF 2.0")
        try:
            material = gltf["materials"][0]
            check(material["name"] == "default",
                  f"{name}.gltf material must be named default")
            check(material.get("doubleSided") is False,
                  f"{name}.gltf must not disable backface culling")
            check(gltf["meshes"][0]["name"] == name,
                  f"{name}.gltf mesh name must match model.set_mesh_enabled id")
            buffer = gltf["buffers"][0]
            decoded = base64.b64decode(buffer["uri"].split(",", 1)[1])
            check(len(decoded) == buffer["byteLength"],
                  f"{name}.gltf buffer length mismatch")
            position_accessor = gltf["accessors"][0]
            check("min" in position_accessor and "max" in position_accessor,
                  f"{name}.gltf POSITION accessor needs min/max")
            primitive = gltf["meshes"][0]["primitives"][0]
            for attribute in ("POSITION", "NORMAL", "TEXCOORD_0"):
                check(attribute in primitive["attributes"],
                      f"{name}.gltf missing {attribute}")
            check("indices" in primitive, f"{name}.gltf primitive needs indices")
            check(len(gltf.get("scenes", [])) == 1, f"{name}.gltf needs exactly one scene")
            check(len(gltf.get("nodes", [])) >= 1, f"{name}.gltf needs a node")

            views = gltf["bufferViews"]
            pos_view = views[position_accessor["bufferView"]]
            pos_offset = pos_view.get("byteOffset", 0)
            positions = [struct.unpack_from("<3f", decoded, pos_offset + i * 12)
                         for i in range(position_accessor["count"])]
            index_accessor = gltf["accessors"][primitive["indices"]]
            index_view = views[index_accessor["bufferView"]]
            index_offset = index_view.get("byteOffset", 0)
            indices = [struct.unpack_from("<H", decoded, index_offset + i * 2)[0]
                       for i in range(index_accessor["count"])]
            check(all(0 <= i < len(positions) for i in indices),
                  f"{name}.gltf index out of range")
            degenerate = 0
            for i in range(0, len(indices) - 2, 3):
                a, b, c = (positions[indices[i]], positions[indices[i + 1]],
                           positions[indices[i + 2]])
                if a == b or b == c or a == c:
                    degenerate += 1
            check(degenerate == 0, f"{name}.gltf has {degenerate} degenerate triangles")
        except (KeyError, IndexError, TypeError, ValueError, struct.error) as exc:
            check(False, f"{name}.gltf structure is invalid: {exc}")
        model_text = read(f"assets/models/{name}.model") or ""
        check(f'scene: "/assets/meshes/{name}.gltf"' in model_text,
              f"{name}.model must reference its glTF scene")
        check('name: "default"' in model_text,
              f"{name}.model material binding must be default")

    for name in ("coin", "jump", "slide", "swipe", "click", "crash"):
        wav_path = ROOT / f"assets/sounds/{name}.wav"
        sound_path = ROOT / f"assets/sounds/{name}.sound"
        check(wav_path.is_file() and sound_path.is_file(), f"missing sound {name}")
        if wav_path.is_file():
            try:
                with wave.open(str(wav_path), "rb") as wav:
                    check(wav.getnchannels() == 1, f"{name}.wav must be mono")
                    check(wav.getframerate() == 22050, f"{name}.wav must be 22050 Hz")
                    check(wav.getnframes() > 1000, f"{name}.wav is too short")
                    check(wav.getnframes() / wav.getframerate() <= 0.45,
                          f"{name}.wav is longer than needed")
            except (OSError, wave.Error) as exc:
                check(False, f"{name}.wav is invalid: {exc}")

    # Artwork size and dimensions.
    emblem = ROOT / "art-source/icon_emblem.png"
    if emblem.is_file():
        info = png_info(emblem)
        check(info is not None and info[0] <= 1024, "emblem source must be at most 1024 px wide")
        check(emblem.stat().st_size < 250_000, "emblem source must stay compressed")
    feature = ROOT / "assets/store/feature_graphic.png"
    if feature.is_file():
        info = png_info(feature)
        check(info is not None and info[:2] == (1024, 500),
              "feature graphic must be 1024x500")
    white = ROOT / "assets/images/white.png"
    if white.is_file():
        info = png_info(white)
        check(info is not None and info[0] <= 8 and info[1] <= 8,
              "white texture must stay tiny")
    check(not (ROOT / "assets/app_icons/icon_1024.png").exists(),
          "1024 icon must live once in the iOS asset catalog, not duplicated in app_icons")
    for points, scale in ((16, 1), (16, 2), (32, 1), (32, 2), (128, 1),
                          (128, 2), (256, 1), (256, 2), (512, 1), (512, 2)):
        suffix = "" if scale == 1 else "@2x"
        rel = f"assets/macos/AppIcon.iconset/icon_{points}x{points}{suffix}.png"
        path = ROOT / rel
        check(path.is_file(), f"missing macOS icon {rel}")
        if path.is_file():
            info = png_info(path)
            expected = points * scale
            check(info is not None and info[:2] == (expected, expected),
                  f"macOS icon {rel} must be {expected}x{expected}")
            check(info is not None and info[2] in (2, 3),
                  f"macOS icon {rel} must not carry an alpha channel")
    ico = ROOT / "assets/windows/app_icon.ico"
    if ico.is_file():
        data = ico.read_bytes()
        check(len(data) >= 6 and data[:4] == b"\x00\x00\x01\x00",
              "Windows icon must be a valid ICO")
        if len(data) >= 6:
            count = struct.unpack_from("<H", data, 4)[0]
            sizes = set()
            for i in range(count):
                offset = 6 + i * 16
                if offset + 2 <= len(data):
                    sizes.add(data[offset] or 256)
            check({16, 32, 48, 256}.issubset(sizes),
                  "Windows ICO must contain 16/32/48/256 entries")

    generator = read("tools/generate_assets.py") or ""
    check("icon_emblem.png" in generator, "asset generator must use the emblem source")
    check("build_apple_assets_macos.sh" in generator,
          "asset generator must name the Apple build script correctly")
    check("build_ios_assets_macos.sh" not in generator,
          "asset generator must not reference the nonexistent iOS script")
    asset_requirements = read("tools/requirements-assets.txt") or ""
    check(re.search(r"^Pillow==12\.3\.0\s*$", asset_requirements, re.MULTILINE) is not None,
          "asset regeneration must pin Pillow 12.3.0")

    publish_script = read("tools/publish_github.sh") or ""
    check("python3 tools/validate_project.py" in publish_script,
          "publish helper must run the project validator before staging")
    check("lua5.4 tests/run_tests.lua" in publish_script
          and "lua tests/run_tests.lua" in publish_script,
          "publish helper must run Lua tests when a Lua runtime is available")
    for needle, message in (
        ("gh auth status", "publish helper must verify GitHub CLI authentication"),
        ("gh api user --jq .login", "publish helper must derive a commit identity from the authenticated GitHub account when needed"),
        ("python3 tools/validate_project.py", "publish helper must validate the project before staging"),
        ("lua5.4 tests/run_tests.lua", "publish helper must run Lua tests when Lua 5.4 is installed"),
        ("git diff --cached --check", "publish helper must reject whitespace errors before committing"),
        ("git merge-base --is-ancestor origin/main HEAD",
         "publish helper must reject unrelated remote history"),
        ("git push --set-upstream origin main", "publish helper must push only main"),
    ):
        check(needle in publish_script, message)
    check("git push --force" not in publish_script and "--force-with-lease" not in publish_script,
          "publish helper must never force-push")
    check('git config --local user.name "$GITHUB_LOGIN"' in publish_script,
          "publish helper must set an inferred identity in repository-local Git config")
    git_init_position = publish_script.find("git init -b main")
    local_identity_position = publish_script.find('git config --local user.name "$GITHUB_LOGIN"')
    check(git_init_position >= 0 and local_identity_position > git_init_position,
          "publish helper must initialize Git before setting local commit identity")

    gitignore = read(".gitignore") or ""
    for pattern in ("*.keystore", "*.keystore.base64", "*.pass.txt",
                    "*.pem", "*.key", "*.pass.txt", ".env", "*.apk", "*.aab",
                    "bob.jar", "/build/"):
        check(pattern in gitignore, f".gitignore must contain {pattern}")
    gitattributes = read(".gitattributes") or ""
    for pattern in ("*.sh text eol=lf", "*.yml text eol=lf", "*.ico binary"):
        check(pattern in gitattributes, f".gitattributes must contain {pattern}")

    workflow_texts = {}
    defold_versions = set()
    for rel in (".github/workflows/validate.yml",
                ".github/workflows/build-android.yml",
                ".github/workflows/release-android.yml"):
        text = read(rel)
        if text is None:
            continue
        workflow_texts[rel] = text
        check("\t" not in text, f"{rel} must not contain tabs")
        check("pull_request_target" not in text, f"{rel} must not use pull_request_target")
        check("permissions:\n  contents: read" in text,
              f"{rel} must use read-only contents permission")
        check("persist-credentials: false" in text,
              f"{rel} checkout must not persist credentials")
        check(re.search(r"uses:\s+actions/checkout@[0-9a-f]{40}\s+# v", text) is not None,
              f"{rel} must pin checkout to a verified immutable commit")
        check(re.search(r"uses:\s+actions/setup-java@[0-9a-f]{40}\s+# v", text) is not None,
              f"{rel} must pin setup-java to a verified immutable commit")
        for action_name, action_ref in re.findall(
                r"(?m)^\s*uses:\s*([^\s]+)@([^\s]+)", text):
            if action_name.startswith("./"):
                continue
            check(re.fullmatch(r"[0-9a-f]{40}", action_ref) is not None,
                  f"{rel} external action {action_name} must use a full commit SHA")
        check("timeout-minutes:" in text, f"{rel} must set a job timeout")
        check('java-version: "25"' in text, f"{rel} must use Java 25 for Bob")
        check("releases/download/${DEFOLD_VERSION}/bob.jar" in text,
              f"{rel} must download the pinned Bob release asset")
        check("--enable-native-access=ALL-UNNAMED" in text,
              f"{rel} must run Bob with native access enabled for Java 25")
        check("main/*.lua" in text and "gui/*.gui_script" in text,
              f"{rel} syntax check must glob Lua files so new modules cannot drift")
        check("tools/generate_collection.py" in text and "git diff --exit-code -- main/main.collection" in text,
              f"{rel} must verify deterministic generated collection output")
        match = re.search(r'DEFOLD_VERSION:\s*"([^"]+)"', text)
        check(match is not None, f"{rel} must pin DEFOLD_VERSION")
        if match:
            defold_versions.add(match.group(1))
    check(len(defold_versions) == 1, "all workflows must pin the same Defold version")
    check(defold_versions == {"1.14.2"}, "workflows must pin Defold 1.14.2")

    build_android = workflow_texts.get(".github/workflows/build-android.yml", "")
    check("--bundle-format apk" in build_android, "APK workflow must bundle apk")
    check(re.search(r"actions/upload-artifact@[0-9a-f]{40}\s+# v", build_android) is not None,
          "APK workflow must upload an artifact using a pinned release commit")
    check("retention-days: 14" in build_android, "APK artifact must expire")
    check("concurrency:" in build_android, "APK workflow must cancel superseded runs")
    check(re.search(r"(?m)^  pull_request:\s*$", build_android) is not None,
          "Android APK packaging must run on pull requests before merge")

    release_android = workflow_texts.get(".github/workflows/release-android.yml", "")
    check("--bundle-format aab" in release_android, "release workflow must bundle aab")
    for secret in ("ANDROID_KEYSTORE_BASE64", "ANDROID_KEYSTORE_PASSWORD", "ANDROID_KEY_ALIAS"):
        check(secret in release_android, f"release workflow missing secret {secret}")
    for needle, message in (
        ("umask 077", "release workflow must create signing files privately"),
        ("chmod 600 release.keystore release.keystore.pass.txt",
         "release workflow must restrict signing file permissions"),
        ("if: always()", "release workflow must always remove signing material"),
        ("rm -f release.keystore release.keystore.pass.txt",
         "release workflow must delete signing material"),
        ("startsWith(github.ref, 'refs/tags/v')",
         "release workflow must be restricted to release branches or tags"),
        ("retention-days: 30", "release artifact must expire"),
    ):
        check(needle in release_android, message)

    if ERRORS:
        print(f"FAILED: {len(ERRORS)} error(s) across {CHECKS} checks")
        for error in ERRORS:
            print(" -", error)
        return 1
    print(f"OK: {CHECKS} project checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
