import { EntitySwingSource, ItemStack, system, world } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";

const NS = "cyberente_cars";
const COLORS = ["red", "blue", "light_blue", "green", "yellow", "orange", "purple", "pink", "black", "white", "gray", "cyan"];
// Cooldowns in ticks match the length of each sound, so horns do not overlap.
const HORNS = /*HORNS*/[];
// Hitting something, a block or nothing at all. Using, building or dropping items must not honk.
const HORN_SWINGS = new Set([EntitySwingSource.Attack, EntitySwingSource.Mine, EntitySwingSource.None]);

const lastPosition = new Map();
const hornReadyAt = new Map();

const isCar = (entity) => entity?.isValid && entity.typeId.startsWith(`${NS}:`);

function carDrivenBy(player) {
    const car = player.getComponent("minecraft:riding")?.entityRidingOn;
    if (!isCar(car)) return undefined;
    return car.getComponent("minecraft:rideable")?.getRiders()[0]?.id === player.id ? car : undefined;
}

const isCreative = (player) => player.getGameMode() === "Creative";

function savedIndex(player, key, length) {
    const value = player.getDynamicProperty(`${NS}:${key}`);
    return typeof value === "number" && value >= 0 && value < length ? value : 0;
}

function honk(car) {
    const horn = HORNS[Number(car.getProperty(`${NS}:horn`))] ?? HORNS[0];
    if ((hornReadyAt.get(car.id) ?? 0) > system.currentTick) return;
    hornReadyAt.set(car.id, system.currentTick + horn.ticks);
    car.dimension.playSound(`${NS}:horn.${horn.id}`, car.location, { volume: 1 });
}

function placeCar(player, block, face, itemId) {
    if (!player.isValid || !block.isValid) return;
    const offset = { Up: [0, 1, 0], Down: [0, -2, 0], North: [0, 0, -1], South: [0, 0, 1], West: [-1, 0, 0], East: [1, 0, 0] }[face];
    const equipment = player.getComponent("minecraft:equippable");
    // The item may have changed since the click, never place a car without paying for it.
    if (!offset || equipment?.getEquipment("Mainhand")?.typeId !== itemId) return;

    const location = { x: block.x + 0.5 + offset[0], y: block.y + offset[1], z: block.z + 0.5 + offset[2] };
    const target = player.dimension.getBlock(location);
    if (!target || !(target.isAir || target.isLiquid || target.typeId.includes("grass") || target.typeId.includes("snow_layer"))) {
        player.onScreenDisplay.setActionBar({ translate: `${NS}.message.no_space` });
        return;
    }
    const car = player.dimension.spawnEntity(itemId.replace(/_item$/, ""), location);
    car.setRotation({ x: 0, y: player.getRotation().y });
    car.setProperty(`${NS}:color`, savedIndex(player, "color", COLORS.length));
    car.setProperty(`${NS}:horn`, savedIndex(player, "horn", HORNS.length));
    if (!isCreative(player)) equipment.setEquipment("Mainhand", undefined);
}

async function openMenu(player, car) {
    const form = new ActionFormData()
        .title({ translate: `${NS}.menu.title` })
        .button({ translate: `${NS}.menu.color` }, `textures/cyberente/cars/ui/red`)
        .button({ translate: `${NS}.menu.horn` })
        .button({ translate: `${NS}.menu.pickup` });
    const { selection } = await form.show(player);
    if (!isUsable(player, car)) return;
    if (selection === 0) await chooseColor(player, car);
    else if (selection === 1) await chooseHorn(player, car);
    else if (selection === 2) pickUp(player, car);
}

// Forms stay open for any time: the car can be gone or far away when the answer arrives.
function isUsable(player, car) {
    if (!player.isValid || !isCar(car) || player.dimension.id !== car.dimension.id) return false;
    const a = player.location;
    const b = car.location;
    return Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z) <= 10;
}

async function chooseColor(player, car) {
    const form = new ActionFormData().title({ translate: `${NS}.menu.color` });
    for (const color of COLORS) form.button({ translate: `${NS}.color.${color}` }, `textures/cyberente/cars/ui/${color}`);
    const { selection } = await form.show(player);
    if (selection === undefined || !isUsable(player, car)) return;
    car.setProperty(`${NS}:color`, selection);
    player.setDynamicProperty(`${NS}:color`, selection);
}

async function chooseHorn(player, car) {
    const form = new ActionFormData().title({ translate: `${NS}.menu.horn` });
    for (const horn of HORNS) form.button({ translate: `${NS}.horn.${horn.id}` });
    const { selection } = await form.show(player);
    if (selection === undefined || !isUsable(player, car)) return;
    car.setProperty(`${NS}:horn`, selection);
    player.setDynamicProperty(`${NS}:horn`, selection);
    honk(car);
}

function pickUp(player, car) {
    if (car.getComponent("minecraft:rideable")?.getRiders().length) {
        player.onScreenDisplay.setActionBar({ translate: `${NS}.message.occupied` });
        return;
    }
    const item = new ItemStack(`${car.typeId}_item`, 1);
    car.remove();
    const rest = player.getComponent("minecraft:inventory")?.container?.addItem(item);
    if (rest) player.dimension.spawnItem(rest, player.location);
}

system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
    itemComponentRegistry.registerCustomComponent(`${NS}:place`, {
        onUseOn({ source, block, blockFace, itemStack }) {
            if (source.typeId !== "minecraft:player") return;
            const itemId = itemStack.typeId;
            system.run(() => placeCar(source, block, blockFace, itemId));
        },
    });
});

world.beforeEvents.playerInteractWithEntity.subscribe((event) => {
    const { player, target } = event;
    if (!player.isSneaking || !isCar(target)) return;
    event.cancel = true;
    system.run(() => openMenu(player, target).catch((error) => console.warn(`[${NS}] menu failed: ${error}`)));
});

// The horn is on "attack". Jump does not work: it also makes the player leave the car.
world.afterEvents.playerSwingStart.subscribe(({ player, swingSource }) => {
    if (!HORN_SWINGS.has(swingSource)) return;
    const car = carDrivenBy(player);
    if (car) honk(car);
});

world.afterEvents.playerLeave.subscribe(({ playerId }) => lastPosition.delete(playerId));
world.afterEvents.entityRemove.subscribe(({ removedEntityId }) => hornReadyAt.delete(removedEntityId));

// Speedometer: measured from the travelled distance, 1 block = 1 m.
const INTERVAL = 5;
system.runInterval(() => {
    for (const player of world.getAllPlayers()) {
        const car = carDrivenBy(player);
        if (!car) {
            lastPosition.delete(player.id);
            continue;
        }
        const { x, z } = car.location;
        const last = lastPosition.get(player.id);
        lastPosition.set(player.id, { x, z });
        if (!last) continue;
        const kmh = Math.round((Math.hypot(x - last.x, z - last.z) / INTERVAL) * 20 * 3.6);
        player.onScreenDisplay.setActionBar(`${kmh} km/h`);
    }
}, INTERVAL);
