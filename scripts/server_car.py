"""Exports the battle car for the CyberEnte server: the look of the add-on, but the plugin drives it (trial).

There is no behavior pack and no script on a server. Geyser shows the car as an own entity instead, and the plugin sets
its properties. Usage: ``python3 scripts/server_car.py <bedrock folder of the resource pack>``. The ids and properties are
the same as in the Geyser extension of CyberEnte-Space (``geyser/``).
"""

import sys
from pathlib import Path

import car_animations
import car_exhaust
import car_lights
import car_motion
import car_steering
import numpy as np
from addon import write_json
from car_model import ASSETS, BODY, PIXELS_PER_BLOCK, body_bones, geometry
from cars import merged
from PIL import Image

NAMESPACE = "cyberente_server"
CAR = "battle"
FILES = "cyberente/server_car"
# Where the driver sits in CyberEnte-Space (vehicle-models.json), blocks from the middle: +X is left, +Z is front.
# There the entity rides on the seat of the driver, so its middle is that seat.
DRIVER = (0.31, -0.2)
# All dyes from a to z, the same order as CarColors.NAMES in CyberEnte-Space
COLORS = [
    *("black", "blue", "brown", "cyan", "gray", "green", "light_blue", "light_gray"),
    *("lime", "magenta", "orange", "pink", "purple", "red", "white", "yellow"),
]
# Colors that the add-on does not have: the paint of concrete
MORE_PAINTS = {"brown": (96, 60, 32), "light_gray": (125, 125, 115), "lime": (94, 169, 25), "magenta": (169, 48, 159)}
WHITE_PAINT = (207, 213, 214)
PAINT_SIZE = 16
# On devices the material of the add-on did not look at the texture (docs/development.md of the resource pack), the one of
# the glass does
LIGHT_MATERIAL = "entity_alphablend"
SPEED_STEPS_PER_BLOCK = 2  # the property is a whole number: half blocks per second


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 scripts/server_car.py <bedrock folder of the resource pack>")
    export(Path(sys.argv[1]))


def export(pack: Path):
    name = f"{NAMESPACE}.{CAR}"
    for color in COLORS:
        save(_paint(color), pack / f"textures/{FILES}/{color}.png")
    for kind, color in (("headlights", car_lights.WARM_WHITE), ("rear", car_lights.RED)):
        save(car_lights.texture(color), pack / f"textures/{FILES}/{kind}.png")
    write_json(pack / f"models/entity/{name}.geo.json", _on_seat(_geometry()))
    for kind, model in car_lights.models(NAMESPACE, CAR).items():
        write_json(pack / f"models/entity/{name}.{kind}.geo.json", _on_seat(model))
    animations = {**car_animations.animations(NAMESPACE), **car_steering.animations(NAMESPACE)}
    write_json(pack / f"animations/{name}.animation.json", {"format_version": "1.8.0", "animations": animations})
    write_json(pack / f"animation_controllers/{name}.animation_controllers.json", _controllers())
    write_json(pack / f"render_controllers/{name}.render_controllers.json", _render_controllers())
    write_json(pack / f"particles/{NAMESPACE}.exhaust.particle.json", car_exhaust.particle(NAMESPACE))
    write_json(pack / f"entity/{name}.entity.json", _client_entity())


def save(picture: Image.Image, file: Path):
    file.parent.mkdir(parents=True, exist_ok=True)
    picture.save(file, optimize=True)


def _paint(color: str) -> Image.Image:
    if color not in MORE_PAINTS:
        return Image.open(ASSETS / f"textures/{color}.png").convert("RGBA")
    picture = np.asarray(Image.open(ASSETS / "textures/white.png").convert("RGBA")).astype(float)
    picture[:PAINT_SIZE, :PAINT_SIZE, :3] *= np.divide(MORE_PAINTS[color], WHITE_PAINT)
    return Image.fromarray(np.round(picture).clip(0, 255).astype(np.uint8))


# region Models
def _geometry() -> dict:
    bones = body_bones(CAR)
    body = next(bone for bone in bones if bone["name"] == BODY)
    body["cubes"] += car_exhaust.cubes(CAR)
    body["locators"] = car_exhaust.locators(CAR)
    return geometry(f"geometry.{NAMESPACE}.{CAR}", bones + car_steering.bones(CAR), (64, 32), car_lights.BOUNDS)


def _on_seat(model: dict) -> dict:
    """The same model with the seat of the driver as its middle. In models +Z is the back."""
    left, front = (blocks * PIXELS_PER_BLOCK for blocks in DRIVER)

    def moved(place: list) -> list:
        x, y, z = place
        return [round(x - left, 3), y, round(z + front, 3)]

    for shape in model["minecraft:geometry"]:
        for bone in shape["bones"]:
            bone["pivot"] = moved(bone["pivot"])
            for cube in bone.get("cubes", []):
                cube["origin"] = moved(cube["origin"])
                if "pivot" in cube:
                    cube["pivot"] = moved(cube["pivot"])
            if "locators" in bone:
                bone["locators"] = {name: moved(place) for name, place in bone["locators"].items()}
    return model


# endregion


# region Client
def _property(name: str) -> str:
    return f"q.property('{NAMESPACE}:{name}')"


def _from_server(value):
    """
    What the add-on asks the entity, the server tells: the driver sits on an invisible pig, not on the car, and the car
    is a passenger itself, so the client knows no speed of it.
    """
    if isinstance(value, dict):
        return {key: _from_server(child) for key, child in value.items()}
    if isinstance(value, list):
        return [_from_server(child) for child in value]
    if not isinstance(value, str):
        return value
    if value.startswith("v.forward ="):
        return f"v.forward = {_property('speed')} / {SPEED_STEPS_PER_BLOCK};"
    if value.startswith("v.lit ="):
        return f"v.lit = {_property('driven')} && {_property('dark')};"
    if value.startswith("v.brakes ="):
        return f"v.brakes = {_property('braking')};"
    return value.replace("q.has_player_rider", _property("driven")).replace("q.ground_speed", "math.abs(v.forward)")


def _client_entity() -> dict:
    description = merged(
        {
            "identifier": f"{NAMESPACE}:{CAR}",
            "materials": {"default": "entity_alphatest_one_sided", "glass": "entity_alphablend"},
            "textures": {color: f"textures/{FILES}/{color}" for color in COLORS},
            "geometry": {"default": f"geometry.{NAMESPACE}.{CAR}"},
            "render_controllers": [f"controller.render.{NAMESPACE}"],
            "animations": {
                "strike": f"animation.{NAMESPACE}.strike",
                "bite": f"controller.animation.{NAMESPACE}.bite",
            },
            "scripts": {"animate": ["bite"]},
        },
        car_motion.client_entity(),
        car_steering.client_entity(NAMESPACE),
        car_animations.client_entity(NAMESPACE),
        car_exhaust.client_entity(NAMESPACE, CAR),
        car_lights.client_entity(NAMESPACE, FILES, CAR),
    )
    description["materials"]["light"] = LIGHT_MATERIAL
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": _from_server(description)}}


def _controllers() -> dict:
    exhaust = _from_server(car_exhaust.animation_controllers(NAMESPACE))
    name = next(iter(car_exhaust.client_entity(NAMESPACE, CAR)["animations"].values()))
    bite = _property("bite")
    return {
        "format_version": "1.10.0",
        "animation_controllers": {
            name: exhaust["animation_controllers"][name],
            # In the add-on a script plays the bite
            f"controller.animation.{NAMESPACE}.bite": {
                "initial_state": "rest",
                "states": {
                    "rest": {"transitions": [{"bite": bite}]},
                    "bite": {"animations": ["strike"], "transitions": [{"rest": f"!{bite}"}]},
                },
            },
        },
    }


def _render_controllers() -> dict:
    return {
        "format_version": "1.10.0",
        "render_controllers": {
            f"controller.render.{NAMESPACE}": {
                "arrays": {"textures": {"Array.colors": [f"Texture.{color}" for color in COLORS]}},
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}, {"car_glass": "Material.glass"}],
                "textures": [f"Array.colors[{_property('color')}]"],
            },
            **car_lights.render_controllers(NAMESPACE),
        },
    }


# endregion


if __name__ == "__main__":
    main()
