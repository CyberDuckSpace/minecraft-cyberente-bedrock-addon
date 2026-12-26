import { EntitySwingSource, system, world } from "@minecraft/server";
import { carDrivenBy, NS } from "./car.js";
import { hornOf } from "./settings.js";

// Hitting something, a block or nothing at all. Using, building or dropping items must not honk.
const HORN_SWINGS = new Set([EntitySwingSource.Attack, EntitySwingSource.Mine, EntitySwingSource.None]);

export class Horn {
    // Car id -> tick when its last sound is over, so horns do not overlap.
    #readyAt = new Map();

    /** The horn is on "attack". Jump does not work: it also makes the player leave the car. */
    register() {
        world.afterEvents.playerSwingStart.subscribe(({ player, swingSource }) => {
            if (!HORN_SWINGS.has(swingSource)) return;
            const car = carDrivenBy(player);
            if (car) this.honk(car);
        });
        world.afterEvents.entityRemove.subscribe(({ removedEntityId }) => this.#readyAt.delete(removedEntityId));
    }

    honk(car) {
        if ((this.#readyAt.get(car.id) ?? 0) > system.currentTick) return;
        const { id, ticks } = hornOf(car);
        this.#readyAt.set(car.id, system.currentTick + ticks);
        car.dimension.playSound(`${NS}:horn.${id}`, car.location, { volume: 1 });
    }
}
