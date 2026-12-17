--!strict
-- Packs and patrols per region map (open world prototype, Logic/FrostPacks): read by Data/Spawns only while
-- Data/WorldLayout.proto is on. One module per map; a map without one has no packs.

local Types = require("@self/Types")

local byMap: { [string]: Types.RegionPacks } = {
	frostpeak = require("@self/frostpeak"),
}

return table.freeze({
	byMap = byMap,
})
