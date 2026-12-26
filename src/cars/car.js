import { EntitySwingSource, world } from "@minecraft/server";

// Hitting something, a block or nothing at all. Using, building or dropping items does not count.
const ATTACKS = new Set([EntitySwingSource.Attack, EntitySwingSource.Mine, EntitySwingSource.None]);

/** Part of every id of the cars, the same as NS in scripts/cars.py. */
export const NS = "cyberente_cars";

export const isCar = (entity) => Boolean(entity?.isValid && entity.typeId.startsWith(`${NS}:`));

const ridersOf = (car) => car.getComponent("minecraft:rideable")?.getRiders() ?? [];

export const isOccupied = (car) => ridersOf(car).length > 0;

/** The car this player is driving. Passengers get undefined. */
export function carDrivenBy(player) {
    const car = player.getComponent("minecraft:riding")?.entityRidingOn;
    return isCar(car) && ridersOf(car)[0]?.id === player.id ? car : undefined;
}

/**
 * Calls back with driver and car when a driver attacks. Jump cannot be used as a button: it also makes the player leave
 * the car.
 */
export function onDriverAttack(callback) {
    world.afterEvents.playerSwingStart.subscribe(({ player, swingSource }) => {
        if (!ATTACKS.has(swingSource)) return;
        const car = carDrivenBy(player);
        if (car) callback(player, car);
    });
}
