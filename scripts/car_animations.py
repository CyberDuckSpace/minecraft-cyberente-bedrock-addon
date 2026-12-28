"""Animations of the battle car: the mouth that bites, wheels that roll and steer (see car_motion.py).

-Z is the front of the models. Turning around X: above 0 = the front goes down. Around Y: above 0 = to the right.
"""

import math

TICKS_PER_SECOND = 20
# When the mouth snaps shut, that is when mobs get hurt.
BITE_TICK = 5
STRIKE_TICKS = 16

# Tick -> value, straight lines in between. The same values as in StrikeAnimation of the Java add-on.
REACH = {0: 0, 3: -0.15, 5: 1, 9: 1, STRIKE_TICKS: 0}  # 1 = completely out
MOUTH = {0: 0, 3: 1, 4: 1, BITE_TICK: 0, 7: 0.4, 8: 0}  # 1 = wide open
PITCH = {0: 0, 3: 3, 5: -3, 8: 1, 11: 0}  # degrees, above 0 = nose up
REACH_PIXELS = 12.8
UPPER_JAW_ANGLE = 40
LOWER_JAW_ANGLE = 18

WHEEL_RADIUS = 0.3125  # blocks
# Faster wheels would look like they stand still or roll backwards.
MAX_ROLL_PER_SECOND = 1200


def animations(namespace: str) -> dict:
    return {f"animation.{namespace}.strike": _strike(), f"animation.{namespace}.wheels": _wheels()}


def client_entity(namespace: str) -> dict:
    """What the client entity needs, so that the wheels move all the time. The script plays the strike."""
    return {
        "animations": {"wheels": f"animation.{namespace}.wheels"},
        "scripts": {
            "initialize": ["v.roll = 0;"],
            "pre_animation": _wheel_variables(),
            "animate": ["wheels"],
        },
    }


def _strike() -> dict:
    return {
        "animation_length": STRIKE_TICKS / TICKS_PER_SECOND,
        "bones": {
            "car_body": {"rotation": _keyframes(PITCH, lambda pitch: [-pitch, 0, 0])},
            "car_ram": {"position": _keyframes(REACH, lambda reach: [0, 0, -reach * REACH_PIXELS])},
            "car_jaw_upper": {"rotation": _keyframes(MOUTH, lambda mouth: [-mouth * UPPER_JAW_ANGLE, 0, 0])},
            "car_jaw_lower": {"rotation": _keyframes(MOUTH, lambda mouth: [mouth * LOWER_JAW_ANGLE, 0, 0])},
        },
    }


def _keyframes(frames: dict, vector) -> dict:
    return {str(tick / TICKS_PER_SECOND): [round(axis, 3) for axis in vector(value)] for tick, value in frames.items()}


def _wheels() -> dict:
    front = {"rotation": ["v.roll", "v.steering", 0]}
    back = {"rotation": ["v.roll", 0, 0]}
    return {
        "loop": True,
        "bones": {
            "car_wheel_front_left": front,
            "car_wheel_front_right": front,
            "car_wheel_back_left": back,
            "car_wheel_back_right": back,
        },
    }


def _wheel_variables() -> list[str]:
    roll_per_block = round(math.degrees(1 / WHEEL_RADIUS), 2)
    return [
        f"v.roll_speed = math.min(q.ground_speed * {roll_per_block}, {MAX_ROLL_PER_SECOND});",
        "v.roll = math.mod(v.roll + v.direction * v.roll_speed * q.delta_time, 360);",
    ]
