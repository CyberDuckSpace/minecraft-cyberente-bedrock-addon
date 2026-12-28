import { system, world } from "@minecraft/server";
import { carDrivenBy, NS } from "./car.js";

const INTERVAL_TICKS = 10;
// The same values as in the Java add-on. In between nothing changes, so the lights do not flicker below street lamps.
const DARK = 7;
const BRIGHT = 10;

/** Tells the client when it is dark around a car, also in a tunnel. The night it knows by itself, see car_lights.py. */
export function registerHeadlights() {
    system.runInterval(() => {
        for (const player of world.getAllPlayers()) {
            const car = carDrivenBy(player);
            if (car) update(car);
        }
    }, INTERVAL_TICKS);
}

function update(car) {
    const { x, y, z } = car.location;
    const { min, max } = car.dimension.heightRange;
    // Outside of the world there is no light to ask for
    if (y < min || y + 1 >= max) return;
    // One block up: a car can stand in a slab or in snow
    const brightness = car.dimension.getLightLevel({ x, y: y + 1, z });
    if (brightness > DARK && brightness < BRIGHT) return;
    const isDark = brightness <= DARK;
    if (car.getProperty(`${NS}:dark`) !== isDark) car.setProperty(`${NS}:dark`, isDark);
}
