--!strict
-- The goblins' camp of the Whispering Meadows (S26; the bandits' camp went to Zbójecki Kanion 2026-12-25:
-- Data/WorldModels bandit_camp, Data/Lands/banditlands).
--   * Goblin camp in the north-east: a stake fence with skulls, round huts of hides and branches, the tribal totem
--     in the middle, drums, cauldrons over fires, bone piles, hide racks, green and brown rags on poles.
-- A palisade is a plain wall on the server (one collider per segment, seen from afar) and its stakes are client
-- detail. Pure.

local Areas = require("../../Data/Areas/meadows")
local Kit = require("./Kit")
local Palette = require("../TownGen/Palette")
local Parts = require("../TownGen/Parts")

local o = Kit.o
local sites = assert(Areas.sites, "meadows sites")

local Camps = {}

type Build = Kit.Build
type BP = Kit.BP

-- Ring palisade of `n` segments around the frame origin with a gap of `gap` radians centred on angle `door`.
-- Skull caps on every few stakes when `skulls`.
local function palisade(
	b: Build,
	radius: number,
	n: number,
	door: number,
	gap: number,
	h: number,
	wall: Kit.Swatch,
	skulls: boolean
)
	local bp = b.bp
	for i = 0, n - 1 do
		local a1 = i * 2 * math.pi / n
		local a2 = (i + 1) * 2 * math.pi / n
		local mid = (a1 + a2) / 2
		local off = math.abs(((mid - door + math.pi) % (2 * math.pi)) - math.pi)
		if off > gap / 2 then
			local x1, z1 = math.cos(a1) * radius, math.sin(a1) * radius
			local x2, z2 = math.cos(a2) * radius, math.sin(a2) * radius
			local y1, y2 = Kit.gy(b, x1, z1), Kit.gy(b, x2, z2)
			local base = math.min(y1, y2) - 1
			local len = math.sqrt((x2 - x1) ^ 2 + (z2 - z1) ^ 2)
			local yaw = math.deg(math.atan2(-(z2 - z1), x2 - x1))
			-- server: the wall core
			bp:add(
				"box",
				len + 0.6,
				h - 1 + (math.max(y1, y2) - base),
				1.4,
				(x1 + x2) / 2,
				base + (h - 1 + (math.max(y1, y2) - base)) / 2,
				(z1 + z2) / 2,
				0,
				yaw,
				0,
				o(wall, "shell", { q = true })
			)
			-- client: pointed stakes along it
			local stakes = math.floor(len / 1.5)
			for k = 0, stakes do
				local t = k / math.max(1, stakes)
				local sx, sz = x1 + (x2 - x1) * t, z1 + (z2 - z1) * t
				local sy = y1 + (y2 - y1) * t
				local sh = h + bp.rng:float(-0.6, 0.9)
				bp:add(
					"cyl",
					sh,
					1.3,
					1.3,
					sx,
					sy + sh / 2 - 0.5,
					sz,
					0,
					0,
					90,
					o({ c = bp:jitter("#5A4632", 0.1), m = "Wood" }, "detail", { col = false })
				)
				bp:add("ball", 0.9, 1.2, 0.9, sx, sy + sh - 0.3, sz, 0, 0, 0, o({ c = "#6E5A40", m = "Wood" }, "fine"))
				if skulls and k % 5 == 2 then
					bp:add("ball", 1, 1.1, 1.1, sx, sy + sh + 0.4, sz, 0, 0, 0, o(Kit.bone, "fine"))
				end
			end
		end
	end
	-- gate posts
	for _, side in { -1, 1 } do
		local a = door + side * gap / 2
		local x, z = math.cos(a) * radius, math.sin(a) * radius
		local gy = Kit.gy(b, x, z)
		bp:add("cyl", h + 3, 2, 2, x, gy + (h + 3) / 2 - 0.5, z, 0, 0, 90, o(Kit.timber, "shell", { q = true }))
		if skulls then
			bp:add("ball", 1.5, 1.6, 1.6, x, gy + h + 3.2, z, 0, 0, 0, o(Kit.bone, "detail"))
			bp:add(
				"ball",
				0.4,
				0.4,
				0.4,
				x - 0.3,
				gy + h + 3.2,
				z - 0.6,
				0,
				0,
				0,
				o({ c = "#141210", m = "SmoothPlastic" }, "fine")
			)
		end
	end
end

-- Round goblin hut: a low wall of branches and hides, a domed hide roof, a door hole.
local function hut(bp: BP, x: number, y: number, z: number, r: number, yaw: number)
	bp:push(x, y, z, 0, yaw, 0)
	bp:add("cyl", 4, r * 2, r * 2, 0, 1.6, 0, 0, 0, 90, o({ c = "#5A4632", m = "Wood" }, "shell", { q = true }))
	bp:add(
		"ball",
		r * 2.3,
		r * 1.5,
		r * 2.3,
		0,
		3.6,
		0,
		0,
		0,
		0,
		o({ c = bp:jitter("#6A5A3E", 0.1), m = "Fabric" }, "shell", { col = false })
	)
	for i = 0, 5 do
		local a = i * math.pi / 3
		bp:beam(math.cos(a) * r * 0.9, 3, math.sin(a) * r * 0.9, 0, 7 + r * 0.2, 0, 0.3, o(Kit.timber, "detail"))
	end
	bp:box(2.2, 3, 0.3, 0, 1.5, -r - 0.05, o({ c = "#141210", m = "SmoothPlastic" }, "detail", { col = false }))
	bp:rbox(r * 1.6, 0.2, 2, 0, 4.4, -r * 0.6, -30, 0, 0, o({ c = "#4A5A2A", m = "Fabric" }, "detail", { col = false }))
	bp:pop()
end

local function goblins(out: { Build })
	local s = sites.goblinCamp
	local b = Kit.build("GoblinCamp", "camp", s.x, s.z, 0)
	local bp = b.bp
	local function gy(lx: number, lz: number): number
		return Kit.gy(b, lx, lz)
	end
	-- the gate looks west to the road
	palisade(b, 50, 22, math.pi, 0.5, 7, { c = "#4A3A28", m = "Wood" }, true)
	Kit.circle("ground:Ground", s.x, s.z, 48)
	Kit.ring("wall", s.x, s.z, 50, 22, 2)
	-- huts around the totem
	for i = 0, 5 do
		local a = i * math.pi / 3 + 0.3
		local d = 30 + (i % 2) * 6
		local lx, lz = math.cos(a) * d, math.sin(a) * d
		hut(bp, lx, gy(lx, lz), lz, 4 + (i % 3) * 0.6, math.deg(-a) - 90)
		Kit.circle("building", s.x + lx, s.z + lz, 4.5)
	end
	-- drums, cauldrons on fires, bone piles, hide racks, rag banners
	for _, p in { { 9, 8 }, { -9, 10 }, { 12, -10 } } do
		local dx, dz = p[1], p[2]
		bp:add("cyl", 2.2, 3, 3, dx, gy(dx, dz) + 1.1, dz, 0, 0, 90, o({ c = "#6A4A2A", m = "Wood" }, "detail"))
		bp:add("cyl", 0.15, 3.1, 3.1, dx, gy(dx, dz) + 2.25, dz, 0, 0, 90, o(Kit.hide, "fine"))
		bp:beam(dx + 1, gy(dx, dz) + 2.6, dz, dx + 2.4, gy(dx, dz) + 4, dz + 0.4, 0.2, o(Kit.bone, "fine"))
	end
	for _, p in { { -12, -8 }, { 6, -16 } } do
		local cx, cz = p[1], p[2]
		local cy = gy(cx, cz)
		Kit.campfire(bp, cx, cy, cz)
		bp:add(
			"cyl",
			2.4,
			3.4,
			3.4,
			cx,
			cy + 2.1,
			cz,
			0,
			0,
			90,
			o({ c = "#2A2826", m = "CorrodedMetal" }, "shell", { q = true })
		)
		bp:add(
			"cyl",
			0.2,
			3,
			3,
			cx,
			cy + 3.3,
			cz,
			0,
			0,
			90,
			o({ c = "#5A6A2A", m = "Neon" }, "detail", { tag = "smoke", jitter = 0 })
		)
		for _, k in { -2.2, 2.2 } do
			bp:box(0.3, 4.6, 0.3, cx + k, cy + 2.2, cz, o(Kit.timber, "detail"))
		end
		bp:box(4.8, 0.25, 0.25, cx, cy + 4.4, cz, o(Kit.timber, "detail"))
	end
	for i = 1, 4 do
		local a = i * 1.5 + 0.4
		local lx, lz = math.cos(a) * 19, math.sin(a) * 19
		local yb = gy(lx, lz)
		for k = 1, 6 do
			bp:rbox(
				1.5,
				0.3,
				0.3,
				lx + (k % 3) * 0.5,
				yb + 0.2 + math.floor(k / 3) * 0.2,
				lz + (k % 2) * 0.6,
				0,
				k * 47,
				0,
				o(Kit.bone, "fine")
			)
		end
		bp:add("ball", 1.1, 1.2, 1.2, lx, yb + 0.6, lz, 0, 0, 0, o(Kit.bone, "detail"))
	end
	for i, p in { { 20, 14 }, { -22, -4 } } do
		local rx, rz = p[1], p[2]
		local ry = gy(rx, rz)
		for _, k in { -2, 2 } do
			bp:box(0.35, 4, 0.35, rx + k, ry + 1.8, rz, o(Kit.timber, "detail"))
		end
		bp:box(4.6, 0.3, 0.3, rx, ry + 3.7, rz, o(Kit.timber, "detail"))
		bp:rbox(3.6, 2.4, 0.15, rx, ry + 2.4, rz, 0, 0, if i == 1 then 4 else -4, o(Kit.hide, "detail"))
	end
	for i, p in { { 26, -24 }, { -30, 22 }, { 0, -40 } } do
		local fx, fz = p[1], p[2]
		local fy = gy(fx, fz)
		bp:box(0.4, 9, 0.4, fx, fy + 4.4, fz, o(Kit.timber, "detail"))
		bp:box(
			2.6,
			1.8,
			0.1,
			fx + 1.4,
			fy + 7.8,
			fz,
			o({ c = if i == 2 then "#5A4A2A" else "#3E5A2A", m = "Fabric" }, "detail", { tag = "flag" })
		)
	end
	table.insert(out, b)
end

-- R08: the goblins' totem, its own Build so it stays when the camp's model (Data/WorldModels goblin_camp) stands for
-- the camp: on the model's yard left of the chief's throne (Blender (-14, -2)), the quest anchor totem_goblin before it
-- (Data/Areas meadows); a map offset from the site
local GOBLIN_TOTEM = { 8, -19.6 }

local function goblinTotem(out: { Build })
	local s = sites.goblinCamp
	-- its painted faces towards the camp's gate (the model's turn)
	local b = Kit.build("GoblinTotem", "landmark", s.x + GOBLIN_TOTEM[1], s.z + GOBLIN_TOTEM[2], 60)
	local bp = b.bp
	local ty = Kit.gy(b, 0, 0)
	-- the totem: stacked carved blocks with faces, wings and horns, rags, a skull on top
	-- W13: the whole totem is one asset kit slot (Data/Kit "landmark:goblinTotem": the owner's painted totem)
	bp:beginKit("landmark:goblinTotem", 0, ty, 0, 1, "shell")
	bp:add("cyl", 18, 2.4, 2.4, 0, ty + 8.5, 0, 0, 0, 90, o({ c = "#5A4632", m = "Wood" }, "shell", { q = true }))
	local paints = { "#7A2A22", "#3E6A2A", "#C8A040" }
	for k = 0, 3 do
		local yy = ty + 3 + k * 4
		bp:box(3.2, 2.8, 3.2, 0, yy, 0, o({ c = bp:jitter("#6A5034", 0.08), m = "Wood" }, "shell", { q = true }))
		bp:box(2, 0.5, 0.2, 0, yy + 0.6, -1.65, o({ c = paints[k % 3 + 1], m = "SmoothPlastic" }, "detail"))
		bp:box(0.6, 0.6, 0.2, -0.6, yy + 1, -1.68, o({ c = "#141210", m = "SmoothPlastic" }, "fine"))
		bp:box(0.6, 0.6, 0.2, 0.6, yy + 1, -1.68, o({ c = "#141210", m = "SmoothPlastic" }, "fine"))
		bp:box(1.6, 0.4, 0.2, 0, yy - 0.5, -1.68, o({ c = "#E8E0C8", m = "SmoothPlastic" }, "fine"))
	end
	for _, side in { -1, 1 } do
		bp:rbox(5, 0.4, 2.4, side * 3.6, ty + 14.5, 0, 0, 0, side * -20, o({ c = "#5A4632", m = "Wood" }, "detail"))
		bp:beam(side * 1.2, ty + 17.5, 0, side * 3.2, ty + 20.5, -0.5, 0.5, o(Kit.bone, "detail"))
	end
	bp:add("ball", 2.2, 2.4, 2.4, 0, ty + 18.6, 0, 0, 0, 0, o(Kit.bone, "detail"))
	for k = 0, 2 do
		bp:rbox(
			0.15,
			3,
			1,
			1.5,
			ty + 11 - k * 4,
			-1 + k,
			0,
			k * 60,
			0,
			o({ c = paints[k + 1], m = "Fabric" }, "fine", { tag = "flag" })
		)
	end
	bp:endKit()
	table.insert(out, b)
end

-- 2026-12-25 (bigger Meadows): old camps on the glades the moved seats left: tents, a ring of stones round cold ashes and
-- log seats. x, z, yaw, the tents' cloth; the trees keep GLADE studs off.
local GLADE = 30
local COLD_CAMPS: { { number | string } } = {
	{ 112, -226, 20, "#5A5040" }, -- the Old Forest's rise by the alder brook: the forest's bandits
	{ -418, 118, 140, "#6E6A4A" }, -- the rabbits' east, where the wolves had their lair
	{ 478, 526, 250, "#6B4A2B" }, -- before the Bears' Dell: hunters who did not stay
}

-- a tent (the bandits' own went with their camp)
local function coldTent(bp: BP, x: number, y: number, z: number, yaw: number, cloth: Kit.Swatch)
	bp:push(x, y, z, 0, yaw, 0)
	bp:beginProp("prop:tent", 0, 0, 0, 1, "shell") -- 2026-12-08: Blender tent (Data/Kit), ridge along local X
	for _, side in { -1, 1 } do
		bp:rbox(8.5, 0.3, 5.6, 0, 2.4, side * 2.05, side * 52, 0, 0, o(cloth, "shell", { q = true }))
	end
	bp:box(0.35, 5, 0.35, 4, 2.3, 0, o(Kit.timber, "detail"))
	bp:box(0.35, 5, 0.35, -4, 2.3, 0, o(Kit.timber, "detail"))
	bp:box(8.6, 0.3, 0.3, 0, 4.6, 0, o(Kit.timber, "detail"))
	for _, side in { -1, 1 } do
		bp:beam(side * 4, 4.6, 0, side * 6.5, 0, 0, 0.1, o(Kit.rope, "fine"))
		bp:box(0.3, 0.6, 0.3, side * 6.5, 0.2, 0, o(Kit.timber, "fine"))
	end
	bp:endKit()
	bp:pop()
end

local function coldCamps(out: { Build })
	for i, c in COLD_CAMPS do
		local x, z = c[1] :: number, c[2] :: number
		local b = Kit.build(`ColdCamp_{i}`, "camp", x, z, c[3] :: number)
		local bp = b.bp
		local cloth = { c = c[4] :: string, m = "Fabric" }
		for _, t in { { -9, 5, 60 }, { 8, 7, -35 } } do
			coldTent(bp, t[1], Kit.gy(b, t[1], t[2]), t[2], t[3], cloth)
		end
		for k = 0, 6 do
			local a = k * math.pi * 2 / 7
			local lx, lz = math.cos(a) * 2, -4 + math.sin(a) * 2
			bp:add(
				"ball",
				1.1,
				0.8,
				1,
				lx,
				Kit.gy(b, lx, lz) + 0.25,
				lz,
				0,
				k * 50,
				0,
				o(Kit.stone, "detail", { col = false })
			)
		end
		bp:add("cyl", 0.3, 3, 3, 0, Kit.gy(b, 0, -4) + 0.08, -4, 0, 0, 90, o(Kit.ash, "detail", { col = false }))
		for _, l in { { -5.5, -5, 80 }, { 4.8, -7.5, -40 } } do
			bp:add("cyl", 4.4, 1.2, 1.2, l[1], Kit.gy(b, l[1], l[2]) + 0.5, l[2], 0, l[3], 0, o(Kit.bark, "detail"))
		end
		Kit.rect("building", x, z, 10, 8, c[3] :: number)
		table.insert(Kit.keepClear, { x = x, z = z, r = GLADE })
		table.insert(out, b)
	end
end

function Camps.all(out: { Build })
	coldCamps(out)
	goblins(out)
	goblinTotem(out)
end

return Camps
