import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";

// Checks what only the client of Minecraft runs: models, Molang and what they refer to.
const PACK = new URL("../build/packs/CyberEnte_RP/", import.meta.url);
const read = (path) => JSON.parse(readFileSync(new URL(path, PACK)));
const NS = "cyberente_cars";
const CARS = ["battle", "classic", "compact", "rover", "sedan", "sports", "van"];
const descriptionOf = (car) => read(`entity/${car}.entity.json`)["minecraft:client_entity"].description;
const modelOf = (file) => read(`models/entity/${NS}.${file}.geo.json`)["minecraft:geometry"][0];
const cubesOf = (model) => model.bones.flatMap(({ cubes = [] }) => cubes);

const radians = (degrees) => (degrees * Math.PI) / 180;
const MATH = {
    sin: (x) => Math.sin(radians(x)),
    cos: (x) => Math.cos(radians(x)),
    clamp: (x, low, high) => Math.min(Math.max(x, low), high),
    min: Math.min,
    mod: (x, y) => x % y,
    min_angle: (x) => ((((x + 180) % 360) + 360) % 360) - 180,
};

/** A car that looks to +Z (yaw 0) in the client. These expressions are valid JavaScript, too. */
function simulate(car, { time = 0.5, driver = true, dark = false } = {}) {
    const { scripts } = descriptionOf(car);
    const v = {};
    const q = { time_of_day: time, has_player_rider: driver, property: () => dark, delta_time: 0.02, body_y_rotation: 0, ground_speed: 0 };
    const run = (lines) => new Function("v", "q", "math", lines.join("\n"))(v, q, MATH);
    run(scripts.initialize);
    return {
        v,
        drive(seconds, { speed = () => 0, turn = 0 } = {}) {
            for (let passed = 0; passed < seconds; passed += q.delta_time) {
                q.ground_speed = Math.abs(speed(passed));
                q.position_delta = (axis) => (axis === 2 ? speed(passed) * 0.05 : 0);
                q.body_y_rotation += turn * q.delta_time;
                run(scripts.pre_animation);
            }
            return v;
        },
    };
}

test("the headlights are on in the dark, but only with a driver", () => {
    for (const [setting, isOn] of [
        [{ time: 0 }, true],
        [{ time: 0.8 }, true],
        [{ time: 0.5 }, false],
        [{ time: 0.5, dark: true }, true],
        [{ time: 0, driver: false }, false],
        [{ time: 0.5, dark: true, driver: false }, false],
    ]) {
        const { headlights, rear } = simulate("classic", setting).drive(1);
        assert.deepEqual([headlights, rear], isOn ? [1, 0.45] : [0, 0], JSON.stringify(setting));
    }
});

test("the rear lights shine brighter while the car brakes, by day too", () => {
    const car = simulate("sedan");
    assert.equal(car.drive(1, { speed: (t) => 15 * t }).rear, 0, "gets faster");
    assert.ok(car.v.gain > 0.5, "more clouds from the exhaust");
    assert.equal(car.drive(3, { speed: () => 15 }).rear, 0, "drives");
    assert.equal(car.drive(0.4, { speed: (t) => 15 - 30 * t }).rear, 1, "brakes");
    assert.equal(car.drive(3).rear, 0, "stands");
});

test("the wheel turns to the right in a right turn, and the other way when driving backwards", () => {
    assert.ok(simulate("van").drive(1, { speed: () => 8, turn: 90 }).steering > 20);
    assert.ok(simulate("van").drive(1, { speed: () => 8, turn: -90 }).steering < -20);
    assert.ok(simulate("van").drive(1, { speed: () => -8, turn: 90 }).steering < -20);
    const { bones } = read(`animations/${NS}.animation.json`).animations[`animation.${NS}.steering`];
    assert.equal(bones.car_steering_wheel.rotation[2], "-v.steering * 4", "clockwise for the driver");
});

test("everything a car refers to exists", () => {
    const { render_controllers: controllers } = read(`render_controllers/${NS}.render_controllers.json`);
    const animations = {
        ...read(`animations/${NS}.animation.json`).animations,
        ...read(`animation_controllers/${NS}.animation_controllers.json`).animation_controllers,
    };
    for (const car of CARS) {
        const description = descriptionOf(car);
        for (const texture of Object.values(description.textures)) assert.ok(existsSync(new URL(`${texture}.png`, PACK)), texture);
        for (const [kind, id] of Object.entries(description.geometry)) {
            assert.equal(modelOf(kind === "default" ? car : `${car}.${kind}`).description.identifier, id);
        }
        for (const entry of description.render_controllers) {
            const [id] = typeof entry === "string" ? [entry] : Object.keys(entry);
            assert.ok(controllers[id], id);
            assert.ok(description.geometry[controllers[id].geometry.replace("Geometry.", "")], id);
        }
        for (const id of Object.values(description.animations)) assert.ok(animations[id], id);
        for (const name of description.scripts.animate) assert.ok(description.animations[name], name);
        const names = new Set(modelOf(car).bones.map(({ name }) => name));
        for (const bone of ["car_steering_column", "car_steering_wheel"]) assert.ok(names.has(bone), `${car}: ${bone}`);
    }
});

test("two headlights with beams in front, two rear lights behind the car", () => {
    for (const car of CARS) {
        const body = modelOf(car).bones.find(({ name }) => name === "car_body").cubes;
        const front = Math.min(...body.map(({ origin }) => origin[2]));
        const back = Math.max(...body.map(({ origin, size }) => origin[2] + size[2]));
        const headlights = cubesOf(modelOf(`${car}.headlights`));
        const rear = cubesOf(modelOf(`${car}.rear`));
        // Lamp, shine and two pictures of the beam for each one, and the light on the road
        assert.equal(headlights.length, 2 * 4 + 1, car);
        assert.equal(rear.length, 2 * 2, car);
        for (const { origin, size } of headlights) assert.ok(origin[2] + size[2] < front + 2, car);
        for (const { origin } of rear) assert.ok(origin[2] > back - 2.5, car);
        for (const { origin } of [...headlights, ...rear]) assert.ok(origin[1] > -10, car);
    }
});

test("every car has clouds at its exhaust pipes, only the electric rover has none", () => {
    const { animation_controllers: controllers } = read(`animation_controllers/${NS}.animation_controllers.json`);
    for (const car of CARS) {
        const { locators = {} } = modelOf(car).bones.find(({ name }) => name === "car_body");
        const { animations, particle_effects: effects } = descriptionOf(car);
        assert.equal(Boolean(animations.exhaust), car !== "rover");
        assert.equal(Object.keys(locators).length > 0, car !== "rover");
        if (car === "rover") continue;
        assert.equal(effects.exhaust, `${NS}:exhaust`);
        const { states, initial_state: first } = controllers[animations.exhaust];
        assert.equal(states[first].particle_effects, undefined);
        for (const state of ["idle", "driving", "faster"]) {
            assert.deepEqual(states[state].particle_effects.map(({ locator }) => locator), Object.keys(locators));
        }
    }
    assert.deepEqual(readdirSync(new URL("particles/", PACK)), [`${NS}.exhaust.particle.json`]);
});
