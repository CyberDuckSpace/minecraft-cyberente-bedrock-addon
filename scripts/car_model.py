"""The shapes of the cars: reads the source models and knows the pictures on their texture.

All places are pixels (16 = one block) from the middle of the car: +X is left, Y goes up from the ground, -Z is the front.
"""

from dataclasses import dataclass

from addon import ROOT, read_json

# Part of every id in the game. Never change it, or cars in existing worlds disappear.
NS = "cyberente_cars"
ASSETS = ROOT / "assets/cars"
CARS = read_json(ASSETS / "cars.json")
PIXELS_PER_BLOCK = 16
BODY = "car_body"

TILE = 16
# Upper left corner of the pictures on the texture of a car.
HEADLIGHT, TAILLIGHT, BLACK, METAL = (0, 16), (16, 16), (32, 0), (48, 0)
SIDES = ("north", "south", "east", "west", "up", "down")


@dataclass(frozen=True)
class Lamp:
    """The front of a lamp: its middle and size."""

    x: float
    y: float
    z: float
    width: float
    height: float


def body_bones(name: str) -> list[dict]:
    """The bones of the source model. It is centered on the driver, a standalone entity needs the middle of the car."""
    driver_x, driver_z = (blocks * PIXELS_PER_BLOCK for blocks in CARS[name]["seats"][0])

    def centered(position: list) -> list:
        x, y, z = position
        return [round(x - driver_x, 3), y, round(z - driver_z, 3)]

    bones = []
    for source in read_json(ASSETS / f"models/{name}.geo.json")["minecraft:geometry"][0]["bones"]:
        bone = {"name": source["name"], "pivot": centered(source["pivot"])}
        if "parent" in source:
            bone["parent"] = source["parent"]
        if source.get("cubes"):
            bone["cubes"] = [{**cube, "origin": centered(cube["origin"])} for cube in source["cubes"]]
        bones.append(bone)
    return bones


def lamps(name: str, picture: tuple) -> list[Lamp]:
    """The headlights or the rear lights. Only the body has them: the teeth of the battle car use the same pictures."""
    found = []
    for bone in body_bones(name):
        for cube in bone.get("cubes", []) if bone["name"] == BODY else []:
            if tuple(cube["uv"]["north"]["uv"]) != picture:
                continue
            (x, y, z), (width, height, depth) = cube["origin"], cube["size"]
            front = z if picture == HEADLIGHT else z + depth
            found.append(Lamp(x + width / 2, y + height / 2, front, width, height))
    return found


def box(middle: tuple, size: tuple, picture: tuple) -> dict:
    """A small box that shows a piece of one picture on all sides, as large as the side."""
    width, height, depth = size
    areas = dict(zip(SIDES, [(width, height)] * 2 + [(depth, height)] * 2 + [(width, depth)] * 2))
    return {
        "origin": [round(center - length / 2, 3) for center, length in zip(middle, size)],
        "size": list(size),
        "uv": {side: {"uv": list(picture), "uv_size": [_pixels(across), _pixels(up)]} for side, (across, up) in areas.items()},
    }


def _pixels(length: float) -> int:
    return max(1, min(TILE, round(length)))


def geometry(identifier: str, bones: list[dict], texture: tuple, bounds: dict) -> dict:
    width, height = texture
    return {
        "format_version": "1.16.0",
        "minecraft:geometry": [
            {
                "description": {"identifier": identifier, "texture_width": width, "texture_height": height, **bounds},
                "bones": bones,
            }
        ],
    }
