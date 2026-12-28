import { registerHeadlights } from "./headlights.js";
import { Horn } from "./horn.js";
import { registerMenu } from "./menu.js";
import { registerPlacement } from "./placement.js";
import { Ram } from "./ram.js";
import { registerSpeedometer } from "./speedometer.js";

export function registerCars() {
    const horn = new Horn();
    horn.register();
    new Ram().register();
    registerMenu(horn);
    registerPlacement();
    registerSpeedometer();
    registerHeadlights();
}
