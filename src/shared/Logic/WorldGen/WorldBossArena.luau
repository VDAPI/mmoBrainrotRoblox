--!strict
-- The world boss's arena (S149b, DESIGN §15.6): the Forefather's Barrow on the spot of Data/WorldBoss (one Build,
-- tag "worldBossArena", on the map the boss wakes on). Pure and deterministic, built by the region's generator
-- (Logic/FrostpeakGen) like the S134i hideouts.
--
-- 2026-12-23 (owner 100): the place itself is one Blender model (Data/WorldModels hrimvald_barrow): a floor 270 across
-- in a ring of eight giants' thrones, the king's throne over the gate of his chamber. `build` is only its plain stand-in
-- until the model is imported (the placement's `replacesBuilds` drops it then): the same thrones, front and fire bowls
-- as big blocks in the same places, stone rings on the floor. Its frame is the model's: turned by ROT, the main way in
-- at local -Z, the gate at +Z; (bx, by) below are the model's art axes (Logic/ModelFrame: local x = -bx, z = by).
-- `prune` and `clearings` keep the generator's things out of the whole footprint (FOOT), model or not.
-- Between the occurrences the barrow stands empty: it shows where the boss will come.

local Kit = require("./Kit")
local WorldBossData = require("../../Data/WorldBoss")

local o = Kit.o

local WorldBossArena = {}

type Build = Kit.Build
type Spot = WorldBossData.Spot

WorldBossArena.TAG = "worldBossArena"
WorldBossArena.ROT = 112 -- Data/WorldModels hrimvald_barrow `rot`
-- The footprint round the spot, circles { bx, by, r }: the ring of thrones, the hill behind the front, the kneeling
-- kings outside the main way in and the two side ones.
WorldBossArena.FOOT = table.freeze({
	table.freeze({ 0, 0, 225 }),
	table.freeze({ 0, 245, 90 }),
	table.freeze({ 0, -245, 85 }),
	table.freeze({ 225, 50, 60 }),
	table.freeze({ -207, 62, 46 }),
})
-- The thrones { bx, by, width, height }.
WorldBossArena.THRONES = table.freeze({
	table.freeze({ 170, -42, 88, 200 }),
	table.freeze({ -170, -42, 88, 128 }), -- the broken one
	table.freeze({ 130, 117, 90, 236 }),
	table.freeze({ -130, 117, 90, 236 }),
	table.freeze({ 129, -114, 80, 168 }),
	table.freeze({ -129, -114, 80, 168 }),
	table.freeze({ 70, -153, 64, 128 }),
	table.freeze({ -70, -153, 64, 128 }),
})
-- The fire bowls (bx, by) by the main way in and the two side ones.
WorldBossArena.BOWLS = table.freeze({
	table.freeze({ -41, -206 }),
	table.freeze({ 41, -206 }),
	table.freeze({ 216, 15 }),
	table.freeze({ 201, 81 }),
	table.freeze({ -201, 81 }),
	table.freeze({ -189, 9 }),
})

local SNOW = { c = "#DCE5F0", m = "Snow" }
local ICE = { c = "#8CC4DE", m = "Ice" }
local STONE = { c = "#66728A", m = "Slate" }
local STONE_DARK = { c = "#434D62", m = "Slate" }
local GATE = { c = "#10151F", m = "Slate" }
local GLOW = { c = "#5CCBFF", m = "Neon" }
local SLAB = { c = "#303A49", m = "Slate" }
local SLAB_LIGHT = { c = "#66758B", m = "Slate" }
local FIRE = "#FFA04A"

-- Local (x, z) of a point at `angle` degrees from the front (-Z), clockwise seen from above, at `d` studs.
local function polar(angle: number, d: number): (number, number)
	local a = math.rad(angle)
	return math.sin(a) * d, -math.cos(a) * d
end

-- The spot of the world boss on map `mapId`, or nil (only the boss's map has one).
function WorldBossArena.spotOn(mapId: string): Spot?
	if mapId ~= WorldBossData.map then
		return nil
	end
	return WorldBossData.spots[1]
end

-- The footprint of the barrow on map `mapId`, circles { x, z, r } of the map (empty off the boss's map).
function WorldBossArena.clearings(mapId: string): { { x: number, z: number, r: number } }
	local out = {}
	local spot = WorldBossArena.spotOn(mapId)
	if spot then
		for _, c in WorldBossArena.FOOT do
			local x, z = Kit.toWorld(spot.x, spot.z, WorldBossArena.ROT, -c[1], c[2])
			table.insert(out, { x = x, z = z, r = c[3] })
		end
	end
	return out
end

-- Removes from `list` (Builds or node placements, from index `from` on) what stands in the barrow's footprint on map
-- `mapId` (its circles grown by `extra`), unless `keep` says otherwise; every other item stays where it was.
function WorldBossArena.prune<T>(mapId: string, list: { T }, extra: number, keep: ((item: T) -> boolean)?)
	local circles = WorldBossArena.clearings(mapId)
	local function inside(x: number, z: number): boolean
		for _, c in circles do
			if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (c.r + extra) ^ 2 then
				return true
			end
		end
		return false
	end
	local i = 1
	while i <= #list do
		local item: any = list[i]
		local x = if item.at then item.at.x else item.x
		local z = if item.at then item.at.z else item.z
		if inside(x, z) and not (keep and keep(item)) then
			table.remove(list, i)
		else
			i += 1
		end
	end
end

-- One throne facing the middle: the stool, the seat and the tall back (shell), its two horns, snow on the seat and an
-- icy crown (detail).
local function throne(ctx: Kit.Ctx, b: Build, bx: number, by: number, width: number, height: number)
	local bp = b.bp
	local x, z = -bx, by
	local y = Kit.gy(ctx, b, x * 0.9, z * 0.9) -- the ground at its feet
	bp:push(x, y, z, 0, math.deg(math.atan2(x, z)), 0) -- local -Z to the middle
	bp:box(width * 0.8, 12, 13, 0, 2, -26, o(STONE_DARK, "shell"))
	bp:box(width, 52, 50, 0, 18, 5, o(STONE, "shell"))
	bp:box(width * 0.9, height - 40, 20, 0, height / 2 + 20, 20, o(STONE_DARK, "shell"))
	bp:box(width * 0.8, 1.2, 26, 0, 44.4, -6, o(SNOW, "detail", { col = false }))
	for side = -1, 1, 2 do
		bp:box(8, 22, 34, side * (width / 2 - 4), 55, -2, o(STONE, "detail", { col = false }))
		bp:rbox(9, 34, 9, side * width * 0.36, height + 10, 20, 0, 0, -side * 8, o(ICE, "detail", { col = false }))
	end
	bp:pop()
end

-- The front of the king's chamber at the far end: two jambs, the lintel, the shut dark gate with two lines of cold
-- light, a wing on each side, his seat and back over it.
local function front(ctx: Kit.Ctx, b: Build)
	local bp = b.bp
	local y = Kit.gy(ctx, b, 0, 140)
	for side = -1, 1, 2 do
		bp:box(26, 126, 34, side * 67, y + 60, 178, o(STONE, "shell"))
		bp:rbox(74, 100, 28, side * 112, y + 46, 163, 0, side * 24, 0, o(STONE_DARK, "shell"))
		bp:box(3, 92, 0.6, side * 26, y + 50, 167.6, o(GLOW, "detail", { col = false, jitter = 0 }))
		bp:rbox(12, 60, 12, side * 44, y + 414, 214, 0, 0, -side * 8, o(ICE, "detail", { col = false }))
	end
	bp:box(110, 124, 4, 0, y + 59, 170, o(GATE, "shell"))
	bp:box(160, 26, 38, 0, y + 134, 178, o(STONE, "shell"))
	bp:box(120, 80, 60, 0, y + 187, 190, o(STONE, "shell"))
	bp:box(100, 166, 30, 0, y + 309, 212, o(STONE_DARK, "shell"))
	bp:box(110, 2, 34, 0, y + 228, 178, o(SNOW, "detail", { col = false }))
end

-- A fire bowl on its stand, burning at every hour.
local function bowl(ctx: Kit.Ctx, b: Build, bx: number, by: number)
	local bp = b.bp
	local x, z = -bx, by
	local y = Kit.gy(ctx, b, x, z)
	bp:box(6, 15, 6, x, y + 6.5, z, o(STONE_DARK, "shell"))
	bp:add("cyl", 4, 16, 16, x, y + 16, z, 0, 0, 90, o(Kit.iron, "detail", { col = false }))
	Kit.brazierFlame(bp, x, y + 18, z, 11, FIRE)
end

-- The floor: two rings of slabs and a disc in the middle, flat on the ground (0.3 thick, no collision).
local function floor(ctx: Kit.Ctx, b: Build)
	local bp = b.bp
	for _, ring in { { 122, 24, 28, 14 }, { 68, 16, 22, 12 } } do
		for k = 0, ring[2] - 1 do
			local angle = 360 * k / ring[2]
			local x, z = polar(angle, ring[1])
			local y = Kit.gy(ctx, b, x, z)
			local look = if k % 2 == 0 then SLAB else SLAB_LIGHT
			bp:rbox(ring[3], 0.3, ring[4], x, y + 0.1, z, 0, -angle, 0, o(look, "detail", { col = false }))
		end
	end
	bp:add("cyl", 0.3, 44, 44, 0, Kit.gy(ctx, b, 0, 0) + 0.1, 0, 0, 0, 90, o(SLAB, "detail", { col = false }))
end

-- The Build of the barrow on `spot` (Data/WorldBoss.spots): the model's plain stand-in.
function WorldBossArena.build(ctx: Kit.Ctx, spot: Spot): Build
	local b = Kit.build(ctx, `WorldBossArena_{spot.id}`, WorldBossArena.TAG, spot.x, spot.z, WorldBossArena.ROT)
	for _, t in WorldBossArena.THRONES do
		throne(ctx, b, t[1], t[2], t[3], t[4])
	end
	front(ctx, b)
	for _, p in WorldBossArena.BOWLS do
		bowl(ctx, b, p[1], p[2])
	end
	floor(ctx, b)
	return b
end

-- The arena Build of map `mapId` (one list, empty off the boss's map).
function WorldBossArena.all(ctx: Kit.Ctx, mapId: string): { Build }
	local spot = WorldBossArena.spotOn(mapId)
	return if spot then { WorldBossArena.build(ctx, spot) } else {}
end

return WorldBossArena
