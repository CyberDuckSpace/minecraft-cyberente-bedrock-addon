"""The steering wheel in front of the driver. It turns with the front wheels."""

from car_model import BLACK, BODY, CARS, METAL, PIXELS_PER_BLOCK, box

COLUMN, WHEEL = "car_steering_column", "car_steering_wheel"
SIZE = 5.4
BAR = 0.8  # width of the ring and the spokes
HUB = 1.5
LEAN = 22.5  # degrees, the upper edge is further in front
TURNS = 4  # times the angle of the front wheels


def bones(name: str) -> list[dict]:
    """The column leans, so that the wheel can turn around its own middle."""
    y, z = CARS[name]["steering_wheel"]
    middle = [CARS[name]["seats"][0][0] * PIXELS_PER_BLOCK, y, z]
    return [
        {"name": COLUMN, "parent": BODY, "pivot": middle, "rotation": [LEAN, 0, 0]},
        {"name": WHEEL, "parent": COLUMN, "pivot": middle, "cubes": _cubes(middle)},
    ]


def _cubes(middle: list) -> list[dict]:
    """A ring of four bars, a hub, and spokes to the left, to the right and down, so that turning is visible."""
    x, y, z = middle
    edge = (SIZE - BAR) / 2
    inside = SIZE - 2 * BAR
    return [
        *[box((x, y + side * edge, z), (SIZE, BAR, BAR), BLACK) for side in (1, -1)],
        *[box((x + side * edge, y, z), (BAR, inside, BAR), BLACK) for side in (1, -1)],
        box(middle, (inside, BAR, BAR / 2), METAL),
        box((x, y - inside / 4, z), (BAR, inside / 2, BAR / 2), METAL),
        box(middle, (HUB, HUB, BAR), BLACK),
    ]


def animations(namespace: str) -> dict:
    # Seen by the driver, above 0 is counter-clockwise.
    rotation = [0, 0, f"-v.steering * {TURNS}"]
    return {f"animation.{namespace}.steering": {"loop": True, "bones": {WHEEL: {"rotation": rotation}}}}


def client_entity(namespace: str) -> dict:
    return {"animations": {"steering": f"animation.{namespace}.steering"}, "scripts": {"animate": ["steering"]}}
