"""Draws the car models as pictures: item icons, pack icon and previews.

A model file has +X on the left side of a car that looks to -Z. Here X is mirrored, so that a picture shows the car as
it is in the game.
"""

import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

OVERSAMPLING = 3
NIGHT = 0.3
NIGHT_SKY = (16, 18, 30, 255)
NIGHT_GROUND = ((44, 46, 66), (38, 40, 58))
GROUND_BLOCKS = 40

# Upper left corner of the picture on a face (0 = low, 1 = high), then where its right and its lower edge go (axis, way).
# "up" and "down" are turned by half a turn compared to the Java Edition.
FACES = {
    "north": ((1, 1, 0), (0, -1), (1, -1)),
    "south": ((0, 1, 1), (0, 1), (1, -1)),
    "east": ((1, 1, 1), (2, -1), (1, -1)),
    "west": ((0, 1, 0), (2, 1), (1, -1)),
    "up": ((1, 1, 1), (0, -1), (2, -1)),
    "down": ((1, 0, 0), (0, -1), (2, 1)),
}
SHADE = {"x": 0.753, "y": 1.0, "z": 0.867}


@dataclass
class Face:
    bone: str
    corner: np.ndarray
    right: np.ndarray
    down: np.ndarray
    uv: dict
    shade: float


@dataclass
class Layer:
    """A model with its texture. ``glow`` = light that is added, as strong as this; None = a normal model."""

    geometry: dict
    texture: Image.Image
    glow: float | None = None
    pose: dict = field(default_factory=dict)


def render(geometry: dict, texture, size: int, yaw: float = -145, pitch: float = 24) -> Image.Image:
    """One model without background, as large as it fits."""
    camera = _camera(yaw, pitch)
    faces = _faces(geometry, {})
    points = np.array([camera @ point for face in faces for point in _corners(face)])
    low, high = points.min(0), points.max(0)
    pixels = size * OVERSAMPLING
    scale = pixels * 0.94 / max(high[0] - low[0], high[1] - low[1])
    canvas = _Canvas(pixels, camera, scale, (low + high) / 2)
    canvas.draw(faces, Image.open(texture))
    return canvas.picture(size)


def night_scene(layers: list[Layer], size: int, yaw: float, pitch: float, blocks: float, middle: tuple) -> Image.Image:
    """Models in the dark on the ground. The picture is ``blocks`` wide around ``middle`` (left, up, front in blocks)."""
    camera = _camera(yaw, pitch)
    pixels = size * OVERSAMPLING
    left, up, front = middle
    canvas = _Canvas(pixels, camera, pixels / (blocks * 16), camera @ np.array([-left * 16, up * 16, -front * 16]), NIGHT_SKY)
    ground = Image.new("RGB", (GROUND_BLOCKS, GROUND_BLOCKS))
    ground.putdata([NIGHT_GROUND[(x + y) % 2] for y in range(GROUND_BLOCKS) for x in range(GROUND_BLOCKS)])
    half = GROUND_BLOCKS * 8
    uv = {"uv": [0, 0], "uv_size": [GROUND_BLOCKS, GROUND_BLOCKS]}
    side = np.array([2.0 * half, 0, 0]), np.array([0, 0, 2.0 * half])
    canvas.draw([Face("ground", np.array([-half, 0.0, -half]), *side, uv, 1.0)], ground)
    for layer in layers:
        canvas.draw(_faces(layer.geometry, layer.pose), layer.texture, layer.glow, NIGHT)
    return canvas.picture(size)


class _Canvas:
    def __init__(self, pixels: int, camera, scale: float, middle, background=(0, 0, 0, 0)):
        self._camera = camera
        self._image = np.full((pixels, pixels, 4), background, float)
        self._depth = np.full((pixels, pixels), -1e9)
        steps = (np.arange(pixels) + 0.5 - pixels / 2) / scale
        self._x, self._y = np.meshgrid(steps + middle[0], middle[1] - steps)

    def draw(self, faces: list[Face], texture: Image.Image, glow: float | None = None, brightness: float = 1.0):
        pixels = np.asarray(texture.convert("RGBA")).astype(float)
        # Glass and light come last, they do not hide each other
        for face in sorted(faces, key=lambda face: face.bone == "car_glass"):
            self._draw_face(face, pixels, glow, brightness)

    def _draw_face(self, face: Face, texture, glow, brightness: float):
        corner, right, down = (self._camera @ vector for vector in (face.corner, face.right, face.down))
        area = right[0] * down[1] - right[1] * down[0]
        # Only seen from outside: then the picture is not mirrored
        if area > -1e-9:
            return
        part = self._part(corner, right, down)
        image, depth = self._image[part], self._depth[part]
        x, y = self._x[part] - corner[0], self._y[part] - corner[1]
        u = (x * down[1] - y * down[0]) / area
        v = (y * right[0] - x * right[1]) / area
        z = corner[2] + u * right[2] + v * down[2]
        hit = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1) & (z > depth)
        colors = _sample(texture, face.uv, u[hit], v[hit])
        old = image[hit]
        if glow is not None:
            strength = colors[:, 3:] / 255 * glow
            image[hit] = np.concatenate([old[:, :3] + colors[:, :3] * strength, old[:, 3:]], 1)
            return
        glass = face.bone == "car_glass"
        alpha = colors[:, 3:] / 255 if glass else np.ones((len(colors), 1))
        lit = colors[:, :3] * face.shade * brightness
        image[hit] = np.concatenate([lit * alpha + old[:, :3] * (1 - alpha), np.maximum(old[:, 3:], alpha * 255)], 1)
        if not glass:
            depth[hit] = z[hit]

    def _part(self, corner, right, down) -> tuple:
        """The rows and columns of the picture around a face."""
        x = [corner[0] + i * right[0] + j * down[0] for i in (0, 1) for j in (0, 1)]
        y = [corner[1] + i * right[1] + j * down[1] for i in (0, 1) for j in (0, 1)]
        columns, rows = np.searchsorted(self._x[0], [min(x), max(x)]), np.searchsorted(-self._y[:, 0], [-max(y), -min(y)])
        return slice(*rows), slice(*columns)

    def picture(self, size: int) -> Image.Image:
        return Image.fromarray(self._image.clip(0, 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)


def _sample(texture, uv: dict, u, v):
    """The pixels at these places of a face. A negative size mirrors the picture."""
    height, width = texture.shape[:2]
    columns, rows = (
        np.clip(np.floor(start + place * length), min(start, start + length), max(start, start + length) - 1)
        for start, length, place in zip(uv["uv"], uv["uv_size"], (u, v))
    )
    return texture[np.clip(rows, 0, height - 1).astype(int), np.clip(columns, 0, width - 1).astype(int)]


def _camera(yaw: float, pitch: float):
    return _turn("x", pitch) @ _turn("y", yaw)


def _turn(axis: str, degrees: float):
    """Right-handed rotation."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return np.array(
        {
            "x": [[1, 0, 0], [0, c, -s], [0, s, c]],
            "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
            "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]],
        }[axis]
    )


def _mirrored(position) -> np.ndarray:
    return np.array([-position[0], position[1], position[2]], float)


def _rotation(degrees):
    """Minecraft turns around X and Y the other way in this mirrored space."""
    x, y, z = degrees
    return _turn("z", z) @ _turn("y", -y) @ _turn("x", -x)


def _corners(face: Face) -> list:
    return [face.corner + i * face.right + j * face.down for i in (0, 1) for j in (0, 1)]


def _faces(geometry: dict, pose: dict) -> list[Face]:
    """All faces of a model. ``pose``: bone -> {"rotation", "position", "scale"} like in an animation."""
    bones = {bone["name"]: bone for bone in geometry["minecraft:geometry"][0]["bones"]}

    def placed(name: str | None, point, is_direction: bool = False):
        """From a bone to the world."""
        while name:
            bone, moved = bones[name], pose.get(name, {})
            pivot = _mirrored(bone.get("pivot", [0, 0, 0]))
            turns = np.array(bone.get("rotation", [0, 0, 0]), float) + moved.get("rotation", [0, 0, 0])
            matrix = _rotation(turns) * moved.get("scale", 1)
            point = matrix @ point if is_direction else matrix @ (point - pivot) + pivot + _mirrored(moved.get("position", [0, 0, 0]))
            name = bone.get("parent")
        return point

    faces = []
    for bone in bones.values():
        for cube in bone.get("cubes", []):
            size = np.array(cube["size"], float)
            low = _mirrored(cube["origin"]) - [size[0], 0, 0]
            for name, uv in cube["uv"].items():
                corner, *ways = FACES[name]
                right, down = (np.eye(3)[axis] * size[axis] * way for axis, way in ways)
                shade = SHADE[next(axis for axis, used in zip("xyz", np.abs(right) + np.abs(down)) if not used)] if size.all() else 1.0
                faces.append(
                    Face(
                        bone["name"],
                        placed(bone["name"], low + size * corner),
                        placed(bone["name"], right, True),
                        placed(bone["name"], down, True),
                        uv,
                        shade,
                    )
                )
    return faces
