--!strict
-- City building generator (S21): plan data in, Blueprints out. Pure and deterministic. See docs/miasto/MIASTO.md.

local Kit = require("../Data/Kit")
local Blueprint = require("@self/Blueprint")
local Fill = require("@self/Fill")
local Fillers = require("@self/Fillers")
local Furniture = require("@self/Furniture")
local Gardens = require("@self/Gardens")
local Graveyard = require("@self/Graveyard")
local Greens = require("@self/Greens")
local Floor = require("@self/Floor")
local HouseSigns = require("@self/HouseSigns")
local Houses = require("@self/Houses")
local Outside = require("@self/Outside")
local Palette = require("@self/Palette")
local Parts = require("@self/Parts")
local Props = require("@self/Props")
local Quays = require("@self/Quays")
local Shore = require("@self/Shore")
local CathedralGarden = require("@self/CathedralGarden")
local Doors = require("@self/Doors")
local Edges = require("@self/Edges")
local Slopes = require("@self/Slopes")
local Specials = require("@self/Specials")
local Structures = require("@self/Structures")

local TownGen = {}

TownGen.Blueprint = Blueprint
TownGen.Fill = Fill
TownGen.Fillers = Fillers
TownGen.Furniture = Furniture
TownGen.Gardens = Gardens
TownGen.Graveyard = Graveyard
TownGen.Greens = Greens
TownGen.Houses = Houses
TownGen.Outside = Outside
TownGen.Palette = Palette
TownGen.Parts = Parts
TownGen.Props = Props
TownGen.Quays = Quays
TownGen.Shore = Shore
TownGen.Doors = Doors
TownGen.HouseSigns = HouseSigns
TownGen.Floor = Floor
TownGen.CathedralGarden = CathedralGarden
TownGen.Edges = Edges
TownGen.Specials = Specials
TownGen.Structures = Structures

export type Blueprint = Blueprint.Blueprint
export type Piece = Blueprint.Piece
export type Placement = Houses.Placement
export type Build = Structures.Build
export type Ground = Structures.Ground

-- Every Build of the city in a fixed order: houses, walls (with towers and gatehouses), retaining walls, ramps,
-- bridges, lamps, special buildings, props, gardens, fillers (miasto R10), greens and quays (R11), street furniture (R13), outside, the shore (R23). Server and client call it with the same plan and
-- TownTerrain.heightAt and get identical lists (same names, same pieces), so the client can build the detail
-- levels of what the server built as shell.
function TownGen.all(city: any, plan: Ground): { Build }
	local out: { any } = {}
	-- 2026-12-24: the generators ask for the same points two or three times: each height is worked out once
	local columns: { [number]: { [number]: number } } = {}
	local function ground(x: number, z: number): number
		local column = columns[x]
		if not column then
			column = {}
			columns[x] = column
		end
		local h = column[z]
		if not h then
			h = plan(x, z)
			column[z] = h
		end
		return h
	end
	for _, lot in city.lots do
		local bp, at = Houses.build(lot, ground, true) -- 2026-10-20: one kit slot per ordinary house
		table.insert(out, { name = lot.id, tag = "house", bp = bp, at = at })
	end
	for _, key in { "walls", "retaining", "wallDecor", "ramps", "bridges", "lamps" } do
		for _, b in (Structures :: any)[key](city, ground) do
			table.insert(out, b)
		end
	end
	for _, mod in
		{
			Specials,
			Props,
			Gardens,
			Fillers,
			Greens,
			Quays,
			Furniture,
			Outside,
			Shore,
			Edges,
			Doors,
			HouseSigns,
			Floor,
			CathedralGarden,
			Slopes,
		} :: { any }
	do
		for _, b in mod.all(city, ground) do
			table.insert(out, b)
		end
	end
	-- miasto-plynnosc: the small props wait for the nearer radius (Data/Kit.NEAR, Config.TownNearRadius)
	for _, build in out do
		for _, slot in build.bp.kits do
			if slot.lod == "detail" and Kit.NEAR[slot.key] then
				slot.lod = "near"
			end
		end
	end
	return out :: any
end

-- Horizontal reach of a Build from its `at` point: the farthest piece centre plus half its largest side. The
-- client uses it with at.x/at.z to decide which Builds are inside the detail radius.
function TownGen.radius(build: Build): number
	local r = 0
	for _, piece in build.bp.pieces do
		local p, size = piece.p, piece.size
		r = math.max(r, math.sqrt(p[1] * p[1] + p[3] * p[3]) + math.max(size[1], size[2], size[3]) / 2)
	end
	-- miasto R11: a kit slot's model reaches past its pieces (a green without stand-in pieces has only its slot)
	for _, slot in build.bp.kits do
		local entry = Kit.slots[slot.key]
		local extent = if entry then math.max(entry.size * slot.s, 6) else 6
		r = math.max(r, math.sqrt(slot.p[1] * slot.p[1] + slot.p[3] * slot.p[3]) + extent)
	end
	return r
end

return TownGen
