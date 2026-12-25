--!strict
-- The data of every land of the open world (Data/Lands/<id>: shape, areas, sites) by its id: the one list of them
-- (Logic/LandTerrain builds the ground from it, Data/Areas gives the lands' hunting grounds to the map they belong to).
-- A new land: its record in Data/Lands, its file here (tests/landgrounds.spec holds the two together).

local AreaTypes = require("./Areas/Types")

export type Def = { shape: any, areas: AreaTypes.MapAreas, sites: { [string]: AreaTypes.Site }? }

local LandDefs: { [string]: Def } = {
	millvale = require("./Lands/millvale") :: any,
	sheepdowns = require("./Lands/sheepdowns") :: any,
	foothills = require("./Lands/foothills") :: any,
	banditlands = require("./Lands/banditlands") :: any,
}

return table.freeze(LandDefs)
