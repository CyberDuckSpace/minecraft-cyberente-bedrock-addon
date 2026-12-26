import { system } from "@minecraft/server";
import { NS } from "./car.js";
import { applyLastChoices } from "./settings.js";

// Where the car goes, seen from the clicked side of the block. Below a block it needs two blocks of space.
const OFFSETS = {
    Up: [0, 1, 0],
    Down: [0, -2, 0],
    North: [0, 0, -1],
    South: [0, 0, 1],
    West: [-1, 0, 0],
    East: [1, 0, 0],
};

/** Using a car item on a block places the car. */
export function registerPlacement() {
    system.beforeEvents.startup.subscribe(({ itemComponentRegistry }) => {
        itemComponentRegistry.registerCustomComponent(`${NS}:place`, {
            onUseOn({ source, block, blockFace, itemStack }) {
                if (source.typeId !== "minecraft:player") return;
                const itemId = itemStack.typeId;
                system.run(() => placeCar(source, block, blockFace, itemId));
            },
        });
    });
}

function placeCar(player, block, face, itemId) {
    if (!player.isValid || !block.isValid) return;
    const offset = OFFSETS[face];
    const equipment = player.getComponent("minecraft:equippable");
    // The item may have changed since the click, never place a car without paying for it.
    if (!offset || equipment?.getEquipment("Mainhand")?.typeId !== itemId) return;

    const location = { x: block.x + 0.5 + offset[0], y: block.y + offset[1], z: block.z + 0.5 + offset[2] };
    if (!isFree(player.dimension.getBlock(location))) {
        player.onScreenDisplay.setActionBar({ translate: `${NS}.message.no_space` });
        return;
    }
    const car = player.dimension.spawnEntity(itemId.replace(/_item$/, ""), location);
    car.setRotation({ x: 0, y: player.getRotation().y });
    applyLastChoices(player, car);
    if (player.getGameMode() !== "Creative") equipment.setEquipment("Mainhand", undefined);
}

function isFree(block) {
    if (!block) return false;
    return block.isAir || block.isLiquid || block.typeId.includes("grass") || block.typeId.includes("snow_layer");
}
