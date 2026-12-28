"""Draws the cars at night with their lights on, to check where beams, lamps, pipes and steering wheel are."""

import car_lights
import car_steering
from car_model import CARS, NS
from PIL import Image, ImageDraw
from render import Layer, night_scene

SIZE = 400
STEERING = 30  # degrees of the front wheels, to the right
# Yaw, pitch, width in blocks, middle (left, up, front in blocks), strength of the rear lights
VIEWS = {
    "headlights": (-125, 22, 12, (0, 0.5, 4), 0),
    "rear lights": (30, 20, 5, (0, 0.8, 0), car_lights.REAR_LIGHT),
    "brake lights": (30, 20, 5, (0, 0.8, 0), 1),
    "steering to the right": (0, 8, 1.3, None, 0),
}


def night_preview(model, texture) -> Image.Image:
    """One row for each car. ``model`` and ``texture`` make the car itself from its name."""
    sheet = Image.new("RGB", (SIZE * len(VIEWS), SIZE * len(CARS)))
    pen = ImageDraw.Draw(sheet)
    for row, (name, car) in enumerate(CARS.items()):
        lights = car_lights.models(NS, name)
        pose = {car_steering.WHEEL: {"rotation": [0, 0, -STEERING * car_steering.TURNS]}}
        for column, (title, (yaw, pitch, blocks, middle, rear)) in enumerate(VIEWS.items()):
            y, z = car["steering_wheel"]
            layers = [
                Layer(model(name), texture(name), pose=pose),
                Layer(lights["headlights"], car_lights.texture(car_lights.WARM_WHITE), 1),
                Layer(lights["rear"], car_lights.texture(car_lights.RED), rear),
            ]
            picture = night_scene(layers, SIZE, yaw, pitch, blocks, middle or (car["seats"][0][0], y / 16, -z / 16))
            sheet.paste(picture.convert("RGB"), (column * SIZE, row * SIZE))
            pen.text((column * SIZE + 10, row * SIZE + 8), f"{name}: {title}", fill=(230, 230, 230))
    return sheet
