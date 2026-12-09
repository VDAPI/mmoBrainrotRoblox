--!strict
-- Owner 2026-12-08 (POPRAWKI1 #1): Logic/LootShapes' pouch and chest (closed, ajar, open) as JSON, for
-- tools/loot/preview_parts.py (renders the Part version in Blender) and tools/loot/build_loot.py (the Blender models
-- take the same sizes).
--   lune run tools/loot/dump_shapes.luau > <file>.json

local serde = require("@lune/serde")

local LootLook = require("../../src/shared/Logic/LootLook")
local LootShapes = require("../../src/shared/Logic/LootShapes")

print(serde.encode("json", {
	palette = LootShapes.PALETTE,
	meshMaterial = LootShapes.MESH_MATERIAL,
	accent = LootShapes.ACCENT,
	hinge = LootShapes.HINGE,
	pouchHeight = LootShapes.POUCH_HEIGHT,
	chestHeight = LootShapes.CHEST_HEIGHT,
	lid = LootLook.LID,
	pouch = LootShapes.pouch(),
	chest = {
		closed = LootShapes.chest(0),
		ajar = LootShapes.chest(LootLook.LID.ajar),
		open = LootShapes.chest(LootLook.LID.open),
	},
}, false))
