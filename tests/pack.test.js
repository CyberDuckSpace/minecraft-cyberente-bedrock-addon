import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), "utf8");

test("the pack description starts with the version", () => {
    const version = JSON.parse(read("package.json")).version.split("-")[0];
    for (const pack of ["BP", "RP"]) {
        for (const language of ["de_DE", "en_US"]) {
            const texts = read(`build/packs/CyberEnte_${pack}/texts/${language}.lang`);
            assert.ok(texts.includes(`pack.description=v${version} – `), `${pack} ${language}`);
            assert.ok(!texts.includes("{version}"), `${pack} ${language}`);
        }
    }
});
