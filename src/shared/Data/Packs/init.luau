--!strict
-- Packs and patrols per region map (open world, Logic/FrostPacks): read by Data/Spawns. One module per map; a map
-- without one has no packs.

local Types = require("@self/Types")

local byMap: { [string]: Types.RegionPacks } = {
	frostpeak = require("@self/frostpeak"),
}

return table.freeze({
	byMap = byMap,
})
