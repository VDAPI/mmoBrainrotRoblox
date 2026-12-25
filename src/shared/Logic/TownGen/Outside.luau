--!strict
-- Scenery outside the city walls (S21, MIASTO.md §9): drawbridges over the moat, a post mill, four farmsteads,
-- crop fields, a ruined watchtower and the forest band on the hills at the map edge. Players never walk out here
-- (the gates are portals), so nothing collides: it is seen from the walls, the towers and the castle hill. Pure.
-- Open world S1 prototype: the drawbridge of a gate opening onto a walked way (Data/WorldLayout.gateOpen) is walked
-- on, so its deck collides, and the forest keeps off that way's cutting (Logic/TownWays).

local Blueprint = require("./Blueprint")
local Crossings = require("../../Data/Town/crossings")
local FarmBuild = require("../FarmBuild")
local Furniture = require("./Furniture")
local Houses = require("./Houses")
local KitSeat = require("../KitSeat")
local MerchantMeadow = require("../../Data/Town/merchantMeadow")
local Palette = require("./Palette")
local Parts = require("./Parts")
local PassTerrain = require("../PassTerrain")
local Props = require("./Props")
local Structures = require("./Structures")
local TownGeom = require("../TownGeom")
local TownTerrain = require("../TownTerrain")
local TownWays = require("../TownWays")
local WorldLayout = require("../../Data/WorldLayout")

type BP = Blueprint.Blueprint
type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local o = Parts.o

local Outside = {}

-- Scenery options: never collides, never blocks the camera.
local function s(sw: Palette.Swatch, lod: Blueprint.Lod?): Blueprint.Options
	return o(sw, lod or "shell", { col = false, q = false })
end

-- World position of a point given in a rotated local frame (same convention as Build placement).
local function toWorld(x: number, z: number, rot: number, lx: number, lz: number): (number, number)
	local r = math.rad(rot)
	local c, sn = math.cos(r), math.sin(r)
	return x + c * lx + sn * lz, z - sn * lx + c * lz
end

-- Lowered drawbridge over the moat in front of each gate, with chains up to the gatehouse.
-- 2026-12-23 (miasto R21, art/zespol/miasto/mosty-zwodzone v3): one kit slot "outside:drawbridge" (the postern's is
-- "outside:drawbridgeSmall"), the model's z 0 on the deck's top, 1:1. The generator's pieces stand until the import and
-- are its collision after (Kit.KEEP_PIECES): the deck, a ramp up from the road and one down into the gate's passage (no
-- sill at either end), the low walls and the two lantern posts at the road's end. Local -Z is the road's side.
-- `wide`: the four gate towers' bridge; `inner` the deck's end, `sill` the ramp's end inside the passage, `drop` its fall.
local BRIDGE = table.freeze({
	wide = { key = "outside:drawbridge", inner = 3.85, sill = 11.6, half = 6.15, drop = 1.6 },
	small = { key = "outside:drawbridgeSmall", inner = 8.5, sill = 13.8, half = 4, drop = 2.5 },
})
Outside.BRIDGE_DECK = 0.4 -- the deck's top over the Build's foot
Outside.BRIDGE_ROAD = 15.2 -- the road ramp's foot off the bridge's middle
local function drawbridge(road: any, ground: Ground): Build
	local b = road.bridge
	local bp = Blueprint.new(math.floor(b.x * 3 + b.z * 7) % 9973 + 5)
	local ax, az = toWorld(b.x, b.z, b.rot, 0, -b.len / 2)
	local bx, bz = toWorld(b.x, b.z, b.rot, 0, b.len / 2)
	local y0 = math.max(ground(ax, az), ground(bx, bz), 0) + 0.4
	local spec = if Structures.towerGate(road.gate) then BRIDGE.wide else BRIDGE.small
	local top, half, foot = Outside.BRIDGE_DECK, b.w / 2, Outside.BRIDGE_ROAD
	local walked = WorldLayout.gateOpen(road.gate)
	local function solid(sw: Palette.Swatch): Blueprint.Options
		return if walked then o(sw, "shell", { col = true, q = true }) else s(sw)
	end
	local deck, stone = solid(Palette.planks[4]), solid({ c = "#575148", m = "Slate" })
	local outer = -b.len / 2
	local long, mid = spec.inner - outer, (spec.inner + outer) / 2
	bp:beginKit(spec.key, 0, top, 0, 1, "shell")
	bp:box(b.w, 0.8, long, 0, top - 0.4, mid, deck)
	bp:add("wedge", b.w, 1.15, foot + outer, 0, top - 0.575, (outer - foot) / 2, 0, 0, 0, stone)
	local run = spec.sill - spec.inner
	bp:add("wedge", spec.half * 2, spec.drop, run, 0, top - spec.drop / 2, spec.inner + run / 2, 0, 180, 0, deck)
	for _, side in { -1, 1 } do
		bp:box(1.55, 3.3, 8.4, side * (half + 0.775), top - 0.35, -9.8, stone)
		bp:box(1.9, 6.3, 1.9, side * (half + 0.78), top + 1.15, -13.15, stone)
		bp:box(0.8, 1, long, side * (half - 0.4), 0.7, mid, s(Palette.timber[1], "detail"))
		-- chains from the outer end up to the gatehouse face (7 studs toward the gate)
		bp:beam(side * (half - 0.6), 1, outer + 1, side * (half - 1.2), 13, 7, 0.25, s(Palette.metal[1], "detail"))
	end
	for i = 0, math.floor(long / 3) do
		bp:box(b.w, 0.15, 0.35, 0, 0.45, outer + i * 3, s(Palette.timber[2], "fine"))
	end
	bp:endKit()
	for _, side in { -1, 1 } do
		bp:light(side * (half + 0.78), top + 5, -13.15, "#FFB35C", 16, 1.2, "lamp") -- the model's two lanterns
	end
	return {
		name = "Drawbridge_" .. road.gate,
		bp = bp,
		at = { x = b.x, y = y0, z = b.z, rot = b.rot },
		tag = "outside",
	}
end

-- Post mill (kozlak): a timber body on a trestle, four lattice sails, a tail pole with a ladder.
-- Tag "sail": the client turns every piece with this tag around the cylinder axis of the "sailAxle" piece
-- (its local X, CFrame.RightVector; the axle is rotated 0, 90, 0, so that is the body's Z).
local function windmill(w: any, ground: Ground): Build
	local bp = Blueprint.new(3003)
	local y0 = ground(w.x, w.z)
	local stone = Palette.rubble[1]
	local planks = Palette.greyPlanks[2]
	local piers = { { -3, -3 }, { 3, -3 }, { 3, 3 }, { -3, 3 } }
	local pierGy = {}
	for i, c in piers do
		local gy = ground(toWorld(w.x, w.z, w.rot, c[1], c[2])) - y0
		pierGy[i] = gy
		bp:box(1.8, 1.6 + math.max(0, -gy) + 2, 1.8, c[1], gy + 0.8 - 1, c[2], s(stone))
	end
	-- 2026-12-08: Blender post mill (Data/Kit) on the stone piers, its sails stay the game's (TownFxController turns them)
	bp:beginProp("prop:postMill", 0, 0, 4.83, 1, "shell")
	for i, c in piers do
		bp:beam(c[1], pierGy[i] + 1.6, c[2], 0, 5.5, 0, 0.6, s(Palette.timber[1]))
	end
	bp:add("cyl", 8, 1.6, 1.6, 0, 4, 0, 0, 0, 90, s(Palette.timber[1]))
	-- body
	bp:box(8, 9, 10, 0, 10.5, 0, s(planks))
	for i = 0, 6 do
		bp:box(0.25, 9, 0.2, -3.6 + i * 1.2, 10.5, -5.05, s(Palette.greyPlanks[1], "detail"))
	end
	for _, c in { { -4, -5 }, { 4, -5 }, { 4, 5 }, { -4, 5 } } do
		bp:box(0.5, 9.2, 0.5, c[1], 10.5, c[2], s(Palette.timber[1], "detail"))
	end
	local look: Parts.Look = {
		timber = Palette.timber[1],
		plaster = planks,
		planks = planks,
		shutter = Palette.shutter[1],
		door = Palette.door[1],
		stone = stone,
		roof = Palette.shingles[2],
	}
	Parts.roof(bp, look, {
		w = 8,
		d = 10,
		zc = 0,
		y = 15,
		pitch = 48,
		ridgeAlongZ = true,
		eave = 0.6,
		verge = 0.6,
		thick = 0.5,
		roof = Palette.shingles[2],
		gable = planks,
		timber = nil,
	})
	bp:box(1.2, 1.4, 0.2, 2.2, 13, -5.1, s(Palette.glass, "detail"))
	-- tail pole and ladder at the back
	local tailGy = ground(toWorld(w.x, w.z, w.rot, 0, 15)) - y0
	bp:beam(0, 7, 5, 0, tailGy + 0.6, 15, 0.7, s(Palette.timber[1]))
	for _, side in { -1, 1 } do
		bp:beam(side * 1.1, 6, 5.2, side * 1.1, tailGy + 0.2, 12, 0.3, s(Palette.timber[2], "detail"))
	end
	for k = 1, 6 do
		local t = k / 7
		bp:box(2.2, 0.2, 0.4, 0, 6 + (tailGy + 0.2 - 6) * t, 5.2 + 6.8 * t, s(Palette.timber[2], "fine"))
	end
	bp:endKit()
	-- sails
	local hub = { x = 0, y = 14.5, z = -6.4 }
	bp:add(
		"cyl",
		3,
		1,
		1,
		hub.x,
		hub.y,
		hub.z + 0.9,
		0,
		90,
		0,
		{ c = "#3A2C22", m = "Wood", lod = "shell", col = false, q = false, tag = "sailAxle" }
	)
	for i = 0, 3 do
		bp:push(hub.x, hub.y, hub.z, 0, 0, 45 + i * 90)
		bp:box(
			0.55,
			14,
			0.45,
			0,
			7,
			0,
			{ c = "#4E3B2A", m = "Wood", lod = "shell", col = false, q = false, tag = "sail" }
		)
		bp:box(
			2.8,
			10.5,
			0.12,
			1.7,
			8.2,
			-0.15,
			{ c = "#D8CCB0", m = "Fabric", lod = "shell", col = false, q = false, tag = "sail" }
		)
		for k = 0, 3 do
			bp:box(
				3.2,
				0.18,
				0.18,
				1.6,
				3.4 + k * 3.2,
				-0.3,
				{ c = "#4E3B2A", m = "Wood", lod = "fine", col = false, q = false, tag = "sail" }
			)
		end
		bp:pop()
	end
	return { name = "Windmill", bp = bp, at = { x = w.x, y = y0, z = w.z, rot = w.rot }, tag = "outside" }
end

-- Thatched plank barn, its big doors facing local -Z. miasto R22 (art gospodarstwo v3): the kit slot "outside:barn", a
-- model in the city alone (the Meadows' barn is the farm model's, Data/WorldModels meadow_farm; other lands build theirs
-- as workshops of another size). `solid`: the walls and the roof collide, before the import and after it.
Outside.BARN_FOOT = 2.6 -- the model's own footing under the threshold
local function barn(x: number, z: number, rot: number, seed: number, ground: Ground, solid: boolean?): Build
	local bp = Blueprint.new(seed)
	local W, D = 18, 12
	local lo, hi = Houses.groundRange(x, z, W, D, rot, ground)
	local y0 = hi + 0.2
	local planks = Palette.pick(bp.rng, Palette.planks)
	local timber = Palette.timber[1]
	local function body(sw: Palette.Swatch): Blueprint.Options
		return if solid then o(sw, "shell", { q = true }) else s(sw)
	end
	local deep = y0 - lo + 1
	if solid and deep > Outside.BARN_FOOT then
		-- a slope falls away under the model's footing: the rubble under it stays
		local under = deep - Outside.BARN_FOOT
		bp:box(W + 0.4, under, D + 0.4, 0, -Outside.BARN_FOOT - under / 2, 0, body(Palette.rubble[1]))
		deep = Outside.BARN_FOOT
	end
	bp:beginKit("outside:barn", 0, 0, 0, 1, "shell")
	bp:box(W + 0.4, deep, D + 0.4, 0, -deep / 2, 0, body(Palette.rubble[1]))
	bp:box(W, 8, D, 0, 4, 0, body(planks))
	if solid then
		-- the roof to stand on, just inside the thatch
		for _, side in { -1, 1 } do
			local thatch = body(Palette.thatch[1])
			bp:add("wedge", W - 0.4, 8.5, 7.1, 0, 7.6 + 4.25, side * 3.55, 0, if side > 0 then 180 else 0, 0, thatch)
		end
	end
	for _, c in { { -1, -1 }, { 1, -1 }, { 1, 1 }, { -1, 1 } } do
		bp:box(0.7, 8, 0.7, c[1] * W / 2, 4, c[2] * D / 2, s(timber, "detail"))
	end
	bp:box(W + 0.2, 0.5, 0.5, 0, 8, -D / 2, s(timber, "detail"))
	-- doors, both leaves shut (owner 2026-11-01: the leaf left ajar showed a dark, empty barn)
	bp:box(6.6, 7, 0.4, 0, 3.5, -D / 2 - 0.1, s({ c = "#1E1A16", m = "WoodPlanks" }))
	for _, side in { -1, 1 } do
		bp:box(3.2, 6.6, 0.3, side * 1.65, 3.3, -D / 2 - 0.3, s(Palette.door[1], "detail"))
	end
	local look: Parts.Look = {
		timber = timber,
		plaster = planks,
		planks = planks,
		shutter = Palette.shutter[1],
		door = Palette.door[1],
		stone = Palette.rubble[1],
		roof = Palette.thatch[1],
	}
	Parts.roof(bp, look, {
		w = W,
		d = D,
		zc = 0,
		y = 8,
		pitch = 50,
		ridgeAlongZ = false,
		eave = 1.6,
		verge = 1,
		thick = 1.4,
		roof = Palette.pick(bp.rng, Palette.thatch),
		gable = planks,
		timber = timber,
	})
	bp:endKit()
	return { name = "Barn", bp = bp, at = { x = x, y = y0, z = z, rot = rot }, tag = "outside" }
end

-- Farmstead: cottage, barn, a fenced yard with haystacks, a cart, a well and a woodpile.
Outside.BARN_Z = -2.3
local function farm(f: any, i: number, ground: Ground, out: { Build })
	local hx, hz = toWorld(f.x, f.z, f.rot, -10, 0)
	local hbp, hat = Houses.build({
		id = "farm" .. i,
		kind = "cottage",
		style = "cottage",
		x = hx,
		z = hz,
		-- miasto R22: a kit slot like the city's lots (the cottage's model near 1:1, 9.6 x 12)
		w = 11,
		d = 12.6,
		rot = f.rot,
		floors = if i % 2 == 0 then 2 else 1,
		seed = 5100 + i,
	}, ground, true)
	table.insert(out, { name = "Farmhouse" .. i, bp = hbp, at = hat, tag = "outside" })
	-- miasto R22: off the back fence, so that the ladder and the hay at the right gable stay in the yard
	local bx, bz = toWorld(f.x, f.z, f.rot, 12, Outside.BARN_Z)
	table.insert(out, barn(bx, bz, f.rot + 90, 5200 + i, ground, true))
	-- yard
	local bp = Blueprint.new(5300 + i)
	local y0 = ground(f.x, f.z)
	local function gy(lx: number, lz: number): number
		return ground(toWorld(f.x, f.z, f.rot, lx, lz)) - y0
	end
	Parts.fences(bp, "rail", gy, {
		{ -18, -12, -2.5, -12 },
		{ 2.5, -12, 19, -12 },
		{ 19, -12, 19, 11 },
		{ 19, 11, -18, 11 },
		{ -18, 11, -18, -12 },
	})
	-- miasto R22: the ricks, the cart and the tree round the barn's ramp, ladder and hay
	Parts.haystack(bp, -5.2, gy(-5.2, -9.2), -9.2, 2.2, "shell")
	Parts.haystack(bp, -5.2, gy(-5.2, 9), 9, 1.8, "shell")
	Parts.cart(bp, 4.5, gy(4.5, 9), 9, bp.rng:float(-96, -84))
	-- 2026-11-01: the well on the drawn ground (Logic/KitSeat; its spot, Logic/TownTerrain.propBases)
	local wx, wz = toWorld(f.x, f.z, f.rot, 0, 6)
	Props.well(bp, 0, KitSeat.seat(ground, wx, wz, KitSeat.WELL) - y0, 6, 20)
	Parts.woodpile(bp, -10, gy(-10, 8.3), 8.3, 0, 5)
	for _, p in { { -14, -9 }, { -15.5, 8.5 } } do
		Parts.tree(bp, p[1], gy(p[1], p[2]), p[2], if i % 2 == 0 then "apple" else "oak", 1.1, "shell")
	end
	table.insert(
		out,
		{ name = "Farmyard" .. i, bp = bp, at = { x = f.x, y = y0, z = f.z, rot = f.rot }, tag = "outside" }
	)
end

-- Ruined round watchtower: a broken ring of wall, tall on one side, fallen blocks and ivy.
local function ruin(r: any, ground: Ground): Build
	local bp = Blueprint.new(4404)
	local rng = bp.rng
	local y0 = ground(r.x, r.z)
	local stone = { c = "#6E6A63", m = "Cobblestone" }
	-- 2026-12-08: Blender ruined tower (Data/Kit) on its bounding box middle (the curtain wall reaches +X, the
	-- fallen blocks sink 0.25); the game's blocks stay its collision
	bp:beginProp("prop:ruin", 3.48, -0.25, 0.84, 1, "shell")
	local n, R = 14, 6
	local side = 2 * (R + 0.8) * math.tan(math.pi / n) + 0.1
	for i = 0, n - 1 do
		local a = i * 360 / n
		local ra = math.rad(a)
		local h = 2 + 11 * (0.5 + 0.5 * math.cos(ra - 0.6)) * rng:float(0.6, 1)
		local x, z = math.sin(ra) * R, math.cos(ra) * R
		local gy = ground(r.x + x, r.z + z) - y0
		bp:rbox(side, h + 1, 1.6, x, gy + h / 2 - 0.5, z, 0, a, 0, s(stone))
		if h > 9 and rng:chance(0.6) then
			bp:rbox(side * 0.8, h * 0.6, 0.2, x * 1.15, gy + h * 0.45, z * 1.15, 0, a, 0, s(Palette.moss[1], "detail"))
		end
	end
	bp:box(10, 3.5, 1.4, R + 5, ground(r.x + R + 5, r.z) - y0 + 1.2, 0, s(stone))
	for _ = 1, 10 do
		local a = rng:float(0, math.pi * 2)
		local d = rng:float(R + 1.5, R + 9)
		local x, z = math.cos(a) * d, math.sin(a) * d
		local sz = rng:float(1, 2.4)
		bp:rbox(
			sz * 1.4,
			sz,
			sz,
			x,
			ground(r.x + x, r.z + z) - y0 + sz * 0.3,
			z,
			rng:float(-25, 25),
			rng:float(0, 90),
			rng:float(-25, 25),
			s(stone, "detail")
		)
	end
	bp:endKit()
	return { name = "Ruin", bp = bp, at = { x = r.x, y = y0, z = r.z, rot = 0 }, tag = "outside" }
end

-- Forest band: trees on a jittered grid where max(|x|, |z|) passes forestStart (with a ragged edge), kept off
-- the roads, the river, the farms, the windmill and the ruin. One Build per 100x100 tile.
-- Owner 2026-12-17: with the open world the band along every edge the open world borders gives way to the farmland
-- and meadows that run on into the lands and the Meadows (Logic/TownTerrain.openSides, Data/Farmland).
local function forest(city: any, ground: Ground, out: { Build }, on: boolean?)
	local o2 = city.outside
	local start = o2.forestStart
	local sides = TownTerrain.openSides(on)
	local half = city.size / 2
	local spacing = 17
	local clear: { { number } } = { { o2.windmill.x, o2.windmill.z, 30 }, { o2.ruin.x, o2.ruin.z, 22 } }
	for _, f in o2.farms do
		table.insert(clear, { f.x, f.z, 32 })
	end
	local river = city.terrain.river
	local passes = PassTerrain.forMap("city", on)
	local cuts = if on == nil then TownWays.active else TownWays.cuts(on)
	local tiles: { [string]: any } = {}
	local rng = Blueprint.new(8080).rng
	local x = -half + spacing / 2
	while x < half do
		local z = -half + spacing / 2
		while z < half do
			local px = x + rng:float(-0.35, 0.35) * spacing
			local pz = z + rng:float(-0.35, 0.35) * spacing
			local edge = TownTerrain.shutEdge(px, pz, sides)
			local ok = edge >= start + rng:float(-14, 14) and edge < half - 2
			if ok then
				for _, c in clear do
					if (px - c[1]) ^ 2 + (pz - c[2]) ^ 2 < c[3] * c[3] then
						ok = false
						break
					end
				end
			end
			if ok then
				for _, road in o2.roads do
					if TownGeom.lineDist(road.pts, px, pz) < road.w / 2 + 8 then
						ok = false
						break
					end
				end
			end
			if ok and #passes > 0 and PassTerrain.onCorridor(passes, px, pz, 8) then
				ok = false -- open world S1: the floor and the walls of a walked pass (Logic/PassTerrain)
			end
			if ok then
				-- open world S1: off the floor and the banks of a walked way's cutting
				for _, cut in cuts do
					if TownGeom.lineDist(cut.pts, px, pz) < cut.half + cut.bank then
						ok = false
						break
					end
				end
			end
			if ok then
				-- R06: every channel of the river (the main course alone on the old plan)
				for _, ch in river.channels or { { pts = river.pts, w = river.width } } do
					if TownGeom.lineDist(ch.pts, px, pz) < ch.w / 2 + river.bank + 3 then
						ok = false
						break
					end
				end
			end
			if ok then
				local tx, tz = math.floor((px + half) / 100), math.floor((pz + half) / 100)
				local key = tx .. "_" .. tz
				local tile = tiles[key]
				if not tile then
					local ox, oz = -half + tx * 100 + 50, -half + tz * 100 + 50
					tile = {
						name = "Forest_" .. key,
						bp = Blueprint.new(tx * 31 + tz * 7 + 1),
						at = { x = ox, y = 0, z = oz, rot = 0 },
						tag = "forest",
					}
					tiles[key] = tile
					table.insert(out, tile)
				end
				local t = tile
				local bp = t.bp
				local lx, lz = px - t.at.x, pz - t.at.z
				local y = ground(px, pz)
				local sc = rng:float(0.85, 1.35)
				local r = rng:next()
				-- W12: every tree of the forest round the city is an asset kit slot (Data/Kit "tree:pine" / "tree:oak" /
				-- "tree:birch" on the city: the painted trees), the generator's balls stay as the fallback
				local kind = if r < 0.55 then "pine" elseif r > 0.85 then "birch" else "oak"
				bp:beginKit(`tree:{kind}`, lx, y, lz, sc * 0.85, "shell")
				if r < 0.55 then
					local h = 4 * sc
					bp:add(
						"cyl",
						h + 1,
						1.1 * sc,
						1.1 * sc,
						lx,
						y + h / 2 - 0.5,
						lz,
						0,
						0,
						90,
						s({ c = "#4A3A2C", m = "Wood" })
					)
					local leaf = { c = bp:jitter("#2C4628", 0.08), m = "LeafyGrass" }
					bp:add("ball", 7 * sc, 9 * sc, 7 * sc, lx, y + h + 3 * sc, lz, 0, 0, 0, s(leaf))
					bp:add("ball", 4.2 * sc, 6 * sc, 4.2 * sc, lx, y + h + 8 * sc, lz, 0, 0, 0, s(leaf))
				else
					local birch = r > 0.85
					local h = 5 * sc
					bp:add(
						"cyl",
						h + 1,
						1.2 * sc,
						1.2 * sc,
						lx,
						y + h / 2 - 0.5,
						lz,
						0,
						0,
						90,
						s({ c = if birch then "#CFC8B8" else "#4A3A2C", m = "Wood" })
					)
					local leaf = { c = bp:jitter(if birch then "#7E9A45" else "#3F5F2C", 0.08), m = "LeafyGrass" }
					bp:add("ball", 9 * sc, 7.5 * sc, 9 * sc, lx, y + h + 2.5 * sc, lz, 0, 0, 0, s(leaf))
				end
				bp:endKit()
			end
			z += spacing
		end
		x += spacing
	end
end

-- S26: the barn and the ruined tower are reused by the Whispering Meadows (Logic/MeadowsGen).
Outside.barn = barn
Outside.ruin = ruin

-- Where a farmland cottage, tree or prop of the ring may stand (Logic/FarmBuild): off the moat, the gate roads (and
-- the walked ways' cuttings), the river, inside the square's forest edge.
local function farmFree(city: any, on: boolean?): (x: number, z: number) -> boolean
	local cuts = if on == nil then TownWays.active else TownWays.cuts(on)
	local moat = city.terrain.moat
	return function(x: number, z: number): boolean
		if TownGeom.inPoly(city.wall, x, z) or TownGeom.edgeDist(city.wall, x, z) < moat.center + moat.half + 5 then
			return false
		end
		if math.max(math.abs(x), math.abs(z)) > city.size / 2 - 8 then
			return false
		end
		for _, road in city.outside.roads do
			if TownGeom.lineDist(road.pts, x, z) < road.w / 2 + 3 then
				return false
			end
		end
		for _, cut in cuts do
			if TownGeom.lineDist(cut.pts, x, z) < cut.half + cut.bank then
				return false
			end
		end
		return (TownTerrain.water(x, z)) > city.terrain.river.bank + 4
	end
end

-- 2026-12-24: the trees, ricks, bushes and wild flowers of the meadow beyond the Merchant Gate (Data/Town/merchantMeadow;
-- its fields are the farmland's). Nothing but the trees' trunks collides; the undergrowth is the client's detail.
local function merchantMeadow(ground: Ground): Build
	local bp = Blueprint.new(6121)
	local at = { x = 545, z = 45 }
	local y0 = ground(at.x, at.z)
	local function put(x: number, z: number): (number, number, number)
		return x - at.x, ground(x, z) - y0, z - at.z
	end
	for _, t in MerchantMeadow.trees do
		local x, y, z = put(t.x, t.z)
		Parts.tree(bp, x, y - 0.3, z, t.kind, t.scale, "shell")
	end
	for _, r in MerchantMeadow.ricks do
		local x, y, z = put(r[1], r[2])
		Parts.haystack(bp, x, y - 0.15, z, r[3])
	end
	local function clump(p: { number }, kind: string, w: number, h: number, color: string)
		local x, y, z = put(p[1], p[2])
		bp:beginKit(`under:{kind}`, x, y, z, 1, "detail")
		bp:add("ball", w, h, w, x, y + 0.3, z, 0, 0, 0, s({ c = bp:jitter(color, 0.1), m = "LeafyGrass" }, "detail"))
		bp:endKit()
	end
	for _, p in MerchantMeadow.bushes do
		clump(p, "bush", 2.6, 1.8, "#46662F")
	end
	for _, p in MerchantMeadow.flowers do
		clump(p, "wildflowers", 1.8, 0.9, "#6E8A3E")
	end
	return {
		name = "MerchantMeadow",
		bp = bp,
		at = { x = at.x, y = y0, z = at.z, rot = 0 },
		tag = "outside",
	}
end

-- 2026-12-25: the Rabbit Postern's path to Żabie Oczko: a signpost where it leaves the bridge and three lamps along it,
-- `rot` turning their arms over the path
local POSTERN_LAMPS = { { 402, 372, 37.3 }, { 454, 406, -115 }, { 540, 453, 79.1 } }
local POSTERN_SIGN = { id = "postern", kind = "signpost", x = 396, z = 354, rot = 226 }
local function posternWay(city: any, ground: Ground, out: { Build })
	local lit = table.clone(city)
	lit.lamps = {}
	for _, l in POSTERN_LAMPS do
		table.insert(lit.lamps, { x = l[1], z = l[2], rot = l[3] })
	end
	for _, b in Structures.lamps(lit, ground) do
		table.insert(out, b :: any)
	end
	local sign = Furniture.build(POSTERN_SIGN, 900, ground) :: any
	sign.tag = "outside"
	table.insert(out, sign)
end

-- miasto R37: the way out of the Merchant Gate: its lamps, and the town's banners on the outer wall either side
local function merchantWay(city: any, ground: Ground, out: { Build })
	local lit = table.clone(city)
	lit.lamps = {}
	for _, l in MerchantMeadow.lamps do
		table.insert(lit.lamps, { x = l[1], z = l[2], rot = l[3] })
	end
	for _, b in Structures.lamps(lit, ground) do
		table.insert(out, b :: any)
	end
	for _, z in MerchantMeadow.banners do
		for i, a in city.wall do
			local b = city.wall[i % #city.wall + 1]
			if math.min(a[1], b[1]) < 440 or (a[2] - z) * (b[2] - z) >= 0 then
				continue
			end
			local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			local nx, nz = math.abs(b[2] - a[2]) / len, -(b[1] - a[1]) * math.sign(b[2] - a[2]) / len
			local x = a[1] + (b[1] - a[1]) * (z - a[2]) / (b[2] - a[2])
			local bp = Blueprint.new(6200 + math.round(z))
			bp:beginKit("retain:banner", 0, 0, 0, 1, "shell")
			bp:box(5, 11, 0.3, 0, 6.1, -0.4, { c = "#1E2A44", m = "Fabric", lod = "shell", col = false })
			bp:endKit()
			table.insert(out, {
				name = "GateBanner",
				bp = bp,
				-- over the bank at the wall's foot; its back on the wall's upper face, clear of the plinth
				at = { x = x + nx * 3.45, y = 4, z = z + nz * 3.45, rot = math.deg(math.atan2(-nx, -nz)) },
				tag = "outside",
			})
		end
	end
end

-- `on` (nil = the running place): the layout of the open world (the tools draw the prototype in Lune).
function Outside.all(city: any, ground: Ground, on: boolean?): { Build }
	local out: { Build } = {}
	local o2 = city.outside
	for _, road in o2.roads do
		table.insert(out, drawbridge(road, ground))
	end
	table.insert(out, windmill(o2.windmill, ground))
	for i, f in o2.farms do
		farm(f, i, ground, out)
	end
	table.insert(out, ruin(o2.ruin, ground))
	-- owner 2026-12-17: the farmland round the walls (Data/Farmland; was a ring of 48-stud cells, o2.fields)
	for _, b in
		FarmBuild.all("city", ground, on, {
			tags = { field = "farmland", home = "outside", yard = "outside" },
			free = farmFree(city, on),
			crossings = Crossings,
		})
	do
		table.insert(out, b :: any)
	end
	if on ~= false then
		posternWay(city, ground, out)
		table.insert(out, merchantMeadow(ground))
		merchantWay(city, ground, out)
	end
	forest(city, ground, out, on)
	return out
end

return Outside
