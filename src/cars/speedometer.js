import { system, world } from "@minecraft/server";
import { carDrivenBy } from "./car.js";

const INTERVAL_TICKS = 5;
const TICKS_PER_SECOND = 20;
const KMH_PER_BLOCK_PER_SECOND = 3.6; // 1 block = 1 m

/** Shows the driver the speed, measured from the travelled distance. */
export function registerSpeedometer() {
    const lastPosition = new Map();
    world.afterEvents.playerLeave.subscribe(({ playerId }) => lastPosition.delete(playerId));
    system.runInterval(() => {
        for (const player of world.getAllPlayers()) update(player, lastPosition);
    }, INTERVAL_TICKS);
}

function update(player, lastPosition) {
    const car = carDrivenBy(player);
    if (!car) {
        lastPosition.delete(player.id);
        return;
    }
    const { x, z } = car.location;
    const last = lastPosition.get(player.id);
    lastPosition.set(player.id, { x, z });
    if (!last) return;
    const blocksPerSecond = (Math.hypot(x - last.x, z - last.z) / INTERVAL_TICKS) * TICKS_PER_SECOND;
    player.onScreenDisplay.setActionBar(`${Math.round(blocksPerSecond * KMH_PER_BLOCK_PER_SECOND)} km/h`);
}
