"""Headlights with a beam and light on the road, rear lights and brake lights.

Minecraft Bedrock has no moving light: blocks do not get brighter. The lights are pictures that are added to what is
behind them. They are own models, so that a car without light costs nothing.
"""

from functools import partial

import numpy as np
from car_model import BODY, HEADLIGHT, PIXELS_PER_BLOCK, TAILLIGHT, Lamp, body_bones, geometry, lamps
from car_motion import NOTICEABLE_GAIN, approach
from PIL import Image

# Adds its picture, hides nothing and glows in the dark. Minecraft uses it for the end of the ender dragon.
MATERIAL = "entity_beam_additive"

WARM_WHITE = (255, 243, 207)
RED = (255, 42, 26)

# Blocks, the same as in the Java add-on (CarLamps)
SHINE = 0.3  # around a lamp
BEAM_LENGTH = 4.5
BEAM_WIDTH = 1.7
BEAM_TILT = 5  # degrees down
ROAD_HEIGHT = 0.05
ROAD_WIDTH = 8
ROAD_LENGTH = 11
GAP = 0.15  # pixels: the light is in front of the glass

# The lights need darkness, so night is a little shorter than for mobs. Midnight = 0, noon = 0.5
NIGHT_START, NIGHT_END = 0.77, 0.23
REAR_LIGHT = 0.45  # in the dark, 1 = braking
HEADLIGHTS_PER_SECOND = 4
REAR_PER_SECOND = 7

# Pictures on the texture of the lights: (left, top, width, height)
TEXTURE_SIZE = (256, 256)
GLOW, ROAD = (0, 0, 64, 64), (64, 0, 128, 176)
LAMP = (0, 64, 16, 16)
# Starts at its upper edge, and the same lying: starts at its left edge.
BEAM, LYING_BEAM = (0, 88, 28, 72), (0, 184, 72, 28)

# Large enough for the light on the road, or it disappears together with the car at the edge of the screen.
BOUNDS = {"visible_bounds_width": 27, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1.5, 0]}


# region Models
def models(namespace: str, name: str) -> dict:
    """The models of the lights: headlights and rear."""
    front, back = lamps(name, HEADLIGHT), lamps(name, TAILLIGHT)
    headlights = [quad for lamp in front for quad in (*_lamp(lamp, -GAP), *_beam(lamp))]
    rear = [quad for lamp in back for quad in _lamp(lamp, GAP)]
    return {
        kind: geometry(_geometry_id(namespace, name, kind), _bones(name, quads), TEXTURE_SIZE, BOUNDS)
        for kind, quads in (("headlights", [*headlights, _road(front[0])]), ("rear", rear))
    }


def _geometry_id(namespace: str, name: str, kind: str) -> str:
    return f"geometry.{namespace}.{name}.{kind}"


def _bones(name: str, quads: list[dict]) -> list[dict]:
    """The same bones as in the car up to its body, so that the light nods with it."""
    bones = [{key: bone[key] for key in ("name", "parent", "pivot") if key in bone} for bone in body_bones(name)]
    body = next(bone for bone in bones if bone["name"] == BODY)
    root = next(bone for bone in bones if bone["name"] == body["parent"])
    return [root, {**body, "cubes": quads}]


def _lamp(lamp: Lamp, gap: float) -> list[dict]:
    shine = 2 * SHINE * PIXELS_PER_BLOCK
    return [
        _standing(lamp, lamp.z + gap, lamp.width, lamp.height, LAMP),
        _standing(lamp, lamp.z + 2 * gap, lamp.width + shine, lamp.height + shine, GLOW),
    ]


def _standing(lamp: Lamp, z: float, width: float, height: float, picture: tuple) -> dict:
    """A picture across the car, seen from the front and the back."""
    return _quad([lamp.x - width / 2, lamp.y - height / 2, z], [width, height, 0], {side: _uv(picture) for side in ("north", "south")})


def _beam(lamp: Lamp) -> list[dict]:
    """Two pictures that cross each other along the beam."""
    length, width = BEAM_LENGTH * PIXELS_PER_BLOCK, BEAM_WIDTH * PIXELS_PER_BLOCK
    start = lamp.z - GAP
    tilt = {"pivot": _rounded([lamp.x, lamp.y, start]), "rotation": [BEAM_TILT, 0, 0]}
    lying = {"up": _uv(BEAM), "down": _uv(BEAM, upside_down=True)}
    upright = {"east": _uv(LYING_BEAM), "west": _uv(LYING_BEAM, mirrored=True)}
    return [
        {**_quad([lamp.x - width / 2, lamp.y, start - length], [width, 0, length], lying), **tilt},
        {**_quad([lamp.x, lamp.y - width / 2, start - length], [0, width, length], upright), **tilt},
    ]


def _road(lamp: Lamp) -> dict:
    width, length = ROAD_WIDTH * PIXELS_PER_BLOCK, ROAD_LENGTH * PIXELS_PER_BLOCK
    return _quad([-width / 2, ROAD_HEIGHT * PIXELS_PER_BLOCK, lamp.z - length], [width, 0, length], {"up": _uv(ROAD)})


def _quad(origin: list, size: list, uv: dict) -> dict:
    return {"origin": _rounded(origin), "size": _rounded(size), "uv": uv}


def _rounded(numbers: list) -> list:
    return [round(number, 3) for number in numbers]


def _uv(picture: tuple, mirrored: bool = False, upside_down: bool = False) -> dict:
    left, top, width, height = picture
    return {
        "uv": [left + width if mirrored else left, top + height if upside_down else top],
        "uv_size": [-width if mirrored else width, -height if upside_down else height],
    }


# endregion


# region Texture
def texture(color: tuple) -> Image.Image:
    """All pictures in one color, only their opacity changes."""
    opacity = np.zeros(TEXTURE_SIZE[::-1])
    for picture, draw in {
        LAMP: lambda across, along: np.full_like(across, 0.9),
        GLOW: partial(_round_light, strength=0.7),
        ROAD: partial(_round_light, strength=0.4),
        BEAM: _beam_light,
        LYING_BEAM: lambda across, along: _beam_light(along, across),
    }.items():
        left, top, width, height = picture
        across, along = np.meshgrid((np.arange(width) + 0.5) / width, (np.arange(height) + 0.5) / height)
        opacity[top : top + height, left : left + width] = draw(across, along)
    pixels = np.empty((*opacity.shape, 4), np.uint8)
    pixels[..., :3] = color
    pixels[..., 3] = np.round(opacity.clip(0, 1) * 255)
    return Image.fromarray(pixels)


def _round_light(across, along, strength: float):
    distance = np.hypot(across - 0.5, along - 0.5) * 2
    return strength * (1 - distance.clip(0, 1)) ** 2


def _beam_light(across, along):
    """Narrow and bright at the lamp, wide and faint at its end."""
    half_width = 0.09 + 0.41 * along
    edge = (1 - np.abs(across - 0.5) / half_width).clip(0, 1)
    return 0.32 * edge * (1 - along) ** 1.4


# endregion


# region Client
def client_entity(namespace: str, files: str, name: str) -> dict:
    is_night = f"q.time_of_day > {NIGHT_START} || q.time_of_day < {NIGHT_END}"
    return {
        "materials": {"light": MATERIAL},
        "textures": {"headlights": f"textures/{files}/headlights", "rear": f"textures/{files}/rear"},
        "geometry": {kind: _geometry_id(namespace, name, kind) for kind in ("headlights", "rear")},
        "scripts": {
            "initialize": ["v.headlights = 0;", "v.rear = 0;"],
            "pre_animation": [
                # Molang knows the time, but not how dark a tunnel is: the script tells that.
                f"v.lit = q.has_player_rider && ({is_night} || q.property('{namespace}:dark'));",
                f"v.brakes = v.gain < -{NOTICEABLE_GAIN};",
                approach("v.headlights", "(v.lit ? 1 : 0)", HEADLIGHTS_PER_SECOND),
                approach("v.rear", f"(v.brakes ? 1 : (v.lit ? {REAR_LIGHT} : 0))", REAR_PER_SECOND),
            ],
        },
        "render_controllers": [
            {f"controller.render.{namespace}.headlights": "v.headlights > 0"},
            {f"controller.render.{namespace}.rear": "v.rear > 0"},
        ],
    }


def render_controllers(namespace: str) -> dict:
    return {
        f"controller.render.{namespace}.{kind}": {
            "geometry": f"Geometry.{kind}",
            "materials": [{"*": "Material.light"}],
            "textures": [f"Texture.{kind}"],
            "color": {"r": 1, "g": 1, "b": 1, "a": f"v.{kind}"},
            "ignore_lighting": True,
        }
        for kind in ("headlights", "rear")
    }


# endregion
