import { EntityDamageCause, system, world } from "@minecraft/server";
import { carDrivenBy, NS, onDriverAttack } from "./car.js";
import { BITE_DELAY_TICKS, RAM_CARS } from "./generated.js";

// Distances in blocks, from the middle of the car. 2 damage = 1 heart. The same values as in the Java add-on.
const STRIKE = { distance: 2.5, radius: 2, knockback: 1.5, damage: 10 };
const IMPACT = { distance: 1.5, radius: 1.6, knockback: 1 };
const STRIKE_COOLDOWN_TICKS = 20;
const MIN_IMPACT_SPEED = 0.2; // blocks per tick
const FULL_SPEED = 0.75;
const DAMAGE_AT_FULL_SPEED = 24; // enough for a zombie
const KNOCKBACK_UP = 0.4;
const MOUTH = { distance: 2.9, height: 0.5 };
const SPARKS = "minecraft:critical_hit_emitter";
const TARGETS = { families: ["mob"], excludeFamilies: ["player", "inanimate", "villager", "wandering_trader"] };

/** The weapon of the battle car: hits mobs while driving, and bites when the driver attacks. */
export class Ram {
    // Car id -> tick when the ram can strike again.
    #readyAt = new Map();
    // Car id -> location in the last tick.
    #lastLocation = new Map();

    register() {
        onDriverAttack((driver, car) => {
            if (hasRam(car)) this.#strike(driver, car);
        });
        system.runInterval(() => {
            for (const player of world.getAllPlayers()) this.#hitWhileDriving(player);
        });
        world.afterEvents.entityRemove.subscribe(({ removedEntityId }) => {
            this.#readyAt.delete(removedEntityId);
            this.#lastLocation.delete(removedEntityId);
        });
    }

    #strike(driver, car) {
        if ((this.#readyAt.get(car.id) ?? 0) > system.currentTick) return;
        this.#readyAt.set(car.id, system.currentTick + STRIKE_COOLDOWN_TICKS);
        car.playAnimation(`animation.${NS}.strike`);
        car.dimension.playSound("tile.piston.out", car.location);
        // The mouth opens first, mobs get hurt when it snaps shut.
        system.runTimeout(() => bite(driver, car), BITE_DELAY_TICKS);
    }

    #hitWhileDriving(player) {
        const car = carDrivenBy(player);
        if (!car || !hasRam(car)) return;
        const { x, z } = car.location;
        const last = this.#lastLocation.get(car.id);
        this.#lastLocation.set(car.id, { x, z });
        if (!last) return;
        const forward = forwardOf(car);
        const speed = (x - last.x) * forward.x + (z - last.z) * forward.z;
        if (speed < MIN_IMPACT_SPEED) return;
        hit(player, car, IMPACT, Math.min(speed / FULL_SPEED, 1) * DAMAGE_AT_FULL_SPEED);
    }
}

const hasRam = (car) => RAM_CARS.includes(car.typeId);

function forwardOf(car) {
    const yaw = (car.getRotation().y * Math.PI) / 180;
    return { x: -Math.sin(yaw), z: Math.cos(yaw) };
}

function inFrontOf(car, distance) {
    const forward = forwardOf(car);
    const { x, y, z } = car.location;
    return { x: x + forward.x * distance, y, z: z + forward.z * distance };
}

function bite(driver, car) {
    if (!driver.isValid || !car.isValid) return;
    const mouth = inFrontOf(car, MOUTH.distance);
    car.dimension.playSound("mob.evocation_fangs.attack", car.location);
    car.dimension.spawnParticle(SPARKS, { ...mouth, y: mouth.y + MOUTH.height });
    hit(driver, car, STRIKE, STRIKE.damage);
}

function hit(driver, car, { distance, radius, knockback }, damage) {
    const forward = forwardOf(car);
    const location = inFrontOf(car, distance);
    for (const mob of car.dimension.getEntities({ ...TARGETS, location, maxDistance: radius })) {
        if (isPet(mob)) continue;
        // False while the mob is still protected from the last hit.
        const isHurt = mob.applyDamage(damage, { cause: EntityDamageCause.entityAttack, damagingEntity: driver });
        if (isHurt && mob.isValid) {
            mob.applyKnockback({ x: forward.x * knockback, z: forward.z * knockback }, KNOCKBACK_UP);
        }
    }
}

const isPet = (mob) => mob.getComponent("minecraft:is_tamed") !== undefined;
