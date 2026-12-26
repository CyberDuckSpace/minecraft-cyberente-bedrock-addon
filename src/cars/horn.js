import { system, world } from "@minecraft/server";
import { NS, onDriverAttack } from "./car.js";
import { hornOf } from "./settings.js";

export class Horn {
    // Car id -> tick when its last sound is over, so horns do not overlap.
    #readyAt = new Map();

    register() {
        onDriverAttack((_, car) => this.honk(car));
        world.afterEvents.entityRemove.subscribe(({ removedEntityId }) => this.#readyAt.delete(removedEntityId));
    }

    honk(car) {
        if ((this.#readyAt.get(car.id) ?? 0) > system.currentTick) return;
        const { id, ticks } = hornOf(car);
        this.#readyAt.set(car.id, system.currentTick + ticks);
        car.dimension.playSound(`${NS}:horn.${id}`, car.location, { volume: 1 });
    }
}
