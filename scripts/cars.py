"""Feature "cars": seven cars that can be crafted, driven and painted."""

import json
import math
import struct
from pathlib import Path

import car_animations
import car_exhaust
import car_lights
import car_motion
import car_steering
from addon import Addon
from car_model import ASSETS, BODY, CARS, NS, body_bones, geometry
from car_night import night_preview
from PIL import Image
from render import render

FILES = "cyberente/cars"
# The position in the list is saved in every car: only add new entries at the end.
COLORS = ["red", "blue", "light_blue", "green", "yellow", "orange", "purple", "pink", "black", "white", "gray", "cyan"]
HORNS = ["classic", "melody", "siren", "truck", "bell", "boat"]
HARMLESS = ["fall", "suffocation", "drowning", "fire", "fire_tick", "lava", "contact", "freezing", "magma", "campfire"]
SEAT_HEIGHT = 0.3
ITEM_ICON_SIZE = 32


def add_cars(addon: Addon):
    _add_horns(addon)
    _add_colors(addon)
    _add_animations(addon)
    _add_script_data(addon)
    for name, car in CARS.items():
        _add_entity(addon, name, car)
        _add_item(addon, name, car)


def picture(name: str, size: int) -> Image.Image:
    return render(_geometry(name), _texture(CARS[name]["icon_color"]), size)


def preview() -> Image.Image:
    """All cars on one sheet, four in a row."""
    sheet = Image.new("RGBA", (1595, 760), (238, 241, 245, 255))
    for index, name in enumerate(CARS):
        row, column = divmod(index, 4)
        sheet.alpha_composite(picture(name, 370), (15 + column * 395, 5 + row * 375))
    return sheet.convert("RGB")


def night() -> Image.Image:
    return night_preview(_geometry, lambda name: Image.open(_texture(CARS[name]["icon_color"])))


def _texture(color: str) -> Path:
    return ASSETS / f"textures/{color}.png"


def _seconds(ogg: Path) -> float:
    """Length of an Ogg Vorbis file: position of the last sample divided by the sample rate."""
    data = ogg.read_bytes()
    rate = struct.unpack_from("<I", data, data.index(b"\x01vorbis") + 12)[0]
    return struct.unpack_from("<q", data, data.rindex(b"OggS") + 6)[0] / rate


def _add_horns(addon: Addon):
    for horn in HORNS:
        addon.add_sound(f"{NS}:horn.{horn}", ASSETS / f"sounds/{horn}.ogg", f"sounds/{FILES}/{horn}")


def _add_colors(addon: Addon):
    for color in COLORS:
        addon.copy(_texture(color), addon.resources / f"textures/{FILES}/{color}.png")
        addon.copy(ASSETS / f"icons/{color}.png", addon.resources / f"textures/{FILES}/ui/{color}.png")
    for kind, color in (("headlights", car_lights.WARM_WHITE), ("rear", car_lights.RED)):
        addon.add_picture(car_lights.texture(color), f"textures/{FILES}/{kind}")
    addon.write(
        addon.resources / f"render_controllers/{NS}.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                f"controller.render.{NS}": {
                    "arrays": {"textures": {"Array.colors": [f"Texture.{color}" for color in COLORS]}},
                    "geometry": "Geometry.default",
                    "materials": [{"*": "Material.default"}, {"car_glass": "Material.glass"}],
                    "textures": [f"Array.colors[q.property('{NS}:color')]"],
                },
                **car_lights.render_controllers(NS),
            },
        },
    )


def _add_animations(addon: Addon):
    addon.write(
        addon.resources / f"animations/{NS}.animation.json",
        {"format_version": "1.8.0", "animations": {**car_animations.animations(NS), **car_steering.animations(NS)}},
    )
    addon.write(
        addon.resources / f"animation_controllers/{NS}.animation_controllers.json", car_exhaust.animation_controllers(NS)
    )
    addon.write(addon.resources / f"particles/{NS}.exhaust.particle.json", car_exhaust.particle(NS))


def _add_script_data(addon: Addon):
    """Gives the script the same lists. A horn is blocked for as long as its sound takes."""
    rams = [f"{NS}:{name}" for name, car in CARS.items() if car.get("ram")]
    horns = [
        {"id": horn, "ticks": math.ceil(_seconds(ASSETS / f"sounds/{horn}.ogg") * car_animations.TICKS_PER_SECOND)} for horn in HORNS
    ]
    addon.write(
        addon.behavior / "scripts/cars/generated.js",
        f"export const COLORS = {json.dumps(COLORS)};\nexport const HORNS = {json.dumps(horns)};\n"
        f"export const RAM_CARS = {json.dumps(rams)};\nexport const BITE_DELAY_TICKS = {car_animations.BITE_TICK};\n",
    )


def _add_entity(addon: Addon, name: str, car: dict):
    models = {name: _geometry(name)}
    models.update({f"{name}.{kind}": model for kind, model in car_lights.models(NS, name).items()})
    for file, model in models.items():
        addon.write(addon.resources / f"models/entity/{NS}.{file}.geo.json", model)
    addon.write(addon.behavior / f"entities/{name}.behavior.json", _behavior(name, car))
    addon.write(
        addon.resources / f"entity/{name}.entity.json",
        {
            "format_version": "1.10.0",
            "minecraft:client_entity": {
                "description": _merged(
                    {
                        "identifier": f"{NS}:{name}",
                        "materials": {"default": "entity_alphatest_one_sided", "glass": "entity_alphablend"},
                        "textures": {color: f"textures/{FILES}/{color}" for color in COLORS},
                        "geometry": {"default": f"geometry.{NS}.{name}"},
                        "render_controllers": [f"controller.render.{NS}"],
                    },
                    # The first one works out variables for the others
                    car_motion.client_entity(),
                    car_steering.client_entity(NS),
                    car_animations.client_entity(NS) if car.get("ram") else {},
                    car_exhaust.client_entity(NS, name),
                    car_lights.client_entity(NS, FILES, name),
                )
            },
        },
    )


def _merged(*parts: dict) -> dict:
    """Puts what each feature needs into one description: joins lists and objects."""
    result = {}
    for part in parts:
        for key, value in part.items():
            if isinstance(value, dict):
                result[key] = _merged(result.get(key, {}), value)
            elif isinstance(value, list):
                result[key] = result.get(key, []) + value
            else:
                result[key] = value
    return result


def _add_item(addon: Addon, name: str, car: dict):
    item = f"{NS}:{name}_item"
    addon.add_item_icon(f"{NS}_{name}", picture(name, ITEM_ICON_SIZE), f"textures/{FILES}/items/{name}")
    addon.write(
        addon.behavior / f"items/{name}.item.json",
        {
            "format_version": "1.21.90",
            "minecraft:item": {
                "description": {"identifier": item, "menu_category": {"category": "items"}},
                "components": {
                    "minecraft:icon": f"{NS}_{name}",
                    "minecraft:display_name": {"value": f"item.{item}"},
                    "minecraft:max_stack_size": 1,
                    f"{NS}:place": {},
                },
            },
        },
    )
    addon.write(
        addon.behavior / f"recipes/{name}.recipe.json",
        {
            "format_version": "1.21.90",
            "minecraft:recipe_shaped": {
                "description": {"identifier": f"{NS}:{name}_recipe"},
                "tags": ["crafting_table"],
                "pattern": ["XGX", "IRI", "L L"],
                "key": {
                    "X": {"item": f"minecraft:{car['ingredient']}"},
                    "G": {"item": "minecraft:glass"},
                    "I": {"item": "minecraft:iron_ingot"},
                    "R": {"item": "minecraft:redstone_block"},
                    "L": {"item": "minecraft:leather"},
                },
                "unlock": [{"item": "minecraft:redstone_block"}],
                "result": {"item": item},
            },
        },
    )
    addon.write(
        addon.behavior / f"loot_tables/{FILES}/{name}.json",
        {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": item, "weight": 1}]}]},
    )


def _geometry(name: str) -> dict:
    """The source model with a steering wheel and exhaust pipes."""
    bones = body_bones(name)
    body = next(bone for bone in bones if bone["name"] == BODY)
    body["cubes"] += car_exhaust.cubes(name)
    if locators := car_exhaust.locators(name):
        body["locators"] = locators
    return geometry(f"geometry.{NS}.{name}", bones + car_steering.bones(name), (64, 32), car_lights.BOUNDS)


def _behavior(name: str, car: dict) -> dict:
    # +X is left, +Z is front. The first seat is the driver.
    seats = [{"position": [x, SEAT_HEIGHT, z], "lock_rider_rotation": 100} for x, z in car["seats"]]
    return {
        "format_version": "1.21.90",
        "minecraft:entity": {
            "description": {
                "identifier": f"{NS}:{name}",
                "is_spawnable": False,
                "is_summonable": True,
                "properties": {
                    f"{NS}:color": {"type": "int", "range": [0, len(COLORS) - 1], "default": 0, "client_sync": True},
                    f"{NS}:horn": {"type": "int", "range": [0, len(HORNS) - 1], "default": 0, "client_sync": False},
                    # Set by the script: too dark to drive without headlights, also in a tunnel
                    f"{NS}:dark": {"type": "bool", "default": False, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": [NS, "inanimate"]},
                "minecraft:collision_box": {"width": 1.5, "height": 1.6},
                "minecraft:health": {"value": 12, "max": 12},
                "minecraft:loot": {"table": f"loot_tables/cyberente/cars/{name}.json"},
                "minecraft:damage_sensor": {
                    "triggers": [
                        # Honking is a hit: the people in the car must not damage it.
                        {
                            "on_damage": {"filters": {"test": "is_riding", "subject": "other", "value": True}},
                            "deals_damage": "no",
                        },
                        *[{"cause": cause, "deals_damage": "no"} for cause in HARMLESS],
                    ]
                },
                "minecraft:knockback_resistance": {"value": 1},
                "minecraft:fire_immune": {},
                "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "breathes_lava": True},
                "minecraft:physics": {},
                "minecraft:persistent": {},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
                # Mount formula: blocks per second = value * 43.17
                "minecraft:movement": {"value": round(car["speed_kmh"] / 3.6 / 43.17, 3)},
                "minecraft:movement.basic": {},
                "minecraft:navigation.walk": {},
                "minecraft:jump.static": {},
                "minecraft:variable_max_auto_step": {
                    "base_value": 1.0625,
                    "controlled_value": 1.0625,
                    "jump_prevented_value": 0.5625,
                },
                "minecraft:input_ground_controlled": {},
                "minecraft:rideable": {
                    "seat_count": len(seats),
                    "controlling_seat": 0,
                    "crouching_skip_interact": True,
                    "family_types": ["player"],
                    "interact_text": f"action.interact.{NS}.ride",
                    "seats": seats,
                },
                # Shows the menu button on touch devices while sneaking, the script opens the menu.
                "minecraft:interact": {
                    "interactions": [
                        {
                            "on_interact": {
                                "filters": {
                                    "all_of": [
                                        {"test": "is_family", "subject": "other", "value": "player"},
                                        {"test": "is_sneaking", "subject": "other", "value": True},
                                    ]
                                }
                            },
                            "interact_text": f"action.interact.{NS}.menu",
                        }
                    ]
                },
            },
        },
    }
