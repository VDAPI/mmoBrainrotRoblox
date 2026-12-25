--!strict
-- 2026-12-25 (laki-wyglad): the green of the lands round the city over the trees of their shape's flora (Data/LandGreens):
-- groves of 5 to 11 trees with bushes at their trunks, lone old trees, rows of trees, reeds by the still water, and
-- the pines, bushes and boulders of the free edge's cliffs (the drifts of field flowers are the client's: DecorController).
-- Drawn with the Meadows' own trees and undergrowth (Logic/MeadowsGen/Nature: the asset kit's models).
--
-- Nothing of it stands in the way: `keepOff` holds every trunk off the monster groups, the packs' loops, an Elite's
-- circle, the arrivals, the NPCs, the quests' places and the herbs and ores; what grows where monsters or riders go is
-- low (Logic/LowCover; a tall bush only by a trunk). Land-relative, pure and deterministic (Logic/LandGen, LandGenRing).

local Areas = require("../Data/Areas")
local AreaTypes = require("../Data/Areas/Types")
local Blueprint = require("./TownGen/Blueprint")
local Flora = require("./WorldGen/Flora")
local GroundSpawns = require("./GroundSpawns")
local LandGreens = require("../Data/LandGreens")
local LandKit = require("./LandKit")
local LandNodes = require("./LandNodes")
local LandTerrain = require("./LandTerrain")
local LowCover = require("./LowCover")
local Nature = require("./MeadowsGen/Nature")
local Rng = require("./Rng")
local Spawns = require("../Data/Spawns")
local Steps = require("./Steps")
local WorldKit = require("./WorldGen/Kit")
local WorldLayout = require("../Data/WorldLayout")

local LandFlora = {}

LandFlora.GROUP = 12 -- studs from a monster group's place to a trunk
LandFlora.ROUTE = 7 -- ... from a pack's loop
LandFlora.FOE = 24 -- ... from an Elite's place
LandFlora.PLACE = 12 -- ... from an arrival, an NPC, a quest's place
LandFlora.NODE = 6 -- ... from a herb or an ore
LandFlora.ROAD = 8 -- ... from a road's edge (a grove's trunk)
LandFlora.BETWEEN = 11 -- ... from another tree

export type Free = (x: number, z: number, extra: number) -> boolean

local function segDist2(px: number, pz: number, a: { number }, b: { number }): number
	local dx, dz = b[1] - a[1], b[2] - a[2]
	local t = math.clamp(((px - a[1]) * dx + (pz - a[2]) * dz) / math.max(1e-6, dx * dx + dz * dz), 0, 1)
	return (px - a[1] - dx * t) ^ 2 + (pz - a[2] - dz * t) ^ 2
end

-- Whether a trunk may stand at a land's point: off everything of the game that stands or walks there. nil: not a land of
-- Data/LandGreens (the other regions' lands keep their woods).
function LandFlora.keepOff(id: string): Free?
	if not LandGreens.byLand[id] then
		return nil
	end
	local L = assert(LandTerrain.get(id), id)
	local own: AreaTypes.MapAreas = LandTerrain.data(id).areas
	local map = L.land.map
	local offset = assert(WorldLayout.offset(map), map)
	local dx, dz = offset.x - L.land.x, offset.z - L.land.z -- map-relative to land-relative
	local spots: { { number } } = {}
	local function spot(x: number, z: number, r: number)
		if math.abs(x) < L.hx + r and math.abs(z) < L.hz + r then
			table.insert(spots, { x, z, r })
		end
	end
	for _, s in (Spawns.byMap[map] or {}) :: { any } do
		spot(s.position.x + dx, s.position.z + dz, LandFlora.GROUP)
	end
	for _, n in LandNodes.onLand(id) do
		spot(n.x, n.z, LandFlora.NODE)
	end
	for _, p in (own.npcSpots or {}) :: { [string]: any } do
		spot(p.x, p.z, LandFlora.PLACE)
	end
	for _, p in (own.questAnchors or {}) :: { AreaTypes.QuestAnchor } do
		spot(p.x, p.z, LandFlora.PLACE)
	end
	local lines: { { number } } = {}
	for _, area in own.areas do
		for key, r in { arrive = LandFlora.PLACE, foe = LandFlora.FOE } :: { [string]: number } do
			local p = (area :: any)[key]
			if p then
				spot(p.x, p.z, r)
			end
		end
		for _, route in GroundSpawns.packRoutes(Areas.byMap[map], area.id) do
			for i, a in route do
				local b = route[i % #route + 1]
				table.insert(lines, { a[1] + dx, a[2] + dz, b[1] + dx, b[2] + dz })
			end
		end
	end
	return function(x: number, z: number, extra: number): boolean
		for _, s in spots do
			if (x - s[1]) ^ 2 + (z - s[2]) ^ 2 < (s[3] + extra) ^ 2 then
				return false
			end
		end
		local reach = (LandFlora.ROUTE + extra) ^ 2
		for _, l in lines do
			if segDist2(x, z, { l[1], l[2] }, { l[3], l[4] }) < reach then
				return false
			end
		end
		return true
	end
end

-- Plants a land's greens into its Builds. `clear`: the generator's own places, fields and edges (as Flora's `clear`),
-- `trees`: the trees that stand; the new ones join them.
function LandFlora.plant(K: LandKit.Kit, id: string, trees: { Flora.TreeInfo }, clear: Free)
	local greens = LandGreens.byLand[id]
	local off = LandFlora.keepOff(id)
	if not greens or not off then
		return
	end
	local L, T = K.L, K.L.T
	local rng = Rng.new(Rng.seedOf(`greens:{id}`))
	local rim = T.rim

	-- the trees go into 128-stud tiles like the forest's (the server's shell: trunk and crown), the plants into others
	-- whose detail is built too
	local tiles: { [string]: LandKit.Build } = {}
	local function tile(tag: string, x: number, z: number): LandKit.Build
		local tx, tz = math.floor(x / 128), math.floor(z / 128)
		local name = `{if tag == "trees" then "Groves" else "Greens"}_{tx}_{tz}`
		local known = tiles[name] :: LandKit.Build?
		if known then
			return known
		end
		local b: LandKit.Build = {
			name = name,
			bp = Blueprint.new(Rng.seedOf(`{id}:{name}`)),
			at = { x = (tx + 0.5) * 128, y = 0, z = (tz + 0.5) * 128, rot = 0 },
			tag = tag,
		} :: any
		tiles[name] = b
		table.insert(K.out, b)
		return b
	end

	local grown: { { number } } = {} -- every trunk
	for _, t in trees do
		table.insert(grown, { t.x, t.z })
	end
	local function crowd(x: number, z: number, r: number): number
		local n = 0
		for _, t in grown do
			if (t[1] - x) ^ 2 + (t[2] - z) ^ 2 < r * r then
				n += 1
			end
		end
		return n
	end
	local function dry(x: number, z: number, road: number, water: number): boolean
		return T.roadDistance(x, z) >= road
			and T.streamDistance(x, z) >= water
			and T.lakeDistance(x, z) >= water
			and not L.isWater(x, z)
	end
	local function inside(x: number, z: number, margin: number): boolean
		return not rim or rim.signed(x, z) < -margin
	end
	local function treeOk(x: number, z: number): boolean
		return clear(x, z, 0)
			and off(x, z, 0)
			and inside(x, z, 8)
			and dry(x, z, LandFlora.ROAD, 4)
			and L.slope(x, z, 3) < 0.6
			and crowd(x, z, LandFlora.BETWEEN) == 0
	end
	local function tree(kind: string, x: number, z: number, s: number)
		local b = tile("trees", x, z)
		Nature.tree(b.bp :: any, kind :: any, x - b.at.x, L.height(x, z), z - b.at.z, s, false)
		table.insert(grown, { x, z })
		table.insert(trees, { x = x, z = z, kind = kind })
	end
	-- an undergrowth plant, low where monsters stand and by the roads
	local function plant(kind: string, x: number, z: number, byTrunk: boolean?)
		local b = tile("greens", x, z)
		local low = LowCover.at(id, x, z) and not byTrunk
		Nature.undergrowth(b.bp :: any, kind, x - b.at.x, L.height(x, z), z - b.at.z, low)
	end
	-- the nearest free point to (x, z) within `r` studs
	local function near(x: number, z: number, r: number, ok: (number, number) -> boolean): (number?, number?)
		for d = 0, r, 4 do
			for k = 0, if d == 0 then 0 else 11 do
				local a = k * math.pi / 6 + d
				local px, pz = x + math.cos(a) * d, z + math.sin(a) * d
				if ok(px, pz) then
					return px, pz
				end
			end
		end
		return nil, nil
	end

	-- lone old trees first: the land's marks, with room round them
	for _, l in greens.lone do
		local x, z = near(l.x, l.z, 44, function(px, pz)
			return treeOk(px, pz) and crowd(px, pz, 26) == 0
		end)
		if x and z then
			tree(l.kind, x, z, l.s)
		end
	end

	-- groves
	local centres: { { number } } = {}
	local function grove(cx: number, cz: number)
		local theme = T.themeAt(cx, cz)
		local water = math.min(T.streamDistance(cx, cz), T.lakeDistance(cx, cz))
		local mix = LandGreens.MIXES[if water < 45 then "willow" else greens.mixes[theme] or "oak"]
		local want = rng:int(LandGreens.TREES[1], LandGreens.TREES[2])
		local n = 0
		-- a sunflower's spiral, shaken: the trunks 12 to 16 studs apart, close in the middle
		for k = 0, want * 2 do
			if n >= want then
				break
			end
			local a = k * 2.4 + rng:float(-0.35, 0.35)
			local d = 8.5 * math.sqrt(k) + rng:float(-1.5, 1.5)
			local x, z = cx + math.cos(a) * d, cz + math.sin(a) * d
			local kind, s = rng:weighted(mix), rng:float(0.82, 1.16) * (if k < 3 then 1.08 else 1)
			if not treeOk(x, z) then
				continue
			end
			tree(kind, x, z, s)
			n += 1
			if n <= greens.skirt * 2 and n % 2 == 1 then
				local b = rng:float(0, math.pi * 2)
				local px, pz = x + math.cos(b) * 3.2, z + math.sin(b) * 3.2
				if dry(px, pz, 4, 2) then
					plant(if kind == "pine" then "juniper" else "bush", px, pz, true)
				end
			end
		end
	end
	local function groveOk(x: number, z: number, crowded: number): boolean
		if not (treeOk(x, z) and clear(x, z, 14) and off(x, z, 14) and inside(x, z, 24)) then
			return false
		end
		if T.roadDistance(x, z) < 24 or crowd(x, z, 38) > crowded then
			return false
		end
		for _, c in centres do
			if (c[1] - x) ^ 2 + (c[2] - z) ^ 2 < LandGreens.GROVE_APART ^ 2 then
				return false
			end
		end
		return true
	end
	for _, p in (greens.at or {}) :: { { number } } do
		local x, z = near(p[1], p[2], 40, function(px, pz)
			return groveOk(px, pz, 6)
		end)
		if x and z then
			table.insert(centres, { x, z })
			grove(x, z)
		end
	end
	local found = 0
	for _ = 1, greens.groves * 120 do
		if found >= greens.groves then
			break
		end
		Steps.pause()
		local x, z = rng:float(-L.hx, L.hx), rng:float(-L.hz, L.hz)
		if groveOk(x, z, 2) then
			found += 1
			table.insert(centres, { x, z })
			grove(x, z)
		end
	end

	-- rows: a tree every 16 studs or so, a bush at every other one
	for _, row in (greens.rows or {}) :: { any } do
		local mix = LandGreens.MIXES[row.mix]
		local len = math.sqrt((row.x2 - row.x1) ^ 2 + (row.z2 - row.z1) ^ 2)
		for k = 0, math.floor(len / 17) do
			local t = k * 17 / len
			local x, z = near(row.x1 + (row.x2 - row.x1) * t, row.z1 + (row.z2 - row.z1) * t, 12, treeOk)
			if x and z then
				tree(rng:weighted(mix), x, z, rng:float(0.8, 1.05))
				if k % 2 == 0 then
					plant("bush", x + 2.4, z + 2, true)
				end
			end
		end
	end

	-- reeds along the ponds and the brooks' banks
	local beds: { { number } } = {}
	for _ = 1, greens.reeds * 400 do
		if #beds >= greens.reeds then
			break
		end
		Steps.pause()
		local x, z = rng:float(-L.hx, L.hx), rng:float(-L.hz, L.hz)
		for _, lake in (LandTerrain.data(id).areas :: AreaTypes.MapAreas).lakes do
			-- (half of the tries round a pond)
			if rng:chance(0.5) then
				local a = rng:float(0, math.pi * 2)
				local d = lake.r + rng:float(-6, 12)
				x, z = lake.x + math.cos(a) * d, lake.z + math.sin(a) * d
			end
		end
		local sd, ld = T.streamDistance(x, z), T.lakeDistance(x, z)
		local bank = (ld > -1 and ld < 5) or (sd > -0.5 and sd < 3)
		if bank and not L.isWater(x, z) and T.roadDistance(x, z) > 6 and off(x, z, 0) and clear(x, z, -4) then
			local close = false
			for _, b in beds do
				close = close or (b[1] - x) ^ 2 + (b[2] - z) ^ 2 < 12 * 12
			end
			if not close then
				table.insert(beds, { x, z })
				local b = tile("greens", x, z)
				local lx, lz = x - b.at.x, z - b.at.z
				if LowCover.at(id, x, z) then
					Flora.low(b.bp, "reedbed", lx, L.height(x, z), lz)
				else
					Flora.under.reedbed(b.bp, lx, L.height(x, z), lz)
				end
			end
		end
	end

	-- the free edge: pines on its ledges, bushes in its cracks, boulders under it
	if rim then
		local signed = rim.signed
		local side = greens.rim.side or math.huge
		local on: { { number } } = {}
		local function scatter(
			count: number,
			lo: number,
			hi: number,
			slope: number,
			apart: number,
			put: (number, number) -> ()
		)
			local n = 0
			for _ = 1, count * 500 do
				if n >= count then
					break
				end
				Steps.pause()
				local x = rng:float(-L.hx + 6, math.min(side, L.hx - 6))
				local z = rng:float(-L.hz + 6, L.hz - 6)
				local s = signed(x, z)
				if s < lo or s > hi or L.slope(x, z, 3) > slope or not clear(x, z, 0) or not dry(x, z, 10, 6) then
					continue
				end
				local close = crowd(x, z, apart) > 0
				for _, p in on do
					close = close or (p[1] - x) ^ 2 + (p[2] - z) ^ 2 < apart * apart
				end
				if not close then
					n += 1
					table.insert(on, { x, z })
					put(x, z)
				end
			end
		end
		scatter(greens.rim.pines, 12, 54, 0.85, 10, function(x, z)
			tree("pine", x, z, rng:float(0.75, 1.1))
		end)
		scatter(greens.rim.bushes, 2, 40, 1.15, 7, function(x, z)
			plant(if rng:chance(0.6) then "juniper" else "bush", x, z)
		end)
		scatter(greens.rim.rocks, -9, 2, 0.8, 24, function(x, z)
			if off(x, z, 4) then
				local b = tile("greens", x, z)
				local lx, lz = x - b.at.x, z - b.at.z
				local size = rng:float(3.6, 6.4)
				WorldKit.rock(b.bp, lx, L.height(x, z) - 0.8, lz, size, WorldKit.stone)
				local a = rng:float(0, math.pi * 2)
				local px, pz = x + math.cos(a) * size, z + math.sin(a) * size
				WorldKit.rock(
					b.bp,
					px - b.at.x,
					L.height(px, pz) - 0.4,
					pz - b.at.z,
					size * 0.42,
					WorldKit.stone,
					"detail"
				)
			end
		end)
	end
end

return LandFlora
