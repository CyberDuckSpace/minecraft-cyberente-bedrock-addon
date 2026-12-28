"""What the client works out about the drive of every car, for wheels, lights and exhaust. No script and no packets."""

MAX_STEERING_ANGLE = 30
FULL_STEERING_TURN = 100  # degrees per second
STEERING_SPEED = 8

# Two averages of the speed, the slow one lags behind. Their distance is about a sixth of the acceleration.
QUICK_AVERAGE = 12  # per second
SLOW_AVERAGE = 4
NOTICEABLE_GAIN = 0.5  # blocks per second, about 3 blocks per second²


def client_entity() -> dict:
    """
    Variables for the other features:

    - ``v.direction``: 1 = forward, -1 = backwards
    - ``v.steering``: degrees, above 0 = to the right
    - ``v.gain``: above 0 = gets faster, below 0 = brakes
    """
    angle_per_turn = MAX_STEERING_ANGLE / FULL_STEERING_TURN
    return {
        "scripts": {
            "initialize": [
                "v.steering = 0;",
                "v.last_yaw = q.body_y_rotation;",
                "v.quick_speed = 0;",
                "v.slow_speed = 0;",
                "v.gain = 0;",
            ],
            "pre_animation": [
                "v.forward = q.position_delta(2) * math.cos(q.body_y_rotation)"
                " - q.position_delta(0) * math.sin(q.body_y_rotation);",
                "v.direction = v.forward < 0 ? -1 : 1;",
                "v.turn = q.delta_time > 0 ? math.min_angle(q.body_y_rotation - v.last_yaw) / q.delta_time : 0;",
                "v.last_yaw = q.body_y_rotation;",
                f"v.wanted_steering = math.clamp(v.direction * v.turn * {angle_per_turn},"
                f" -{MAX_STEERING_ANGLE}, {MAX_STEERING_ANGLE});",
                follow("v.steering", "v.wanted_steering", STEERING_SPEED),
                follow("v.quick_speed", "q.ground_speed", QUICK_AVERAGE),
                follow("v.slow_speed", "q.ground_speed", SLOW_AVERAGE),
                "v.gain = v.quick_speed - v.slow_speed;",
            ],
        }
    }


def follow(variable: str, wanted: str, speed: float) -> str:
    """Moves a variable smoothly to its new value, equally fast at any frame rate."""
    return f"{variable} = {variable} + ({wanted} - {variable}) * math.min(q.delta_time * {speed}, 1);"


def approach(variable: str, wanted: str, per_second: float) -> str:
    """Moves a variable to its new value with a fixed speed."""
    step = f"q.delta_time * {per_second}"
    return f"{variable} = {variable} + math.clamp({wanted} - {variable}, -{step}, {step});"
