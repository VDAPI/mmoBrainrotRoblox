--!strict
-- The data of every land of the open world (Data/Lands/<id>: shape, areas, sites) by its id: the one list of them
-- (Logic/LandTerrain builds the ground from it, Data/Areas gives the lands' hunting grounds to the map they belong to).
-- A new land: its record in Data/Lands, its file here (tests/landgrounds.spec holds the two together).

local AreaTypes = require("./Areas/Types")

-- 2026-12-25: a point the client brings to life (Controllers/WorldLifeController kinds): land-relative x and z, `up` studs
-- over the ground, its radius. The client never builds a land's Builds, so these come as data (Logic/LandLife).
export type LifePoint = { kind: string, x: number, z: number, up: number, r: number? }

export type Def = {
	shape: any,
	areas: AreaTypes.MapAreas,
	sites: { [string]: AreaTypes.Site }?,
	life: { LifePoint }?,
	nodes: { { kind: string, area: string, count: number } }?, -- herbs and ores of its grounds (Logic/LandNodes)
}

local LandDefs: { [string]: Def } = {
	millvale = require("./Lands/millvale") :: any,
	sheepdowns = require("./Lands/sheepdowns") :: any,
	foothills = require("./Lands/foothills") :: any,
	banditlands = require("./Lands/banditlands") :: any,
	oldwood = require("./Lands/oldwood") :: any,
	emberlands = require("./Lands/emberlands") :: any,
	rimewilds = require("./Lands/rimewilds") :: any,
}

return table.freeze(LandDefs)
