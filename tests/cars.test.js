import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";

// Runs the built script with a small fake of the Minecraft API.
const listeners = {};
const intervals = [];
let timeouts = [];
let players = [];
// An event can have several listeners, like the horn and the ram.
function subscribe(name, callback) {
    const earlier = listeners[name];
    listeners[name] = (event) => {
        earlier?.(event);
        callback(event);
    };
}
const signals = new Proxy({}, { get: (_, name) => ({ subscribe: (callback) => subscribe(name, callback) }) });
globalThis.fakeMinecraft = {
    EntityDamageCause: { entityAttack: "entityAttack" },
    EntitySwingSource: { Attack: "Attack", Mine: "Mine", None: "None", Build: "Build", DropItem: "DropItem" },
    ItemStack: class {
        constructor(typeId) {
            this.typeId = typeId;
        }
    },
    system: { currentTick: 0, beforeEvents: signals, runInterval: (callback, ticks) => intervals.push({ callback, ticks }), runTimeout: (callback, ticks) => timeouts.push({ callback, ticks }), run: (callback) => callback() },
    world: { beforeEvents: signals, afterEvents: signals, getAllPlayers: () => players },
};
const FAKES = {
    "@minecraft/server": "export const { EntityDamageCause, EntitySwingSource, ItemStack, system, world } = globalThis.fakeMinecraft;",
    "@minecraft/server-ui": `export class ActionFormData {
        title() { return this; }
        button() { return this; }
        show() { return Promise.resolve({ selection: globalThis.selections.shift() }); }
    }`,
};
registerHooks({
    resolve: (name, context, next) =>
        FAKES[name] ? { url: `data:text/javascript,${encodeURIComponent(FAKES[name])}`, shortCircuit: true } : next(name, context),
});
const PACKS = new URL("../build/packs/", import.meta.url);
await import(new URL("CyberEnte_BP/scripts/main.js", PACKS));

function sitInCar(seat = 0) {
    const sounds = [];
    const player = { id: "driver", isValid: true };
    const riders = [{ id: "someone" }, { id: "someone else" }];
    riders[seat] = player;
    const car = {
        id: `car-${Math.random()}`,
        isValid: true,
        typeId: "cyberente_cars:sports",
        location: { x: 0, y: 0, z: 0 },
        getProperty: () => 2,
        getComponent: () => ({ getRiders: () => riders }),
        dimension: { playSound: (id) => sounds.push(id) },
    };
    player.getComponent = () => ({ entityRidingOn: car });
    return { player, sounds };
}

test("attacking honks the chosen horn, but not again while it still sounds", () => {
    const { player, sounds } = sitInCar();
    listeners.playerSwingStart({ player, swingSource: "Attack" });
    listeners.playerSwingStart({ player, swingSource: "Attack" });
    assert.deepEqual(sounds, ["cyberente_cars:horn.siren"]);
});

test("building and dropping items does not honk", () => {
    const { player, sounds } = sitInCar();
    for (const swingSource of ["Build", "DropItem"]) listeners.playerSwingStart({ player, swingSource });
    assert.deepEqual(sounds, []);
});

test("passengers cannot honk", () => {
    const { player, sounds } = sitInCar(1);
    listeners.playerSwingStart({ player, swingSource: "Attack" });
    assert.deepEqual(sounds, []);
});

function battleCar(mobs = []) {
    const { player } = sitInCar();
    const car = player.getComponent().entityRidingOn;
    const queries = [];
    const animations = [];
    const particles = [];
    timeouts = [];
    Object.assign(car, {
        typeId: "cyberente_cars:battle",
        getRotation: () => ({ y: 0 }),
        playAnimation: (name) => animations.push(name),
    });
    car.dimension.getEntities = (query) => (queries.push(query), mobs);
    car.dimension.spawnParticle = (id, location) => particles.push({ id, location });
    player.onScreenDisplay = { setActionBar() {} };
    const drive = (blocks) => {
        players = [player];
        for (const { callback, ticks } of intervals) if (!ticks) callback();
        car.location = { ...car.location, z: car.location.z + blocks };
        for (const { callback, ticks } of intervals) if (!ticks) callback();
        players = [];
    };
    const strike = () => listeners.playerSwingStart({ player, swingSource: "Attack" });
    const bite = () => timeouts.splice(0).forEach(({ callback }) => callback());
    return { player, car, queries, animations, particles, drive, strike, bite };
}

function mob({ tamed = false } = {}) {
    const hits = [];
    const pushes = [];
    return {
        hits,
        pushes,
        isValid: true,
        getComponent: (id) => (id === "minecraft:is_tamed" && tamed ? {} : undefined),
        applyDamage: (damage, { damagingEntity }) => (hits.push([damage, damagingEntity.id]), true),
        applyKnockback: (direction) => pushes.push(direction),
    };
}

test("the ram hurts mobs in front of the car and needs time to reload", () => {
    const zombie = mob();
    const { strike, bite, queries, animations, particles } = battleCar([zombie]);
    strike();
    strike();
    assert.deepEqual(zombie.hits, [], "the mouth opens first");
    assert.deepEqual(timeouts.map(({ ticks }) => ticks), [5]);
    bite();
    assert.deepEqual(particles.map(({ location }) => location), [{ x: 0, y: 0.5, z: 2.9 }]);
    assert.deepEqual(zombie.hits, [[10, "driver"]]);
    assert.ok(zombie.pushes[0].z > 0, "pushed forward");
    assert.equal(queries[0].location.z, 2.5);
    assert.deepEqual(animations, ["animation.cyberente_cars.strike"]);
    globalThis.fakeMinecraft.system.currentTick = 20;
    strike();
    bite();
    globalThis.fakeMinecraft.system.currentTick = 0;
    assert.equal(zombie.hits.length, 2);
});

test("a car that is gone does not bite", () => {
    const zombie = mob();
    const { car, strike, bite } = battleCar([zombie]);
    strike();
    car.isValid = false;
    bite();
    assert.deepEqual(zombie.hits, []);
});

test("every animated bone is in the model of the battle car", () => {
    const readPack = (path) => JSON.parse(readFileSync(new URL(`CyberEnte_RP/${path}`, PACKS)));
    const [{ bones }] = readPack("models/entity/cyberente_cars.battle.geo.json")["minecraft:geometry"];
    const names = new Set(bones.map(({ name }) => name));
    const { animations } = readPack("animations/cyberente_cars.animation.json");
    for (const animation of Object.values(animations)) for (const bone of Object.keys(animation.bones)) assert.ok(names.has(bone), bone);
});

test("driving fast into mobs hurts them, driving slowly or backwards does not", () => {
    const zombie = mob();
    for (const blocks of [0.1, -0.5]) battleCar([zombie]).drive(blocks);
    assert.deepEqual(zombie.hits, []);
    battleCar([zombie]).drive(0.75);
    battleCar([zombie]).drive(3);
    assert.deepEqual(zombie.hits, [[24, "driver"], [24, "driver"]]);
});

test("pets, villagers and players are safe", () => {
    const wolf = mob({ tamed: true });
    const { strike, bite, drive, queries } = battleCar([wolf]);
    strike();
    bite();
    drive(0.75);
    assert.deepEqual(wolf.hits, []);
    assert.equal(queries.length, 2);
    for (const { excludeFamilies } of queries) for (const family of ["player", "villager"]) assert.ok(excludeFamilies.includes(family));
});

test("other cars have no ram", () => {
    const zombie = mob();
    const { car, strike, bite, drive } = battleCar([zombie]);
    car.typeId = "cyberente_cars:sports";
    strike();
    bite();
    drive(0.75);
    assert.deepEqual(zombie.hits, []);
});

test("the script tells the client when it is dark around a driven car, and only when that changes", () => {
    const { player } = sitInCar();
    const car = player.getComponent().entityRidingOn;
    const changes = [];
    let brightness = 4;
    let dark = false;
    Object.assign(car, { getProperty: () => dark, setProperty: (name, value) => changes.push([name, (dark = value)]) });
    Object.assign(car.dimension, { heightRange: { min: -64, max: 320 }, getLightLevel: ({ y }) => (assert.equal(y, 1), brightness) });
    const [{ callback }] = intervals.filter(({ ticks }) => ticks === 10);
    players = [player];
    for (brightness of [4, 4, 9, 15, 15, 8, 7]) callback();
    car.location = { x: 0, y: 400, z: 0 };
    callback();
    players = [];
    assert.deepEqual(changes.map(([, value]) => value), [true, false, true]);
    assert.ok(changes.every(([name]) => name === "cyberente_cars:dark"));
});

test("the jump button is not used, it makes the player leave the car", () => {
    assert.equal(listeners.playerButtonInput, undefined);
});

const ORIGIN = { x: 0, y: 0, z: 0 };

function parkedCar(riders = []) {
    const properties = {};
    return {
        id: "parked",
        isValid: true,
        typeId: "cyberente_cars:sports",
        location: ORIGIN,
        properties,
        setRotation() {},
        getProperty: (name) => properties[name],
        setProperty: (name, value) => (properties[name] = value),
        getComponent: () => ({ getRiders: () => riders }),
        dimension: { id: "overworld", playSound() {} },
        remove() {
            this.isValid = false;
        },
    };
}

function pedestrian(saved = {}) {
    const items = [];
    const messages = [];
    const player = {
        id: "pedestrian",
        isValid: true,
        isSneaking: true,
        location: ORIGIN,
        dimension: { id: "overworld" },
        onScreenDisplay: { setActionBar: (message) => messages.push(message.translate) },
        getDynamicProperty: (name) => saved[name],
        setDynamicProperty: (name, value) => (saved[name] = value),
        getComponent: () => ({ container: { addItem: (item) => void items.push(item.typeId) } }),
    };
    return { player, saved, items, messages };
}

async function useMenu(player, target, ...selections) {
    globalThis.selections = selections;
    listeners.playerInteractWithEntity({ player, target });
    await new Promise((resolve) => setImmediate(resolve));
}

test("the menu paints the car and remembers the color for the next one", async () => {
    const { player, saved } = pedestrian();
    const car = parkedCar();
    await useMenu(player, car, 0, 4);
    assert.equal(car.properties["cyberente_cars:color"], 4);
    assert.equal(saved["cyberente_cars:color"], 4);
});

test("closing the menu changes nothing", async () => {
    const { player, items } = pedestrian();
    const car = parkedCar();
    await useMenu(player, car, undefined);
    assert.deepEqual([car.isValid, car.properties, items], [true, {}, []]);
});

test("only an empty car can be picked up", async () => {
    const { player, items, messages } = pedestrian();
    await useMenu(player, parkedCar([{ id: "driver" }]), 2);
    assert.deepEqual([items, messages], [[], ["cyberente_cars.message.occupied"]]);
    await useMenu(player, parkedCar(), 2);
    assert.deepEqual(items, ["cyberente_cars:sports_item"]);
});

test("placing a car uses up the item and keeps the last color", () => {
    let place;
    listeners.startup({ itemComponentRegistry: { registerCustomComponent: (_, component) => (place = component.onUseOn) } });
    const { player } = pedestrian({ "cyberente_cars:color": 3 });
    const car = parkedCar();
    let hand = { typeId: "cyberente_cars:sports_item" };
    let spawned;
    Object.assign(player, {
        typeId: "minecraft:player",
        getRotation: () => ({ y: 90 }),
        getGameMode: () => "Survival",
        getComponent: () => ({ getEquipment: () => hand, setEquipment: (_, item) => (hand = item) }),
        dimension: { getBlock: () => ({ isAir: true }), spawnEntity: (...args) => ((spawned = args), car) },
    });
    place({ source: player, block: { x: 5, y: 60, z: 5, isValid: true }, blockFace: "Up", itemStack: hand });
    assert.deepEqual(spawned, ["cyberente_cars:sports", { x: 5.5, y: 61, z: 5.5 }]);
    assert.deepEqual(car.properties, { "cyberente_cars:color": 3, "cyberente_cars:horn": 0 });
    assert.equal(hand, undefined);
});

test("both packs have the version of package.json", () => {
    const { version } = JSON.parse(readFileSync(new URL("../package.json", import.meta.url)));
    for (const pack of ["CyberEnte_BP", "CyberEnte_RP"]) {
        const manifest = JSON.parse(readFileSync(new URL(`${pack}/manifest.json`, PACKS)));
        assert.equal(manifest.header.version.join("."), version.split("-")[0]);
        for (const { uuid, version: needed } of manifest.dependencies) if (uuid) assert.deepEqual(needed, manifest.header.version);
    }
    assert.ok(existsSync(new URL(`../CyberEnte-bedrock-${version}-mc1.26.0.mcaddon`, PACKS)));
});
