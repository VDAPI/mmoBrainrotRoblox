--!strict
-- What stands of the Crows' Field besides its models (Data/WorldModels crow_field, crow_field_grain), on Mill Vale (Data/
-- Lands/millvale; Logic/LandGen): the burnt post mill on its rise, the stubble where the model's standing grain was left out,
-- the bandits' abandoned cart. 2026-12-25: moved here with the hunting ground from the Meadows' square (Logic/MeadowsGen/
-- Landmarks), every piece in the same place round the field's middle. Land-relative, pure and deterministic.

local AreaTypes = require("../Data/Areas/Types")
local FarmBuild = require("./FarmBuild")
local Palette = require("./TownGen/Palette")
local Parts = require("./TownGen/Parts")
local WorldKit = require("./WorldGen/Kit")

local o = WorldKit.o

local LandCrows = {}

type Build = WorldKit.Build
type Ctx = WorldKit.Ctx
type Site = AreaTypes.Site
type Free = (x: number, z: number) -> boolean

local ASH = { c = "#4A4643", m = "Slate" }
local CLOTH = { c = "#8A7A5E", m = "Fabric" }

-- Burnt post mill: stone piers, a charred trestle, the body with burnt-through walls and a caved-in roof, one sail
-- still on the hub, one fallen; smouldering beams (smoke).
local function mill(ctx: Ctx, out: { Build }, s: Site)
	local b = WorldKit.build(ctx, "BurntMill", "mill", s.x, s.z, s.rot)
	local bp = b.bp
	-- W13: the piers, the trestle, the body, the roof and both sails are one asset kit slot (Data/Kit "landmark:mill":
	-- the painted burnt mill); the charred beams, the ash and the smoke around stay
	bp:beginKit("landmark:mill", 0, WorldKit.gy(ctx, b, 0, 0), 0, 1, "shell")
	for _, c in { { -3, -3 }, { 3, -3 }, { 3, 3 }, { -3, 3 } } do
		local gy = WorldKit.gy(ctx, b, c[1], c[2])
		bp:box(1.8, 2.4 - gy, 1.8, c[1], gy + (2.4 - gy) / 2 - 0.6, c[2], o(Palette.rubble[1], "shell", { q = true }))
		bp:beam(c[1], 1.6, c[2], 0, 5.5, 0, 0.6, o(WorldKit.charred, "detail"))
	end
	bp:add("cyl", 8, 1.6, 1.6, 0, 4, 0, 0, 0, 90, o(WorldKit.charred, "shell", { q = true }))
	-- body: floor and three walls, each with holes; the fourth wall gone
	bp:box(8, 0.6, 10, 0, 6.3, 0, o(WorldKit.charred, "shell", { q = true }))
	bp:box(0.5, 7, 10, -3.8, 9.8, 0, o(WorldKit.charred, "shell", { q = true }))
	bp:box(8, 5, 0.5, 0, 8.8, 4.8, o(WorldKit.charred, "shell", { q = true }))
	bp:box(4, 7, 0.5, -2, 9.8, -4.8, o(WorldKit.charred, "detail"))
	for i = 0, 5 do
		local y = 7.2 + i * 1.1
		if i ~= 2 then
			bp:box(0.4, 0.9, 10 - i * 0.6, 3.9, y, 0.3 * i, o(Palette.greyPlanks[3], "detail", { jitter = 0.15 }))
		end
	end
	-- corner posts, one leaning
	for _, c in { { -4, -5 }, { 4, -5 }, { -4, 5 } } do
		bp:box(0.5, 9.2, 0.5, c[1], 10.8, c[2], o(WorldKit.charred, "detail"))
	end
	bp:rbox(0.5, 9, 0.5, 4.6, 10.2, 5.2, 0, 0, -14, o(WorldKit.charred, "detail"))
	-- caved-in roof: one plate on, one slipped down
	bp:rbox(9, 0.5, 6.5, 0, 14.6, -2.2, 42, 0, 6, o(Palette.shingles[2], "shell"))
	bp:rbox(8, 0.5, 6, 2.2, 10, 2.8, -28, 8, 30, o(WorldKit.charred, "detail"))
	-- hub with one broken sail, the other on the ground
	local hz = -6.4
	bp:add("cyl", 3, 1, 1, 0, 14.5, hz + 1, 0, 90, 0, o(WorldKit.charred, "detail"))
	bp:rbox(0.6, 13, 0.5, 0, 14.5 + 5.6, hz - 0.2, 0, 0, 24, o(WorldKit.charred, "shell"))
	bp:rbox(2.4, 7, 0.2, -1.7, 14.5 + 8, hz - 0.3, 0, 0, 24, o({ c = "#3A3430", m = "Fabric" }, "detail", { t = 0.2 }))
	local fx, fz = 9, -9
	bp:rbox(0.6, 13, 0.5, fx, WorldKit.gy(ctx, b, fx, fz) + 0.4, fz, 88, 30, 0, o(WorldKit.charred, "detail"))
	bp:rbox(
		2.4,
		6,
		0.2,
		fx + 1.4,
		WorldKit.gy(ctx, b, fx, fz) + 0.7,
		fz + 1,
		88,
		30,
		0,
		o({ c = "#3A3430", m = "Fabric" }, "detail")
	)
	bp:endKit()
	-- charred beams and ash around, smoke from three places
	for i = 1, 8 do
		local a = i * 0.78 + 0.3
		local d = 7 + (i % 3) * 2.5
		local lx, lz = math.cos(a) * d, math.sin(a) * d
		bp:rbox(
			0.6,
			0.6,
			4 + (i % 2) * 2,
			lx,
			WorldKit.gy(ctx, b, lx, lz) + 0.3,
			lz,
			0,
			i * 37,
			(i % 2) * 8,
			o(WorldKit.charred, "detail", { col = false })
		)
	end
	for i, p in { { -6, 4 }, { 6, -2 }, { 0, 8 } } do
		local gy = WorldKit.gy(ctx, b, p[1], p[2])
		bp:add("ball", 3.2, 0.9, 3.2, p[1], gy + 0.1, p[2], 0, 0, 0, o(ASH, "detail", { col = false }))
		bp:box(
			0.6,
			0.3,
			0.6,
			p[1],
			gy + 0.5,
			p[2],
			o({ c = "#3A2A20", m = "Slate" }, "detail", { col = false, tag = if i <= 3 then "smoke" else nil })
		)
	end
	bp:box(0.8, 0.4, 0.8, 0, 6.8, 2, o(WorldKit.charred, "detail", { tag = "smoke" }))
	table.insert(out, b)
end

-- 2026-12-25 (owner: what grows hides the monsters): the Crows' Field's standing grain was 4-8 studs tall, over the crows,
-- boars and riders in it. Its model leaves the grain out (Data/WorldModels crow_field_grain `leave`); where it stood lies
-- stubble under a stud tall: a map of 8 x 12 cells from CROW_AT (studs from the field's middle, in the frame of the model turned half round), "#" grain (off the plazas, the Elite's place and
-- the solid things), drawn in strips of up to three cells like the city's fields (Logic/FarmBuild).
local CROW_AT = { x = -150, z = -116 }
local CROW_CELL = { x = 8, z = 12 }
local CROW_GRAIN = {
	"..........##########................",
	"............####..#....##.....##....",
	"...............#..########....#..##.",
	"................#########...###..##.",
	"....#.........#..####....#.#........",
	".#.#..........#######...............",
	"..........#.........................",
	"..................................#.",
	"..........................#.........",
	"........................####.....#..",
	".........................##.........",
	"......#.....##...........#......#...",
	".......###..#####...................",
	"......#..#######....................",
	"......########......................",
	"..........###.......................",
	"...........#..###....##..#..........",
	"...........#..####.....#..#.........",
	"................#......#####........",
	"....................................",
}

local function stubble(ctx: Ctx, out: { Build }, s: Site, free: Free)
	local b = WorldKit.build(ctx, "CrowStubble", "field", s.x, s.z, 180)
	local straw = o({ c = "#B49A5E", m = "Grass" }, "detail", { col = false, q = false, jitter = 0.06 })
	straw.shadow = false
	local function gy(lx: number, lz: number): number
		return WorldKit.gy(ctx, b, lx, lz)
	end
	for j, row in CROW_GRAIN do
		local z = CROW_AT.z + (j - 0.5) * CROW_CELL.z
		local from: number? = nil
		for i = 1, #row + 1 do
			local x = CROW_AT.x + (i - 1) * CROW_CELL.x
			local grain = string.sub(row, i, i) == "#" and free(s.x - x - 4, s.z - z)
			if from and (not grain or x - from >= 3 * CROW_CELL.x) then
				local ax, bx, lz = from, x, z
				local g0, g1 = gy(ax, lz), gy(bx, lz)
				-- none over a hump or a hollow, where a flat strip would stand up out of the ground
				local even = true
				for k = 0, 4 do
					for v = -1, 1 do
						local g = gy(ax + (bx - ax) * k / 4, lz + v * 5.2)
						even = even and math.abs(g - g0 - (g1 - g0) * k / 4) < 1
					end
				end
				if even then
					FarmBuild.lay(b.bp, "field:stubble", ax, lz, bx, lz, gy, 0.3, 5.2, nil, 0.94)
					b.bp:beam(ax, g0 + 0.3, lz, bx, g1 + 0.3, lz, 10.4, straw, 0.9)
					b.bp:endKit()
				end
				from = nil
			end
			if grain and not from then
				from = x
			end
		end
	end
	table.insert(out, b)
end

-- An abandoned hand cart by the track (bandits were here).
local function cart(ctx: Ctx, out: { Build }, s: Site)
	local c = WorldKit.build(ctx, "AbandonedCart", "field", s.x - 80, s.z + 82, 250)
	Parts.cart(c.bp, 0, 0, 0, 25)
	c.bp:add("ball", 1.4, 1, 1.4, 1.5, 0.5, 2.2, 0, 0, 0, o(CLOTH, "detail", { col = false }))
	c.bp:box(1.6, 0.9, 1.1, -1.8, 0.45, 2.6, o(CLOTH, "detail", { col = false }))
	table.insert(out, c)
end

-- The mill at `mill`, the rest round the field's middle `field`; `free`: off the roads and the water.
function LandCrows.all(ctx: Ctx, out: { Build }, field: Site, millSite: Site, free: Free)
	mill(ctx, out, millSite)
	stubble(ctx, out, field, free)
	cart(ctx, out, field)
end

return LandCrows
