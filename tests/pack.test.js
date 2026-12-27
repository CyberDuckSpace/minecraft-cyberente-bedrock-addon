import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), "utf8");

test("the pack ids never change, or an update counts as another add-on", () => {
    const ids = { BP: "b9d486bf-2c47-5773-8293-1938cdfd75b8", RP: "c8994bd5-5b4d-5c2a-b5d1-5a42420b3440" };
    for (const [pack, id] of Object.entries(ids)) {
        assert.equal(JSON.parse(read(`build/packs/CyberEnte_${pack}/manifest.json`)).header.uuid, id, pack);
    }
});
