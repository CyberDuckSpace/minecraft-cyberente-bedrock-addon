import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";

// Runs the built script with a small fake of the Minecraft API.
const listeners = {};
const signals = new Proxy({}, { get: (_, name) => ({ subscribe: (callback) => (listeners[name] = callback) }) });
globalThis.fakeMinecraft = {
    EntitySwingSource: { Attack: "Attack", Mine: "Mine", None: "None", Build: "Build", DropItem: "DropItem" },
    ItemStack: class {},
    system: { currentTick: 0, beforeEvents: signals, runInterval() {}, run: (callback) => callback() },
    world: { beforeEvents: signals, afterEvents: signals, getAllPlayers: () => [] },
};
const FAKES = {
    "@minecraft/server": "export const { EntitySwingSource, ItemStack, system, world } = globalThis.fakeMinecraft;",
    "@minecraft/server-ui": "export class ActionFormData {}",
};
registerHooks({
    resolve: (name, context, next) =>
        FAKES[name] ? { url: `data:text/javascript,${encodeURIComponent(FAKES[name])}`, shortCircuit: true } : next(name, context),
});
const PACKS = new URL("../build/packs/", import.meta.url);
await import(new URL("CyberEnteCars_BP/scripts/main.js", PACKS));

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

test("both packs have the version of package.json", () => {
    const { version } = JSON.parse(readFileSync(new URL("../package.json", import.meta.url)));
    for (const pack of ["CyberEnteCars_BP", "CyberEnteCars_RP"]) {
        const manifest = JSON.parse(readFileSync(new URL(`${pack}/manifest.json`, PACKS)));
        assert.equal(manifest.header.version.join("."), version.split("-")[0]);
        for (const { uuid, version: needed } of manifest.dependencies) if (uuid) assert.deepEqual(needed, manifest.header.version);
    }
    assert.ok(existsSync(new URL("../CyberEnteCars.mcaddon", PACKS)));
});
