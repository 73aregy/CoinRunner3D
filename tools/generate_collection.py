#!/usr/bin/env python3
"""Generate main/main.collection.

The collection contains many pooled objects (coins, obstacles, stripes).
Generating it from this script keeps ids and counts consistent with
main/config.lua. The generated .collection file is committed; CI does not
need to run this script. tools/validate_project.py cross-checks the counts.
"""
import math
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def config_number(name, integer=False):
    """Read one integer constant from main/config.lua.

    config.lua is the single source of truth for pool/scenery counts; this
    generator must never carry a second hand-copied set of numbers.
    """
    text = (ROOT / "main" / "config.lua").read_text(encoding="utf-8")
    pattern = r"(\d+)" if integer else r"([0-9]+(?:\.[0-9]+)?)"
    match = re.search(rf"^M\.{name}\s*=\s*{pattern}\s*$", text, flags=re.MULTILINE)
    if not match:
        kind = "integer" if integer else "numeric"
        raise SystemExit(f"main/config.lua is missing {kind} constant {name}")
    return int(match.group(1)) if integer else float(match.group(1))


def config_int(name):
    return config_number(name, integer=True)


COIN_POOL_SIZE = config_int("COIN_POOL_SIZE")
OBSTACLE_POOL_SIZE = config_int("OBSTACLE_POOL_SIZE")
STRIPE_COUNT = config_int("STRIPE_COUNT")
POST_COUNT_PER_SIDE = config_int("POST_COUNT_PER_SIDE")
BUSH_COUNT_PER_SIDE = config_int("BUSH_COUNT_PER_SIDE")
CLOUD_COUNT = config_int("CLOUD_COUNT")
STRIPE_SPACING = config_number("STRIPE_SPACING")
POST_SPACING = config_number("POST_SPACING")
BUSH_SPACING = config_number("BUSH_SPACING")
CLOUD_SPACING = config_number("CLOUD_SPACING")


def fmt(value):
    return f"{value:.6f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)


def vec3(x, y, z, indent="  "):
    return (f"{indent}position {{\n{indent}  x: {fmt(float(x))}\n"
            f"{indent}  y: {fmt(float(y))}\n{indent}  z: {fmt(float(z))}\n{indent}}}")


def quat(x, y, z, w, indent="  "):
    return (f"{indent}rotation {{\n{indent}  x: {fmt(float(x))}\n"
            f"{indent}  y: {fmt(float(y))}\n{indent}  z: {fmt(float(z))}\n"
            f"{indent}  w: {fmt(float(w))}\n{indent}}}")


def scale3(x, y, z, indent="  "):
    return (f"{indent}scale3 {{\n{indent}  x: {fmt(float(x))}\n"
            f"{indent}  y: {fmt(float(y))}\n{indent}  z: {fmt(float(z))}\n{indent}}}")


def component(component_id, path):
    return (
        "components {\n"
        f'  id: "{component_id}"\n'
        f'  component: "{path}"\n'
        + vec3(0, 0, 0) + "\n"
        + quat(0, 0, 0, 1) + "\n"
        "}"
    )


def instance(instance_id, components, position=(0, 0, 0), rotation=(0, 0, 0, 1), scale=(1, 1, 1)):
    data = "\n".join(components)
    escaped = data.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return (
        "embedded_instances {\n"
        f'  id: "{instance_id}"\n'
        f'  data: "{escaped}\\n"\n'
        + vec3(*position) + "\n"
        + quat(*rotation) + "\n"
        + scale3(*scale) + "\n"
        "}"
    )


def model_instance(instance_id, model, position=(0, 0, 0), rotation=(0, 0, 0, 1), scale=(1, 1, 1)):
    return instance(
        instance_id,
        [component("model", f"/assets/models/{model}.model")],
        position=position,
        rotation=rotation,
        scale=scale,
    )


def main():
    flat = (-math.sqrt(0.5), 0, 0, math.sqrt(0.5))  # rotate quad XY -> XZ ground
    camera_rotation = (math.sin(-0.26), 0, 0, math.cos(-0.26))
    parts = ['name: "main"', "scale_along_z: 0"]

    controller_components = [component("game_controller", "/main/game_controller.script")]
    for sound in ("coin", "jump", "slide", "swipe", "click", "crash"):
        controller_components.append(component(f"{sound}_sound", f"/assets/sounds/{sound}.sound"))
    parts.append(instance("controller", controller_components))
    parts.append(instance("camera", [component("camera", "/main/camera.camera")],
                          position=(0, 6.45, 9.4), rotation=camera_rotation))
    parts.append(instance("hud", [component("hud", "/gui/hud.gui")]))

    parts.append(model_instance("ground", "quad", position=(0, 0, -34), rotation=flat, scale=(9, 46, 1)))
    parts.append(model_instance("track", "quad", position=(0, 0.02, -34), rotation=flat, scale=(3.9, 46, 1)))
    parts.append(model_instance("lane_line_l", "quad", position=(-1.1, 0.04, -34), rotation=flat, scale=(0.045, 46, 1)))
    parts.append(model_instance("lane_line_r", "quad", position=(1.1, 0.04, -34), rotation=flat, scale=(0.045, 46, 1)))
    parts.append(model_instance("rail_l", "cube", position=(-3.95, 0.18, -34), scale=(0.18, 0.35, 92)))
    parts.append(model_instance("rail_r", "cube", position=(3.95, 0.18, -34), scale=(0.18, 0.35, 92)))

    for i in range(1, STRIPE_COUNT + 1):
        parts.append(model_instance(f"stripe_{i}", "cube",
                                    position=(0, 0.035, 8 - (i - 1) * STRIPE_SPACING),
                                    scale=(7.4, 0.05, 0.24)))
    for i in range(1, POST_COUNT_PER_SIDE + 1):
        z = 6 - (i - 1) * POST_SPACING
        parts.append(model_instance(f"post_l_{i}", "cube", position=(-4.15, 0.8, z), scale=(0.14, 1.6, 0.14)))
        parts.append(model_instance(f"post_r_{i}", "cube", position=(4.15, 0.8, z), scale=(0.14, 1.6, 0.14)))
    for i in range(1, BUSH_COUNT_PER_SIDE + 1):
        z = 2 - (i - 1) * BUSH_SPACING
        parts.append(model_instance(f"bush_l_{i}", "sphere", position=(-6.4, 0.95, z), scale=(1.7, 1.9, 1.7)))
        parts.append(model_instance(f"bush_r_{i}", "sphere", position=(6.4, 0.95, z), scale=(1.7, 1.9, 1.7)))
    cloud_x = (-8, 7, -11, 10, -6, 12)
    cloud_y = (9, 11, 13, 9.5, 12, 14)
    if CLOUD_COUNT > len(cloud_x):
        raise SystemExit("CLOUD_COUNT exceeds the authored cloud positions")
    for i in range(1, CLOUD_COUNT + 1):
        parts.append(model_instance(f"cloud_{i}", "sphere",
                                    position=(cloud_x[i - 1], cloud_y[i - 1], -12 - (i - 1) * CLOUD_SPACING),
                                    scale=(4.4, 1.4, 2.4)))

    parts.append(model_instance("player_body", "cube", position=(0, 0.62, 0), scale=(0.85, 0.95, 0.85)))
    parts.append(model_instance("player_head", "sphere", position=(0, 1.38, 0), scale=(0.68, 0.68, 0.68)))
    parts.append(model_instance("player_cap", "cube", position=(0, 1.68, 0), scale=(0.72, 0.18, 0.72)))
    parts.append(model_instance("player_brim", "cube", position=(0, 1.60, -0.42), scale=(0.62, 0.08, 0.38)))
    parts.append(model_instance("player_arm_l", "cube", position=(-0.56, 0.68, 0), scale=(0.24, 0.72, 0.24)))
    parts.append(model_instance("player_arm_r", "cube", position=(0.56, 0.68, 0), scale=(0.24, 0.72, 0.24)))
    parts.append(model_instance("player_leg_l", "cube", position=(-0.24, 0.18, 0), scale=(0.28, 0.42, 0.28)))
    parts.append(model_instance("player_leg_r", "cube", position=(0.24, 0.18, 0), scale=(0.28, 0.42, 0.28)))

    for i in range(1, COIN_POOL_SIZE + 1):
        parts.append(model_instance(f"coin_{i}", "sphere", position=(0, -60, 0), scale=(0.62, 0.62, 0.16)))
    for i in range(1, OBSTACLE_POOL_SIZE + 1):
        parts.append(model_instance(f"obstacle_{i}", "cube", position=(0, -60, 0), scale=(1.55, 1.0, 0.55)))

    output = ROOT / "main" / "main.collection"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print("Wrote", output)


if __name__ == "__main__":
    main()
