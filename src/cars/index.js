import { Horn } from "./horn.js";
import { registerMenu } from "./menu.js";
import { registerPlacement } from "./placement.js";
import { registerSpeedometer } from "./speedometer.js";

export function registerCars() {
    const horn = new Horn();
    horn.register();
    registerMenu(horn);
    registerPlacement();
    registerSpeedometer();
}
