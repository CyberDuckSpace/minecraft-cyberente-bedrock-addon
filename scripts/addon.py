"""The add-on itself: writes files and collects what all features share (sounds, item icons, texts, manifests)."""

import json
import shutil
import uuid
import zipfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
NAME = "CyberEnte"
AUTHORS = ["CyberEnte", "KeksGauner"]
LANGUAGES = ["en_US", "de_DE"]
# 1.26.0 is the first version with @minecraft/server 2.5.0 (playerSwingStart, used for the horn).
MIN_ENGINE_VERSION = [1, 26, 0]
SCRIPT_MODULES = {"@minecraft/server": "2.5.0", "@minecraft/server-ui": "2.0.0"}
# Minecraft recognizes the packs by these ids. Never change the text, or worlds lose the add-on.
UUID_BASE = "https://github.com/keksgauner/cyberente_cars"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def _uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{UUID_BASE}/{name}"))


def _full_version() -> str:
    """package.json is the only place for the version."""
    return read_json(ROOT / "package.json")["version"]


def _version() -> list[int]:
    """Minecraft only accepts numbers, a suffix (-beta) is cut off."""
    return [int(number) for number in _full_version().split("-")[0].split(".")]


def file_name() -> str:
    """The add-on file with its version and the oldest Minecraft it runs on."""
    minecraft = ".".join(map(str, MIN_ENGINE_VERSION))
    return f"{NAME}-bedrock-{_full_version()}-mc{minecraft}.mcaddon"


class Addon:
    def __init__(self, out: Path):
        self.behavior = out / f"{NAME}_BP"
        self.resources = out / f"{NAME}_RP"
        self._out = out
        self._version = _version()
        self._sounds = {}
        self._item_icons = {}

    def write(self, path: Path, data):
        """Text is written as it is, everything else as JSON."""
        if not isinstance(data, str):
            write_json(path, data)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")

    def copy(self, source: Path, target: Path):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, target)

    def add_sound(self, sound_id: str, source: Path, target: str):
        self.copy(source, self.resources / f"{target}.ogg")
        self._sounds[sound_id] = {"category": "neutral", "max_distance": 48.0, "sounds": [target]}

    def add_picture(self, picture: Image.Image, target: str):
        path = self.resources / f"{target}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        picture.save(path)

    def add_item_icon(self, icon_id: str, picture: Image.Image, target: str):
        self.add_picture(picture, target)
        self._item_icons[icon_id] = {"textures": target}

    def finish(self, pack_icon: Image.Image):
        """Writes everything that needs all features. Call it last."""
        self._write_manifests()
        self._write_texts()
        self.write(
            self.resources / "sounds/sound_definitions.json",
            {"format_version": "1.20.20", "sound_definitions": self._sounds},
        )
        self.write(
            self.resources / "textures/item_texture.json",
            {"resource_pack_name": "cyberente", "texture_name": "atlas.items", "texture_data": self._item_icons},
        )
        shutil.copytree(ROOT / "src", self.behavior / "scripts", dirs_exist_ok=True)
        for pack in (self.behavior, self.resources):
            pack_icon.save(pack / "pack_icon.png")

    def package(self, target: Path):
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(self._out.rglob("*")):
                if file.is_file():
                    archive.write(file, file.relative_to(self._out))

    def _write_texts(self):
        """Joins assets/<feature>/texts/<language>.lang of all features. Both packs need the texts."""
        for language in LANGUAGES:
            files = sorted((ROOT / "assets").glob(f"*/texts/{language}.lang"))
            text = "".join(file.read_text(encoding="utf-8") for file in files)
            for pack in (self.behavior, self.resources):
                self.write(pack / f"texts/{language}.lang", text)
        for pack in (self.behavior, self.resources):
            self.write(pack / "texts/languages.json", LANGUAGES)

    def _write_manifests(self):
        script = {"type": "script", "language": "javascript", "entry": "scripts/main.js"}
        self.write(
            self.behavior / "manifest.json",
            {
                "format_version": 2,
                "header": self._header("bp"),
                "modules": [self._module("bp-data", {"type": "data"}), self._module("bp-script", script)],
                "dependencies": [
                    {"uuid": _uuid("rp"), "version": self._version},
                    *[{"module_name": name, "version": version} for name, version in SCRIPT_MODULES.items()],
                ],
                "metadata": {"authors": AUTHORS, "product_type": "addon"},
            },
        )
        self.write(
            self.resources / "manifest.json",
            {
                "format_version": 2,
                "header": {**self._header("rp"), "pack_scope": "world"},
                "modules": [self._module("rp-res", {"type": "resources"})],
                "dependencies": [{"uuid": _uuid("bp"), "version": self._version}],
                "metadata": {"authors": AUTHORS, "product_type": "addon"},
            },
        )

    def _header(self, pack: str) -> dict:
        return {
            "name": "pack.name",
            "description": "pack.description",
            "uuid": _uuid(pack),
            "version": self._version,
            "min_engine_version": MIN_ENGINE_VERSION,
        }

    def _module(self, name: str, content: dict) -> dict:
        return {**content, "uuid": _uuid(name), "version": self._version}
