"""Builds the CyberEnte add-on (behavior pack + resource pack) into build/."""

import shutil

from addon import ROOT, Addon, file_name
from PIL import Image

import server_car
from cars import add_cars, night, picture, preview

OUT = ROOT / "build"
SKY_BLUE = (111, 190, 232, 255)


def pack_icon() -> Image.Image:
    icon = Image.new("RGBA", (256, 256), SKY_BLUE)
    icon.alpha_composite(picture("sports", 240), (8, 8))
    return icon.convert("RGB")


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    addon = Addon(OUT / "packs")
    add_cars(addon)
    addon.finish(pack_icon())
    addon.package(OUT / file_name())
    server_car.export(OUT / "server")
    preview().save(OUT / "preview.png")
    night().save(OUT / "preview-night.png")


if __name__ == "__main__":
    main()
