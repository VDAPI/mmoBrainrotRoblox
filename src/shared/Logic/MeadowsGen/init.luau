--!strict
-- Whispering Meadows generator (S26): plan data in (Data/Areas/meadows sites, Data/Terrain/meadows), Builds out,
-- like TownGen for the city. Pure and deterministic, so the server builds the "shell" level of every Build and
-- each client builds "detail" and "fine" near its camera from the same list (TownDetailController).
--
--   * Homes: gate, shrine and old oak, farmstead, fisherman's hut and jetty, woodcutter, hunter's camp, warrens,
--   * Landmarks: burnt mill and withered fields, forest ruin, stone circle, wolf and bear dens, wallow, wagon wreck,
--     milestones,
--   * Camps: bandits and goblins, Quarry: the Old Quarry, Water: bridges, the ford, the waterfall, brook stones,
--   * Dressing (W13-W14): the frosted tower stump, the fallen lintel, the upper falls, the hunting grounds' props and
--     the road's rests,
--   * Grounds (open world only, PLAN §10): each hunting ground dressed as its monsters' home (MeadowsGen/GroundProps),
--   * Nature: rock outcrops and tree tiles (trees last: they keep clear of everything above).
-- Also: gathering node placements by theme (`nodes`), the life points the client animates (`life`) and the big
-- trees (`trees`, for the map's forest patches).

local Areas = require("../Data/Areas/meadows")
local AreaTypes = require("../Data/Areas/Types")
local AreaSpawns = require("./AreaSpawns")
local Camps = require("@self/Camps")
local Dressing = require("@self/Dressing")
local FishingSpots = require("./FishingSpots")
local Grounds = require("@self/Grounds")
local Homes = require("@self/Homes")
local Kit = require("@self/Kit")
local KitSeat = require("./KitSeat")
local LowCover = require("./LowCover")
local Lairs = require("./WorldGen/Lairs")
local Landmarks = require("@self/Landmarks")
local MeadowsTerrain = require("./MeadowsTerrain")
local Nature = require("@self/Nature")
local Quarry = require("@self/Quarry")
local Rng = require("./Rng")
local Steps = require("./Steps")
local Tunnel = require("./WorldGen/Tunnel")
local Water = require("@self/Water")
local WorldKit = require("./WorldGen/Kit")
local WorldModels = require("./WorldModels")

local MeadowsGen = {}

export type Build = Kit.Build
export type Life = Kit.Life
export type NodePlacement = { kind: string, x: number, z: number }

local cache: { Build }? = nil
local treeCache: { Nature.TreeInfo } = {}
local nodeCache: { NodePlacement }? = nil
-- tests: build as if the open world were on (true) or off (false); nil = the place's switch (Data/WorldLayout)
local openOverride: boolean? = nil

local function openWorld(): boolean
	return if openOverride ~= nil then openOverride else true
end

-- Tests only: rebuild everything as if the open world were `on` (nil = back to the place's switch).
function MeadowsGen.setOpenWorld(on: boolean?)
	openOverride = on
	cache = nil
	nodeCache = nil
	Grounds.reset()
end

-- Every Build of the Meadows in a fixed order (cached; identical on the server and every client).
local function makeAll(): { Build }
	table.clear(Kit.lifePoints)
	table.clear(Kit.sketch)
	table.clear(Kit.keepClear)
	local out: { Build } = {}
	Homes.all(out)
	Landmarks.all(out)
	Camps.all(out)
	Quarry.all(out)
	Water.bridges(out)
	Water.waterfall(out)
	Water.caveCurtain(out) -- W21
	Water.banks(out)
	Dressing.all(out) -- W13-W14 part 2: the hunting grounds' props and the landmarks' details
	-- open world (PLAN §10): every hunting ground dressed as its monsters' home (none when the prototype is off)
	Grounds.all(out, openWorld())
	for _, b in Nature.rocks() do
		table.insert(out, b :: any)
	end
	-- S134i: the Elite II hideouts (Logic/WorldGen/Lairs on the Meadows' ground) after the rocks, dropping the few rocks
	-- inside one (every other rock stays); the trees keep out of their circles (Nature.forest)
	Lairs.prune(Areas, out, 4, nil, function(b: Build): boolean
		return b.tag ~= "rocks"
	end)
	local ctx = WorldKit.new("meadows", MeadowsTerrain.height)
	for _, b in Lairs.all(ctx, Areas) do
		table.insert(out, b :: any)
	end
	-- 2026-12-08: the walk-in caves behind the mouths (Logic/WorldGen/Tunnel)
	local tunnels: { any } = {}
	Tunnel.dressMap(ctx, tunnels)
	for _, b in tunnels do
		table.insert(out, b)
	end
	for _, point in ctx.life do
		table.insert(Kit.lifePoints, point)
	end
	local tiles, trees = Nature.forest()
	for _, b in tiles do
		table.insert(out, b :: any)
	end
	-- 2026-11-01: no rock on a cliff's lip, no tree with a wall in its crown (Logic/KitSeat)
	KitSeat.prune(out, MeadowsTerrain.height, trees)
	LowCover.dropLoose("meadows", out, trees) -- 2026-12-25: the tall plants whose tree went
	-- 2026-11-01: the points the Builds marked in their own frames (a dead tree's crow, Blueprint.mark) in the world,
	-- after the prune (a left-out tree takes its mark with it); no decorative crow on Crow Field (Nature.inCrowField,
	-- in world space: the dead trees' own check ran in their tiles' frames)
	for _, b in out do
		local at = b.at
		for _, m in b.bp.marks do
			local x, z = Kit.toWorld(at.x, at.z, at.rot, m.p[1], m.p[3])
			Kit.life(m.kind, x, at.y + m.p[2], z, m.r)
		end
	end
	for i = #Kit.lifePoints, 1, -1 do
		local p = Kit.lifePoints[i]
		if p.kind == "perch" and Nature.inCrowField(p.x, p.z) then
			table.remove(Kit.lifePoints, i)
		end
	end
	treeCache = trees
	cache = out
	return out
end

-- (Logic/Steps: a paced build makes them in short steps)
local allOnce = Steps.job(makeAll)
function MeadowsGen.all(): { Build }
	return cache or allOnce()
end

-- Big trees (x, z, kind).
function MeadowsGen.trees(): { Nature.TreeInfo }
	MeadowsGen.all()
	return treeCache
end

-- Points the client brings to life: "perch" (crows; none on Crow Field), "sheep", "ducks", "mist", "butterflies".
function MeadowsGen.life(): { Life }
	MeadowsGen.all()
	return Kit.lifePoints
end

-- Map sketch shapes of the buildings, camps, fields, the quarry and the bridges (World/Meadows adds the terrain).
function MeadowsGen.sketch(): { { [string]: any } }
	MeadowsGen.all()
	return Kit.sketch
end

-- Horizontal reach of a Build from its `at` point (detail radius checks on the client).
function MeadowsGen.radius(build: Build): number
	local r = 0
	for _, piece in build.bp.pieces do
		local p, size = piece.p, piece.size
		r = math.max(r, math.sqrt(p[1] * p[1] + p[3] * p[3]) + math.max(size[1], size[2], size[3]) / 2)
	end
	return r
end

-- Parts per level of detail over all Builds.
function MeadowsGen.counts(): { shell: number, detail: number, fine: number, builds: number, lights: number }
	local c = { shell = 0, detail = 0, fine = 0, builds = 0, lights = 0 }
	for _, b in MeadowsGen.all() do
		c.builds += 1
		c.lights += #b.bp.lights
		for _, piece in b.bp.pieces do
			c[piece.lod] += 1
		end
	end
	return c
end

-- Gathering nodes ----------------------------------------------------------------------------------------------

-- `box` limits where the rule looks (x1, z1, x2, z2); default the whole map.
type NodeRule = {
	kind: string,
	count: number,
	where: (x: number, z: number, theme: string) -> boolean,
	box: { number }?,
}

local function nearWater(x: number, z: number): boolean
	local sd = MeadowsTerrain.streamDistance(x, z)
	local ld = MeadowsTerrain.lakeDistance(x, z)
	return (sd > 4 and sd < 26) or (ld > 4 and ld < 26)
end

-- Herbs and ores by the area's character: meadowsweet on the glades, nightshade in the forest, moonpetal by the
-- water, copper on the hills and round the quarry, iron round the quarry and in the ravine.
local NODE_RULES: { NodeRule } = {
	{
		kind = "vein_copper",
		count = 7,
		where = function(_x, _z, theme)
			return theme == "hills" or theme == "goblin"
		end,
	},
	-- R13: round the old quarry (its model's walls and the kobolds' camp fill the pit: the avoid circle keeps nodes
	-- out of it), on the slopes and the hill it is cut into
	{
		kind = "vein_copper",
		count = 7,
		where = function(x, z, _theme)
			local e = MeadowsTerrain.quarryRadius(x, z)
			return e > 1.1 and e < 2.6
		end,
		box = { 380, -300, 740, 60 },
	},
	{
		kind = "vein_iron",
		count = 8,
		where = function(x, z, _theme)
			local e = MeadowsTerrain.quarryRadius(x, z)
			return e > 1.1 and e < 2.6
		end,
		box = { 380, -300, 740, 60 },
	},
	{
		kind = "vein_iron",
		count = 4,
		where = function(x, z, _theme)
			local floor = MeadowsTerrain.ravineFloor(x, z)
			return floor
		end,
		box = { 420, 240, 770, 350 },
	},
	{
		kind = "bush_meadowsweet",
		count = 14,
		where = function(_x, _z, theme)
			return theme == "meadow" or theme == "road" or theme == "hills"
		end,
	},
	{
		kind = "bush_nightshade",
		count = 10,
		where = function(_x, _z, theme)
			return theme == "forest"
		end,
	},
	{
		kind = "bush_moonpetal",
		count = 8,
		where = function(x, z, _theme)
			return nearWater(x, z)
		end,
	},
}

-- Places that must stay free of nodes: buildings, NPCs, quest objects, cave mouths, crossings, monster groups.
local function blocked(x: number, z: number): boolean
	if AreaSpawns.nearRoad(Areas.roads, x, z, 6) then
		return true
	end
	for _, list in { Areas.avoid, Areas.lakes } do
		for _, c in list do
			if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (c.r + 6) ^ 2 then
				return true
			end
		end
	end
	for _, c in Areas.caves do
		if (x - c.x) ^ 2 + (z - c.z) ^ 2 < 40 * 40 then
			return true
		end
	end
	for _, a in (Areas.questAnchors or {}) :: { AreaTypes.QuestAnchor } do
		if (x - a.x) ^ 2 + (z - a.z) ^ 2 < 10 * 10 then
			return true
		end
	end
	return false
end

-- Gathering node placements (fishing spots, herbs, ores), 24+ studs apart, on dry gentle ground.
local function makeNodes(): { NodePlacement }
	local out: { NodePlacement } = {}
	for _, spot in (MeadowsGen :: any).fishingSpots() do
		table.insert(out, { kind = "fishing_meadows", x = spot.x, z = spot.z })
	end
	for i, rule in NODE_RULES do
		-- R13: each rule its own draw (the quarry's ores moved round its model; the other rules' places do not depend on
		-- how many draws the ores before them took)
		local rng = Rng.new(2606 + i)
		local placed, tries = 0, 0
		local box = rule.box or { -770, -770, 770, 770 }
		while placed < rule.count and tries < rule.count * 400 do
			tries += 1
			Steps.pause()
			local x, z = rng:float(box[1], box[3]), rng:float(box[2], box[4])
			local theme = MeadowsTerrain.themeAt(x, z)
			local ok = rule.where(x, z, theme) and not blocked(x, z)
			if ok then
				for _, other in out do
					if (x - other.x) ^ 2 + (z - other.z) ^ 2 < 24 * 24 then
						ok = false
						break
					end
				end
			end
			if ok and MeadowsTerrain.walkable(x, z) and MeadowsTerrain.streamDistance(x, z) > 3 then
				table.insert(out, { kind = rule.kind, x = math.floor(x + 0.5), z = math.floor(z + 0.5) })
				placed += 1
			end
		end
	end
	-- S134i: no node of the rules inside an Elite II hideout, then the hideouts' own nodes at their edge
	Lairs.prune(Areas, out, 6, nil, function(n: NodePlacement): boolean
		return string.sub(n.kind, 1, 8) == "fishing_"
	end)
	for _, node in Lairs.nodes(Areas, out) do
		table.insert(out, node)
	end
	nodeCache = out
	return out
end

-- (Logic/Steps: a paced build makes them in short steps)
local nodesOnce = Steps.job(makeNodes)
function MeadowsGen.nodes(): { NodePlacement }
	return nodeCache or nodesOnce()
end

-- Fishing spots (Logic/FishingSpots: dry, gentle ground at the water's edge, no wall over it, the buoys on water the
-- voxels show, clear of the builds): on the north bank of the pool under the waterfall (studio review 2026-10-21:
-- before, the sign stood in the ravine wall and the buoys on the pool's dry rim) and at the pond in the southern
-- hills; R09: the four places on the Fisher's Haven's jetty on Toad Pond (Data/WorldModels fisher_haven `fishing`,
-- on its deck over the water; before, one spot on the shore by the jetty).
function MeadowsGen.fishingSpots(): { { x: number, z: number } }
	local out = {}
	local sites = assert(Areas.sites, "meadows sites")
	local builds = MeadowsGen.all()
	for _, c in { { sites.waterfall.x - 14, sites.waterfall.z - 10 }, { -60, 560 } } do
		local spot = FishingSpots.find(MeadowsTerrain, builds, c[1], c[2], 40)
		if spot then
			table.insert(out, spot)
		end
	end
	for _, s in WorldModels.fishingSpots("meadows") do
		table.insert(out, { x = s.x, z = s.z })
	end
	return out
end

return MeadowsGen
