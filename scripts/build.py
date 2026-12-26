"""Builds the CyberEnte Cars add-on (behavior pack + resource pack) into build/."""

import json
import math
import shutil
import struct
import uuid
import zipfile
from pathlib import Path

from PIL import Image
from render import render

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
OUT = ROOT / "build"
BP = OUT / "packs/CyberEnteCars_BP"
RP = OUT / "packs/CyberEnteCars_RP"
NS = "cyberente_cars"
# package.json is the only place for the version. Minecraft only accepts numbers, a suffix (-beta) is cut off.
VERSION = [int(n) for n in json.loads((ROOT / "package.json").read_text())["version"].split("-")[0].split(".")]
# 1.26.0 is the first version with @minecraft/server 2.5.0 (playerSwingStart, used for the horn).
ENGINE = [1, 26, 0]
COLORS = ["red", "blue", "light_blue", "green", "yellow", "orange", "purple", "pink", "black", "white", "gray", "cyan"]
HORNS = ["classic", "melody", "siren", "truck", "bell", "boat"]
# name -> (km/h, extra crafting ingredient, English, German, icon color)
CARS = {
    "classic": (43.2, "iron_ingot", "Classic Car", "Klassisches Auto", "red"),
    "sports": (72.0, "gold_ingot", "Sports Car", "Sportwagen", "yellow"),
    "sedan": (54.0, "copper_ingot", "Sedan", "Limousine", "blue"),
    "compact": (36.0, "quartz", "Compact Car", "Kleinwagen", "cyan"),
    "van": (32.4, "chest", "Bus", "Bus", "orange"),
    "rover": (43.2, "diamond", "Space Rover", "Raumauto", "white"),
}
SEATS = json.loads((ASSETS / "seats.json").read_text(encoding="utf-8"))


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"https://github.com/keksgauner/{NS}/{name}"))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        data if isinstance(data, str) else json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def source_geometry(name):
    return json.loads((ASSETS / f"models/{name}.geo.json").read_text())["minecraft:geometry"][0]


def geometry(name):
    """Source models are centered on the driver, a standalone entity needs the middle of the car at 0/0."""
    geo = source_geometry(name)
    dx, dz = (v * 16 for v in SEATS[name]["driver"])
    bones = []
    for bone in geo["bones"]:
        cubes = [
            {**c, "origin": [round(c["origin"][0] - dx, 3), c["origin"][1], round(c["origin"][2] - dz, 3)]}
            for c in bone.get("cubes", [])
        ]
        new = {"name": bone["name"], "pivot": [0, 0, 0]}
        if "parent" in bone:
            new["parent"] = bone["parent"]
        if cubes:
            new["cubes"] = cubes
        bones.append(new)
    return {
        "format_version": "1.16.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": f"geometry.{NS}.{name}",
                    "texture_width": 64,
                    "texture_height": 32,
                    "visible_bounds_width": 6,
                    "visible_bounds_height": 4,
                    "visible_bounds_offset": [0, 1, 0],
                },
                "bones": bones,
            }
        ],
    }


def seconds(ogg):
    """Length of an Ogg Vorbis file: position of the last sample divided by the sample rate."""
    data = ogg.read_bytes()
    rate = struct.unpack_from("<I", data, data.index(b"\x01vorbis") + 12)[0]
    return struct.unpack_from("<q", data, data.rindex(b"OggS") + 6)[0] / rate


def texture(color):
    return ASSETS / f"textures/{color}.png"


def behavior(name):
    kmh, *_ = CARS[name]
    model = SEATS[name]
    # Seats: +X is left, +Z is front. The driver has to be the first seat.
    seats = [{"position": [x, 0.3, z], "lock_rider_rotation": 100} for x, z in [model["driver"], *model["passengers"]]]
    no_damage = [
        "fall",
        "suffocation",
        "drowning",
        "fire",
        "fire_tick",
        "lava",
        "contact",
        "freezing",
        "magma",
        "campfire",
    ]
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
                        *[{"cause": c, "deals_damage": "no"} for c in no_damage],
                    ]
                },
                "minecraft:knockback_resistance": {"value": 1},
                "minecraft:fire_immune": {},
                "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "breathes_lava": True},
                "minecraft:physics": {},
                "minecraft:persistent": {},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": True},
                # Mount formula: blocks per second = value * 43.17
                "minecraft:movement": {"value": round(kmh / 3.6 / 43.17, 3)},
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


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    header = lambda kind: {
        "name": "pack.name",
        "description": "pack.description",
        "uuid": uid(kind),
        "version": VERSION,
        "min_engine_version": ENGINE,
    }
    write(
        BP / "manifest.json",
        {
            "format_version": 2,
            "header": header("bp"),
            "modules": [
                {"type": "data", "uuid": uid("bp-data"), "version": VERSION},
                {
                    "type": "script",
                    "language": "javascript",
                    "entry": "scripts/main.js",
                    "uuid": uid("bp-script"),
                    "version": VERSION,
                },
            ],
            "dependencies": [
                {"uuid": uid("rp"), "version": VERSION},
                {"module_name": "@minecraft/server", "version": "2.5.0"},
                {"module_name": "@minecraft/server-ui", "version": "2.0.0"},
            ],
            "metadata": {"authors": ["CyberEnte", "KeksGauner"], "product_type": "addon"},
        },
    )
    write(
        RP / "manifest.json",
        {
            "format_version": 2,
            "header": {**header("rp"), "pack_scope": "world"},
            "modules": [{"type": "resources", "uuid": uid("rp-res"), "version": VERSION}],
            "dependencies": [{"uuid": uid("bp"), "version": VERSION}],
            "metadata": {"authors": ["CyberEnte", "KeksGauner"], "product_type": "addon"},
        },
    )
    horns = []
    sounds = {}
    for h in HORNS:
        src = ASSETS / f"sounds/{h}.ogg"
        dst = RP / f"sounds/cyberente/cars/{h}.ogg"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dst)
        horns.append({"id": h, "ticks": math.ceil(seconds(src) * 20)})
        sounds[f"{NS}:horn.{h}"] = {
            "category": "neutral",
            "max_distance": 48.0,
            "sounds": [f"sounds/cyberente/cars/{h}"],
        }
    write(RP / "sounds/sound_definitions.json", {"format_version": "1.20.20", "sound_definitions": sounds})
    write(BP / "scripts/main.js", (ROOT / "src/main.js").read_text().replace("/*HORNS*/[]", json.dumps(horns)))
    (RP / "textures/cyberente/cars/ui").mkdir(parents=True)
    for c in COLORS:
        shutil.copy(texture(c), RP / f"textures/cyberente/cars/{c}.png")
        shutil.copy(ASSETS / f"icons/{c}.png", RP / f"textures/cyberente/cars/ui/{c}.png")
    write(
        RP / f"render_controllers/{NS}.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                f"controller.render.{NS}": {
                    "arrays": {"textures": {"Array.colors": [f"Texture.{c}" for c in COLORS]}},
                    "geometry": "Geometry.default",
                    "materials": [{"*": "Material.default"}, {"car_glass": "Material.glass"}],
                    "textures": [f"Array.colors[q.property('{NS}:color')]"],
                }
            },
        },
    )
    icons = {}
    en = ["pack.name=CyberEnte Cars", "pack.description=Six cars you can craft, drive and paint."]
    de = ["pack.name=CyberEnte Autos", "pack.description=Sechs Autos zum Craften, Fahren und Umfärben."]
    sheet = Image.new("RGBA", (1200, 760), (238, 241, 245, 255))
    for n, (name, (kmh, extra, name_en, name_de, icon)) in enumerate(CARS.items()):
        geo = geometry(name)
        item = f"{NS}:{name}_item"
        write(RP / f"models/entity/{NS}.{name}.geo.json", geo)
        write(BP / f"entities/{name}.behavior.json", behavior(name))
        write(
            RP / f"entity/{name}.entity.json",
            {
                "format_version": "1.10.0",
                "minecraft:client_entity": {
                    "description": {
                        "identifier": f"{NS}:{name}",
                        "materials": {"default": "entity_alphatest_one_sided", "glass": "entity_alphablend"},
                        "textures": {c: f"textures/cyberente/cars/{c}" for c in COLORS},
                        "geometry": {"default": f"geometry.{NS}.{name}"},
                        "render_controllers": [f"controller.render.{NS}"],
                    }
                },
            },
        )
        write(
            BP / f"items/{name}.item.json",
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
        write(
            BP / f"recipes/{name}.recipe.json",
            {
                "format_version": "1.21.90",
                "minecraft:recipe_shaped": {
                    "description": {"identifier": f"{NS}:{name}_recipe"},
                    "tags": ["crafting_table"],
                    "pattern": ["XGX", "IRI", "L L"],
                    "key": {
                        "X": {"item": f"minecraft:{extra}"},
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
        write(
            BP / f"loot_tables/cyberente/cars/{name}.json",
            {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": item, "weight": 1}]}]},
        )
        p = RP / f"textures/cyberente/cars/items/{name}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        render(geo, texture(icon), 32).save(p)
        icons[f"{NS}_{name}"] = {"textures": f"textures/cyberente/cars/items/{name}"}
        for lines, label in ((en, name_en), (de, name_de)):
            lines += [f"item.{item}={label}", f"entity.{NS}:{name}.name={label}"]
        pic = render(geo, texture(icon), 370)
        sheet.alpha_composite(pic, (15 + n % 3 * 395, 5 + n // 3 * 375))
    write(
        RP / "textures/item_texture.json",
        {"resource_pack_name": NS, "texture_name": "atlas.items", "texture_data": icons},
    )
    sheet.convert("RGB").save(OUT / "preview.png")
    icon = Image.new("RGBA", (256, 256), (111, 190, 232, 255))
    icon.alpha_composite(render(geometry("sports"), texture("yellow"), 240), (8, 8))
    for pack in (BP, RP):
        icon.convert("RGB").save(pack / "pack_icon.png")
    ui = {
        "menu.title": ("Car", "Auto"),
        "menu.color": ("Color", "Farbe"),
        "menu.horn": ("Horn", "Hupe"),
        "menu.pickup": ("Pick up", "Einpacken"),
        "message.no_space": ("No space for the car", "Kein Platz für das Auto"),
        "message.occupied": ("Someone is still sitting in the car", "Im Auto sitzt noch jemand"),
        **{
            f"horn.{k}": v
            for k, v in {
                "classic": ("Classic", "Klassisch"),
                "melody": ("Melody", "Melodie"),
                "siren": ("Siren", "Martinshorn"),
                "truck": ("Truck", "Lkw"),
                "bell": ("Bicycle bell", "Fahrradklingel"),
                "boat": ("Boat horn", "Bootshupe"),
            }.items()
        },
        **{
            f"color.{k}": (k.replace("_", " ").capitalize(), g)
            for k, g in zip(
                COLORS,
                [
                    "Rot",
                    "Blau",
                    "Hellblau",
                    "Grün",
                    "Gelb",
                    "Orange",
                    "Lila",
                    "Rosa",
                    "Schwarz",
                    "Weiß",
                    "Grau",
                    "Cyan",
                ],
            )
        },
    }
    for k, (a, b) in ui.items():
        en.append(f"{NS}.{k}={a}")
        de.append(f"{NS}.{k}={b}")
    en += [f"action.interact.{NS}.ride=Get in", f"action.interact.{NS}.menu=Car menu"]
    de += [f"action.interact.{NS}.ride=Einsteigen", f"action.interact.{NS}.menu=Auto-Menü"]
    for pack in (BP, RP):
        write(pack / "texts/languages.json", ["en_US", "de_DE"])
        write(pack / "texts/en_US.lang", "\n".join(en) + "\n")
        write(pack / "texts/de_DE.lang", "\n".join(de) + "\n")
    with zipfile.ZipFile(OUT / "CyberEnteCars.mcaddon", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(BP.parent.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(BP.parent))


if __name__ == "__main__":
    main()
