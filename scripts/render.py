"""Draws the car models as pictures: item icons, pack icon and preview."""

import math

import numpy as np
from PIL import Image


def render(geo, texture, size, yaw=-145, pitch=24):
    """Small z-buffer renderer for icons and for checking the models."""
    tex = np.asarray(Image.open(texture).convert("RGBA")).astype(float)
    s = size * 3
    y, p = math.radians(yaw), math.radians(pitch)
    rot = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]]) @ np.array(
        [[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]]
    )
    faces = []
    for bone in geo["minecraft:geometry"][0]["bones"]:
        for c in bone.get("cubes", []):
            o, d = np.array(c["origin"], float), np.array(c["size"], float)
            for face, (axis, side) in {
                "west": (0, 0),
                "east": (0, 1),
                "down": (1, 0),
                "up": (1, 1),
                "north": (2, 0),
                "south": (2, 1),
            }.items():
                n = np.zeros(3)
                n[axis] = 1 if side else -1
                if (rot @ n)[2] <= 0 or face not in c["uv"]:
                    continue
                a = o.copy()
                a[axis] += d[axis] * side
                u, v = [np.eye(3)[i] * d[i] for i in range(3) if i != axis]
                if axis == 0:
                    u, v = v, u
                faces.append((bone["name"] == "car_glass", a, u, v, c["uv"][face], 0.62 + 0.38 * [0.35, 1, 0.65][axis]))
    pts = np.array([rot @ (a + i * u + j * v) for _, a, u, v, _, _ in faces for i in (0, 1) for j in (0, 1)])
    lo, hi = pts.min(0), pts.max(0)
    k = s * 0.94 / max(hi[0] - lo[0], hi[1] - lo[1])
    mid = (lo + hi) / 2
    img, depth = np.zeros((s, s, 4)), np.full((s, s), -1e9)
    gx, gy = np.meshgrid((np.arange(s) + 0.5 - s / 2) / k + mid[0], -(np.arange(s) + 0.5 - s / 2) / k + mid[1])
    for glass, a, u, v, uv, light in sorted(faces, key=lambda f: f[0]):
        a, u, v = rot @ a, rot @ u, rot @ v
        det = u[0] * v[1] - u[1] * v[0]
        if abs(det) < 1e-9:
            continue
        px, py = gx - a[0], gy - a[1]
        i = (px * v[1] - py * v[0]) / det
        j = (py * u[0] - px * u[1]) / det
        z = a[2] + i * u[2] + j * v[2]
        hit = (i >= 0) & (i <= 1) & (j >= 0) & (j <= 1) & (z > depth)
        tx = np.clip(uv["uv"][0] + i[hit] * uv["uv_size"][0], 0, 63).astype(int)
        ty = np.clip(uv["uv"][1] + (1 - j[hit]) * uv["uv_size"][1], 0, 31).astype(int)
        t = tex[ty, tx]
        al = t[:, 3:] / 255 if glass else np.ones((len(t), 1))
        old = img[hit]
        img[hit] = np.concatenate([t[:, :3] * light * al + old[:, :3] * (1 - al), np.maximum(old[:, 3:], al * 255)], 1)
        if not glass:
            depth[hit] = z[hit]
    return Image.fromarray(img.clip(0, 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)
