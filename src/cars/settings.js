import { NS } from "./car.js";
import { COLORS, HORNS } from "./generated.js";

// Color and horn are saved as the position in these lists: in the car, and in the player for the next car.
const CHOICES = { color: COLORS, horn: HORNS };

export const hornOf = (car) => HORNS[Number(car.getProperty(`${NS}:horn`))] ?? HORNS[0];

export function choose(player, car, setting, index) {
    car.setProperty(`${NS}:${setting}`, index);
    player.setDynamicProperty(`${NS}:${setting}`, index);
}

/** Gives a new car the color and horn the player chose last. */
export function applyLastChoices(player, car) {
    for (const [setting, choices] of Object.entries(CHOICES)) {
        const saved = player.getDynamicProperty(`${NS}:${setting}`);
        car.setProperty(`${NS}:${setting}`, choices[saved] ? saved : 0);
    }
}
