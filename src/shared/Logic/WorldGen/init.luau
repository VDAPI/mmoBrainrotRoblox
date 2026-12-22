--!strict
-- Registry of the region generators (S45): `WorldGen.get(mapId)` returns the generator of a shaped map
-- ({ all, trees, life, sketch, nodes, counts }) or nil. The Whispering Meadows wrap Logic/MeadowsGen (their Builds
-- are unchanged), Duskwood registers Logic/DuskwoodGen; S46/S47 add their regions here, S48 the caves on the cave
-- engine (Logic/CaveDress). Read by the server layout
-- (World/RegionLayout), the client (TownDetailController, WorldLifeController, DecorController), the tools and the
-- wiki. (Logic/WorldGen/Kit and Flora do not require this module.)

local AshenGen = require("./AshenGen")
local AshenPatrol = require("./AshenPatrol")
local CaveDress = require("./CaveDress")
local CoastGen = require("./CoastGen")
local DuskwoodGen = require("./DuskwoodGen")
local FrostpeakGen = require("./FrostpeakGen")
local MeadowsGen = require("./MeadowsGen")

local WorldGen = {}

export type Build = {
	name: string,
	bp: any,
	at: { x: number, y: number, z: number, rot: number },
	tag: string,
	frames: string?, -- W28: the portal it frames (Logic/WorldGen/Kit)
}
export type Life = { kind: string, x: number, y: number, z: number, r: number? }
export type TreeInfo = { x: number, z: number, kind: string }
export type NodePlacement = { kind: string, x: number, z: number }
export type Counts = { shell: number, detail: number, fine: number, builds: number, lights: number }

export type Generator = {
	all: () -> { Build },
	trees: () -> { TreeInfo },
	life: () -> { Life },
	sketch: () -> { { [string]: any } },
	nodes: () -> { NodePlacement },
	counts: () -> Counts,
	radius: (build: Build) -> number,
	-- 2026-12-17: the homes and patrol loops of the region's packs (Logic/AshenPatrol; nil = the region plans none)
	packPlan: (() -> AshenPatrol.Plan)?,
}

local REGISTRY: { [string]: Generator } = {
	meadows = MeadowsGen :: any,
	duskwood = DuskwoodGen :: any,
	ashen = AshenGen :: any, -- S46
	frostpeak = FrostpeakGen :: any, -- S47
	coast = CoastGen :: any, -- Wybrzeże Mgieł (PLAN §2 v3)
}
-- S48: every cave and boss chamber on the cave engine (Data/CaveShapes) through Logic/CaveDress
for _, mapId in CaveDress.maps() do
	REGISTRY[mapId] = CaveDress.generator(mapId)
end

-- Generator of a map (nil for maps without one).
function WorldGen.get(mapId: string): Generator?
	return REGISTRY[mapId]
end

-- Map ids with a generator, sorted.
function WorldGen.maps(): { string }
	local ids = {}
	for id in REGISTRY do
		table.insert(ids, id)
	end
	table.sort(ids)
	return ids
end

return WorldGen
