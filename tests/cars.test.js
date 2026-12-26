import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";

// Runs the built script with a small fake of the Minecraft API.
const listeners = {};
const signals = new Proxy({}, { get: (_, name) => ({ subscribe: (callback) => (listeners[name] = callback) }) });
globalThis.fakeMinecraft = {
    EntitySwingSource: { Attack: "Attack", Mine: "Mine", None: "None", Build: "Build", DropItem: "DropItem" },
    ItemStack: class {
        constructor(typeId) {
            this.typeId = typeId;
        }
    },
    system: { currentTick: 0, beforeEvents: signals, runInterval() {}, run: (callback) => callback() },
    world: { beforeEvents: signals, afterEvents: signals, getAllPlayers: () => [] },
};
const FAKES = {
    "@minecraft/server": "export const { EntitySwingSource, ItemStack, system, world } = globalThis.fakeMinecraft;",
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
    const player = { id: "driver" };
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
    assert.ok(existsSync(new URL("../CyberEnte.mcaddon", PACKS)));
});
