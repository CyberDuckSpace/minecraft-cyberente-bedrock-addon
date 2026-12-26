import { ItemStack, system, world } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { isCar, isOccupied, NS } from "./car.js";
import { COLORS, HORNS } from "./generated.js";
import { choose } from "./settings.js";

const MAX_DISTANCE = 10;
const colorIcon = (color) => `textures/cyberente/cars/ui/${color}`;

/** Sneaking and tapping a car opens its menu. */
export function registerMenu(horn) {
    world.beforeEvents.playerInteractWithEntity.subscribe((event) => {
        const { player, target } = event;
        if (!player.isSneaking || !isCar(target)) return;
        event.cancel = true;
        system.run(() => openMenu(player, target, horn).catch((error) => console.warn(`[${NS}] menu failed: ${error}`)));
    });
}

function openMenu(player, car, horn) {
    return showForm(player, car, "menu.title", [
        { text: "menu.color", icon: colorIcon(COLORS[0]), action: () => chooseColor(player, car) },
        { text: "menu.horn", action: () => chooseHorn(player, car, horn) },
        { text: "menu.pickup", action: () => pickUp(player, car) },
    ]);
}

function chooseColor(player, car) {
    const buttons = COLORS.map((color, index) => ({
        text: `color.${color}`,
        icon: colorIcon(color),
        action: () => choose(player, car, "color", index),
    }));
    return showForm(player, car, "menu.color", buttons);
}

function chooseHorn(player, car, horn) {
    const buttons = HORNS.map(({ id }, index) => ({
        text: `horn.${id}`,
        action: () => {
            choose(player, car, "horn", index);
            horn.honk(car);
        },
    }));
    return showForm(player, car, "menu.horn", buttons);
}

async function showForm(player, car, title, buttons) {
    const form = new ActionFormData().title({ translate: `${NS}.${title}` });
    for (const { text, icon } of buttons) form.button({ translate: `${NS}.${text}` }, icon);
    const { selection } = await form.show(player);
    // Forms stay open for any time: the car can be gone or far away when the answer arrives.
    if (selection !== undefined && isInReach(player, car)) await buttons[selection].action();
}

function isInReach(player, car) {
    if (!player.isValid || !isCar(car) || player.dimension.id !== car.dimension.id) return false;
    const a = player.location;
    const b = car.location;
    return Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z) <= MAX_DISTANCE;
}

function pickUp(player, car) {
    if (isOccupied(car)) {
        player.onScreenDisplay.setActionBar({ translate: `${NS}.message.occupied` });
        return;
    }
    const item = new ItemStack(`${car.typeId}_item`, 1);
    car.remove();
    const rest = player.getComponent("minecraft:inventory")?.container?.addItem(item);
    if (rest) player.dimension.spawnItem(rest, player.location);
}
