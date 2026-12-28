"""Exhaust pipes and their clouds: a few while the engine runs, more while driving, most while the car gets faster.

A car without pipes in cars.json is electric.
"""

from car_model import BLACK, CARS, METAL, box
from car_motion import NOTICEABLE_GAIN

PIPE = (1.6, 1.6, 3.5)
OPENING = (1.0, 1.0, 0.1)
# Clouds per second and pipe, the same as in the Java add-on.
RATES = {"idle": 1.4, "driving": 3.3, "faster": 10}
STANDING = 0.4  # blocks per second
CLOUD_SECONDS = 1.2
CLOUD_GROWTH = 0.08  # blocks per second


def cubes(name: str) -> list[dict]:
    parts = []
    for x, y, end in CARS[name]["exhausts"]:
        parts.append(box((x, y, end - PIPE[2] / 2), PIPE, METAL))
        parts.append(box((x, y, end), OPENING, BLACK))
    return parts


def locators(name: str) -> dict:
    """The places in the model where the clouds come out."""
    return {_locator(index): place for index, place in enumerate(CARS[name]["exhausts"])}


def _locator(index: int) -> str:
    return f"exhaust_{index}"


def client_entity(namespace: str, name: str) -> dict:
    pipes = len(CARS[name]["exhausts"])
    if not pipes:
        return {}
    return {
        "particle_effects": {"exhaust": f"{namespace}:exhaust"},
        "animations": {"exhaust": _controller_id(namespace, pipes)},
        "scripts": {"animate": ["exhaust"]},
    }


def _controller_id(namespace: str, pipes: int) -> str:
    return f"controller.animation.{namespace}.exhaust_{pipes}"


def animation_controllers(namespace: str) -> dict:
    """One for each number of pipes. The engine runs while somebody sits in the car."""
    conditions = {
        "off": "!q.has_player_rider",
        "faster": f"q.has_player_rider && v.gain > {NOTICEABLE_GAIN}",
        "driving": f"q.has_player_rider && v.gain <= {NOTICEABLE_GAIN} && q.ground_speed >= {STANDING}",
        "idle": f"q.has_player_rider && v.gain <= {NOTICEABLE_GAIN} && q.ground_speed < {STANDING}",
    }

    def state(name: str, pipes: int) -> dict:
        effects = [
            {"effect": "exhaust", "locator": _locator(index), "pre_effect_script": f"v.rate = {RATES[name]};"}
            for index in range(pipes if name in RATES else 0)
        ]
        others = [{other: condition} for other, condition in conditions.items() if other != name]
        return {**({"particle_effects": effects} if effects else {}), "transitions": others}

    counts = sorted({len(car["exhausts"]) for car in CARS.values()} - {0})
    return {
        "format_version": "1.10.0",
        "animation_controllers": {
            _controller_id(namespace, pipes): {"initial_state": "off", "states": {name: state(name, pipes) for name in conditions}}
            for pipes in counts
        },
    }


def particle(namespace: str) -> dict:
    """A small gray cloud with the picture of Minecraft's smoke. It grows, rises and gets thinner."""
    size = f"0.07 + v.particle_age * {CLOUD_GROWTH}"
    return {
        "format_version": "1.10.0",
        "particle_effect": {
            "description": {
                "identifier": f"{namespace}:exhaust",
                "basic_render_parameters": {"material": "particles_blend", "texture": "textures/particle/particles"},
            },
            "components": {
                "minecraft:emitter_rate_steady": {"spawn_rate": "v.rate", "max_particles": 20},
                "minecraft:emitter_lifetime_looping": {"active_time": 1},
                "minecraft:emitter_shape_point": {"direction": [0, 0.4, 1]},
                "minecraft:particle_initial_speed": 0.6,
                "minecraft:particle_lifetime_expression": {"max_lifetime": f"math.random(0.6, {CLOUD_SECONDS})"},
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.5, 0], "linear_drag_coefficient": 1.5},
                "minecraft:particle_appearance_billboard": {
                    "size": [size, size],
                    "facing_camera_mode": "lookat_xyz",
                    "uv": {
                        "texture_width": 128,
                        "texture_height": 128,
                        "uv": [0, 0],
                        "uv_size": [1, 1],
                        "flipbook": {
                            "base_UV": [56, 0],
                            "size_UV": [8, 8],
                            "step_UV": [-8, 0],
                            "frames_per_second": 8,
                            "max_frame": 8,
                            "stretch_to_lifetime": True,
                        },
                    },
                },
                "minecraft:particle_appearance_tinting": {"color": [0.8, 0.8, 0.8, "0.7 - 0.5 * v.particle_age / v.particle_lifetime"]},
                "minecraft:particle_appearance_lighting": {},
            },
        },
    }
