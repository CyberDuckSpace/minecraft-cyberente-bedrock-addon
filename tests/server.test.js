import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

// The battle car for the CyberEnte server (scripts/server_car.py): what the plugin tells is all it knows.
const PACK = new URL("../build/server/", import.meta.url);
const NS = "cyberente_server";
const read = (path) => JSON.parse(readFileSync(new URL(path, PACK)));
const text = (path) => readFileSync(new URL(path, PACK), "utf8");
const description = read(`entity/${NS}.battle.entity.json`)["minecraft:client_entity"].description;
const PROPERTIES = ["bite", "braking", "color", "dark", "driven", "speed"];

const MATH = {
    sin: (x) => Math.sin((x * Math.PI) / 180),
    cos: (x) => Math.cos((x * Math.PI) / 180),
    clamp: (x, low, high) => Math.min(Math.max(x, low), high),
    abs: Math.abs,
    min: Math.min,
    mod: (x, y) => x % y,
    min_angle: (x) => ((((x + 180) % 360) + 360) % 360) - 180,
};

/** One second with these properties. */
function simulate(properties) {
    const v = {};
    const property = (name) => properties[name.replace(`${NS}:`, "")] ?? 0;
    // No other query may be asked: undefined would end up in the numbers
    const q = { property, delta_time: 0.02, body_y_rotation: 0 };
    const run = (lines) => new Function("v", "q", "math", lines.join("\n"))(v, q, MATH);
    run(description.scripts.initialize);
    for (let tick = 0; tick < 50; tick++) run(description.scripts.pre_animation);
    return v;
}

test("the client asks only for properties that the Geyser extension registers", () => {
    const files = [`entity/${NS}.battle.entity.json`, `animation_controllers/${NS}.battle.animation_controllers.json`,
        `render_controllers/${NS}.battle.render_controllers.json`];
    const all = files.map(text).join("");
    const asked = new Set([...all.matchAll(/q\.property\('cyberente_server:(\w+)'\)/g)].map((match) => match[1]));
    assert.deepEqual([...asked].sort(), PROPERTIES);
    assert.doesNotMatch(all, /cyberente_cars|has_player_rider|ground_speed|position_delta|time_of_day/);
});

test("lights and wheels follow the server", () => {
    const parked = simulate({ dark: true });
    assert.deepEqual([parked.headlights, parked.rear, parked.roll], [0, 0, 0]);
    const night = simulate({ dark: true, driven: true, speed: 4 });
    assert.deepEqual([night.headlights, night.rear], [1, 0.45]);
    assert.ok(night.roll !== 0 && night.direction === 1);
    assert.equal(simulate({ driven: true, braking: true, speed: 4 }).rear, 1);
    assert.equal(simulate({ driven: true, speed: -4 }).direction, -1);
});

test("everything the car refers to is there", () => {
    for (const picture of Object.values(description.textures)) assert.ok(existsSync(new URL(`${picture}.png`, PACK)), picture);
    const colors = read(`render_controllers/${NS}.battle.render_controllers.json`).render_controllers[`controller.render.${NS}`];
    assert.equal(colors.arrays.textures["Array.colors"].length, 16);
    const animations = {
        ...read(`animations/${NS}.battle.animation.json`).animations,
        ...read(`animation_controllers/${NS}.battle.animation_controllers.json`).animation_controllers,
    };
    for (const animation of Object.values(description.animations)) assert.ok(animations[animation], animation);
    const models = ["", ".headlights", ".rear"].map((kind) => read(`models/entity/${NS}.battle${kind}.geo.json`)["minecraft:geometry"][0]);
    assert.deepEqual(models.map((model) => model.description.identifier), Object.values(description.geometry));
    const bones = new Set(models[0].bones.map((bone) => bone.name));
    for (const { bones: moved } of Object.values(read(`animations/${NS}.battle.animation.json`).animations)) {
        for (const bone of Object.keys(moved)) assert.ok(bones.has(bone), bone);
    }
    assert.ok(existsSync(new URL(`particles/${NS}.exhaust.particle.json`, PACK)));
});

test("the driver sits in the middle of the model", () => {
    const bones = read(`models/entity/${NS}.battle.geo.json`)["minecraft:geometry"][0].bones;
    const [x, , z] = bones.find((bone) => bone.name === "car_steering_wheel").pivot;
    assert.ok(Math.abs(x) < 0.1 && z < -3 && z > -10, `${x} ${z}`);
});
