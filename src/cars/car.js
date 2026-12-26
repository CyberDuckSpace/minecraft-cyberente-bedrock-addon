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
