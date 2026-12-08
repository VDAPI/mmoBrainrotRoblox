--!strict
-- Dressing of the walk-in caves (owner 2026-12-08: "the way into a cave without a portal at its mouth, the portal
-- only inside... or stairs down into a cave with a hall and the portal there", "it has to be cool"; Data/CaveTunnels,
-- Logic/CaveTunnel): two Builds per cave on the cave's floor (the map's ground at the mouth, under the rock that
-- World/Build.tunnel carves):
--   * the passage (in the mouth's frame): lights along the walls every LIGHT_EVERY studs on alternate sides, the built
--     steps of a way down (shell: they collide, the terrain under them is a smooth ramp), rubble along the walls and
--     the style's own pieces (timber frames and rails in the mine, roots in the burrow, glowing seams in the forge,
--     icicles in the ice, banners in the hold, moss, bones...),
--   * the hall (in the portal's frame, `frames` = the portal: tests/portals.spec keeps it out of the painted arch and
--     its view from the way in): four lights round the wall, pillars beside the arch in the built halls, rocks by the
--     wall and the style's pieces at the sides.
-- `Tunnel.opening` cuts the way in through a mouth's facade (the region generators' frames round the old arch).
-- Pure.

local CaveTunnel = require("../CaveTunnel")
local Kit = require("./Kit")

local o = Kit.o

local Tunnel = {}

type Build = Kit.Build
type BP = Kit.BP
type T = CaveTunnel.Tunnel

Tunnel.LIGHT_EVERY = 11 -- studs between the lights along the passage (alternating walls)
Tunnel.LIGHT_Y = 6.5 -- a wall light's height over the floor
Tunnel.FIRST_LIGHT = 10 -- the first one this far in (the mouth is lit by the day)
-- The way in through a mouth's facade (Tunnel.opening): this much wider than the passage on each side, as tall as it.
Tunnel.OPENING_PAD = 1

export type Style = {
	light: string, -- "torch" | "lantern" | "crystal" | "brazier" | "candles" | "mushroom" | "embers"
	color: string, -- the lights' colour
	stone: Kit.Swatch, -- steps, pillars, plinths
	trim: Kit.Swatch?, -- the steps' edges, the pillars' bases and capitals
	pillars: boolean?, -- pillars beside the arch in the hall
	rubble: Kit.Swatch, -- rocks along the walls
}

local ICE = { c = "#BFE6FF", m = "Glass" }
local ICE_DEEP = { c = "#7FC4F0", m = "Ice" }
local FROST = { c = "#8E9AA6", m = "Slate" }
local BASALT = { c = "#3A3534", m = "Basalt" }
local SOOT = { c = "#1E1A18", m = "Slate" }
local EARTH = { c = "#4A3A2A", m = "Ground" }
local ROOT = { c = "#3A2C20", m = "Wood" }
local MOSS = { c = "#4E7A3A", m = "Grass" }
local FORGE = { c = "#4E4A48", m = "Slate" }

Tunnel.STYLES = {
	hideout = { light = "lantern", color = "#FFC46E", stone = Kit.stone, rubble = Kit.stone },
	burrow = { light = "torch", color = "#FF9A4A", stone = EARTH, rubble = EARTH },
	moss = { light = "mushroom", color = "#7CFFB8", stone = Kit.mossyStone, rubble = Kit.mossyStone },
	den = { light = "torch", color = "#FF9A4A", stone = Kit.stone, rubble = Kit.stone },
	barrow = {
		light = "candles",
		color = "#B060FF",
		stone = Kit.darkStone,
		trim = Kit.mossyStone,
		pillars = true,
		rubble = Kit.darkStone,
	},
	crypt = {
		light = "brazier",
		color = "#4A8CFF",
		stone = Kit.redRockDark,
		trim = Kit.redRock,
		pillars = true,
		rubble = Kit.redRock,
	},
	mine = { light = "lantern", color = "#FFB458", stone = Kit.stone, rubble = Kit.stone },
	lair = { light = "embers", color = "#FF6A2A", stone = BASALT, rubble = BASALT },
	forge = {
		light = "brazier",
		color = "#FF8A2A",
		stone = FORGE,
		trim = { c = "#5E5856", m = "Cobblestone" },
		pillars = true,
		rubble = BASALT,
	},
	ice = { light = "crystal", color = "#7FD8FF", stone = FROST, rubble = ICE_DEEP },
	hold = {
		light = "brazier",
		color = "#7FB8FF",
		stone = FROST,
		trim = { c = "#A8B4C0", m = "Slate" },
		pillars = true,
		rubble = FROST,
	},
	heart = { light = "crystal", color = "#5AF0FF", stone = FROST, rubble = ICE_DEEP },
} :: { [string]: Style }

-- Point of the passage in the mouth's frame: arc length s, `side` studs across (+ the mouth's local +x), and the
-- passage's heading there (degrees in that frame: a piece turned by it has its local z along the passage).
local function place(t: T, s: number, side: number): (number, number, number)
	local x, z = CaveTunnel.beside(t, s, side)
	local m = t.mouth
	local r = math.rad(m.rot)
	local c, sn = math.cos(r), math.sin(r)
	local dx, dz = x - m.x, z - m.z
	return c * dx - sn * dz, sn * dx + c * dz, CaveTunnel.at(t, s).heading
end

-- On a flight of steps: the middle of the step under arc length s (a floor light stands on one step, not over an
-- edge); elsewhere s itself.
local function onStep(t: T, steps: { { number } }, s: number): number
	if #steps == 0 or s < steps[1][1] then
		return s
	end
	for i, st in steps do
		local s1 = if i < #steps then steps[i + 1][1] else math.min(t.len, st[1] + 3)
		if s >= st[1] and s < s1 then
			return (st[1] + s1) / 2
		end
	end
	return s
end

-- Lights ---------------------------------------------------------------------------------------------------------

-- A torch leaning out of an iron sconce, its wall on local +x (`side` 1) or -x (-1) of the frame turned by `yaw`.
local function torch(bp: BP, x: number, y: number, z: number, yaw: number, side: number, color: string)
	bp:push(x, y, z, 0, yaw, 0)
	bp:box(1.5, 0.25, 0.25, side * 0.6, -0.7, 0, o(Kit.iron, "detail", { col = false }))
	bp:box(0.25, 0.25, 1, side * 1.2, -0.7, 0, o(Kit.iron, "fine"))
	bp:add("cyl", 0.5, 0.7, 0.7, 0, -0.7, 0, 0, 0, 90, o(Kit.iron, "detail", { col = false }))
	bp:rbox(0.35, 2.2, 0.35, 0, 0, 0, 0, 0, side * 12, o(Kit.bark, "detail", { col = false }))
	bp:box(0.5, 0.5, 0.5, -side * 0.23, 1.15, 0, {
		c = color,
		m = "Neon",
		lod = "detail",
		col = false,
		tag = "fire",
		jitter = 0,
		fxColor = color,
	})
	bp:pop()
	local lx, lz = Kit.toWorld(x, z, yaw, -side * 0.5, 0)
	bp:light(lx, y + 1.8, lz, color, 18, 1.3, "fire")
end

-- A lantern hanging from an iron arm out of the wall (on local `side` of the frame turned by `yaw`): a cage of glass
-- round a small flame.
local function lantern(bp: BP, x: number, y: number, z: number, yaw: number, side: number, color: string)
	bp:push(x, y, z, 0, yaw, 0)
	bp:box(2.2, 0.25, 0.25, side * 1.1, 2.2, 0, o(Kit.iron, "detail", { col = false }))
	bp:rbox(0.2, 1.6, 0.2, side * 1.6, 1.6, 0, 0, 0, side * 40, o(Kit.iron, "fine"))
	bp:box(0.12, 0.9, 0.12, 0, 1.6, 0, o(Kit.iron, "fine"))
	bp:box(1.3, 0.25, 1.3, 0, 1.05, 0, o(Kit.iron, "detail", { col = false }))
	bp:box(1, 1.4, 1, 0, 0.25, 0, o({ c = "#F2D49A", m = "Glass" }, "detail", { col = false, t = 0.35 }))
	for _, c in { { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } } do
		bp:box(0.14, 1.5, 0.14, c[1] * 0.55, 0.25, c[2] * 0.55, o(Kit.iron, "fine"))
	end
	bp:box(1.3, 0.25, 1.3, 0, -0.55, 0, o(Kit.iron, "detail", { col = false }))
	bp:box(0.3, 0.45, 0.3, 0, 0.1, 0, {
		c = color,
		m = "Neon",
		lod = "detail",
		col = false,
		tag = "candle",
		jitter = 0,
		fxColor = color,
	})
	bp:pop()
	bp:light(x, y + 0.3, z, color, 18, 1.2, "fire")
end

-- A cluster of glowing crystals out of the floor at (x, y, z), `size` studs tall; `pulse` beats with the Heart.
local function crystals(bp: BP, x: number, y: number, z: number, size: number, color: string, pulse: boolean)
	local rng = bp.rng
	local tag = if pulse then "heart" else "glow"
	for k = 1, 6 do
		local h = size * (if k == 1 then 1.3 else rng:float(0.45, 1))
		local w = size * rng:float(0.16, 0.26)
		local a = rng:float(0, math.pi * 2)
		local d = if k == 1 then 0 else size * rng:float(0.2, 0.45)
		bp:rbox(
			w,
			h,
			w,
			x + math.cos(a) * d,
			y + h * 0.4,
			z + math.sin(a) * d,
			if k == 1 then 0 else math.cos(a) * 22,
			rng:float(0, 90),
			if k == 1 then 0 else -math.sin(a) * 22,
			{
				c = color,
				m = "Neon",
				lod = if k <= 2 then "detail" else "fine",
				col = false,
				t = 0.2,
				tag = if k == 1 then tag else nil,
				jitter = 0.04,
			}
		)
	end
	bp:rbox(
		size * 0.8,
		size * 0.25,
		size * 0.7,
		x,
		y + size * 0.05,
		z,
		0,
		rng:float(0, 90),
		0,
		o(ICE_DEEP, "detail", {
			col = false,
			t = 0.15,
		})
	)
	bp:light(x, y + size, z, color, 16 + size * 1.5, 1.2, tag)
end

-- A brazier on three legs with a bed of embers and a tall flame (Kit.brazierFlame), on a stone foot.
local function brazier(bp: BP, x: number, y: number, z: number, color: string, stone: Kit.Swatch)
	bp:add("cyl", 0.6, 2.4, 2.4, x, y + 0.3, z, 0, 0, 90, o(stone, "detail", { col = false }))
	for k = 0, 2 do
		local a = k * math.pi * 2 / 3
		bp:rbox(
			0.3,
			3.2,
			0.3,
			x + math.cos(a) * 0.8,
			y + 2,
			z + math.sin(a) * 0.8,
			math.sin(a) * 10,
			0,
			-math.cos(a) * 10,
			o(Kit.iron, "detail", { col = false })
		)
	end
	bp:add("cyl", 1.1, 2.8, 2.8, x, y + 3.8, z, 0, 0, 90, o(Kit.iron, "detail", { col = false }))
	bp:add("cyl", 0.3, 3.2, 3.2, x, y + 4.35, z, 0, 0, 90, o(Kit.iron, "fine"))
	Kit.brazierFlame(bp, x, y + 4.4, z, 2, color)
end

-- Violet candles on a stone plinth by the wall (the barrow): its back on local `side` of the frame turned by `yaw`.
local function candles(
	bp: BP,
	x: number,
	y: number,
	z: number,
	yaw: number,
	side: number,
	color: string,
	stone: Kit.Swatch
)
	bp:push(x, y, z, 0, yaw, 0)
	bp:box(1.6, 3.4, 1.8, 0, 1.7, 0, o(stone, "detail", { col = false }))
	bp:box(2.2, 0.4, 2.4, 0, 3.6, 0, o(stone, "detail", { col = false }))
	bp:box(1, 0.2, 2.2, side * 0.3, 3.85, 0, o({ c = "#D8CFB0", m = "SmoothPlastic" }, "fine", { t = 0.1 })) -- wax
	Kit.candle(bp, side * 0.4, 3.8, -0.6, 1.1, color)
	Kit.candle(bp, -side * 0.3, 3.8, 0.1, 0.7, color)
	Kit.candle(bp, side * 0.5, 3.8, 0.7, 0.9, color)
	bp:pop()
	bp:light(x, y + 5, z, color, 16, 1.1, "fire")
end

-- Glowing mushrooms in a clump on the floor (the Moss Cave).
local function mushrooms(bp: BP, x: number, y: number, z: number, color: string)
	local rng = bp.rng
	for k = 1, 5 do
		local h = if k == 1 then 2.6 else rng:float(0.7, 1.9)
		local a = rng:float(0, math.pi * 2)
		local d = if k == 1 then 0 else rng:float(0.8, 1.6)
		local px, pz = x + math.cos(a) * d, z + math.sin(a) * d
		bp:box(0.3, h, 0.3, px, y + h / 2, pz, o({ c = "#D8D4C0", m = "SmoothPlastic" }, "fine"))
		bp:add("ball", h * 0.8, h * 0.3, h * 0.8, px, y + h, pz, 0, 0, 0, {
			c = color,
			m = "Neon",
			lod = if k <= 2 then "detail" else "fine",
			col = false,
			t = 0.15,
			tag = if k == 1 then "glow" else nil,
			jitter = 0.05,
		})
	end
	bp:add("ball", 3.6, 0.5, 3, x, y + 0.1, z, 0, rng:float(0, 90), 0, o(MOSS, "detail", { col = false }))
	bp:light(x, y + 2.4, z, color, 14, 1, "glow")
end

-- Glowing cracks in the floor and a scorched patch (the lair).
local function embers(bp: BP, x: number, y: number, z: number, yaw: number, color: string)
	bp:push(x, y, z, 0, yaw, 0)
	bp:add("ball", 4, 0.4, 5, 0, 0, 0, 0, 0, 0, o(SOOT, "detail", { col = false }))
	for k = -1, 1 do
		bp:rbox(0.4, 0.3, 2.2 + (k + 1) * 0.6, k * 0.7, 0.12, k * 1.1, 0, k * 28, 0, {
			c = color,
			m = "Neon",
			lod = "detail",
			col = false,
			tag = if k == 0 then "ember" else nil,
			jitter = 0.05,
		})
	end
	bp:pop()
	bp:light(x, y + 1.5, z, color, 16, 1.4, "fire")
end

-- One light of `style` at floor height `y` of the frame by a wall on local `side` of the frame turned by `yaw`.
local function light(bp: BP, style: Style, x: number, y: number, z: number, yaw: number, side: number, pulse: boolean)
	local kind = style.light
	if kind == "torch" then
		torch(bp, x, y + Tunnel.LIGHT_Y, z, yaw, side, style.color)
	elseif kind == "lantern" then
		lantern(bp, x, y + Tunnel.LIGHT_Y - 1.5, z, yaw, side, style.color)
	elseif kind == "crystal" then
		crystals(bp, x, y, z, 2.8, style.color, pulse)
	elseif kind == "brazier" then
		brazier(bp, x, y, z, style.color, style.stone)
	elseif kind == "candles" then
		candles(bp, x, y, z, yaw, side, style.color, style.stone)
	elseif kind == "mushroom" then
		mushrooms(bp, x, y, z, style.color)
	else
		embers(bp, x, y, z, yaw, style.color)
	end
end

-- How far from a wall a light of `kind` stands (studs from the wall to its middle).
local function offWall(kind: string): number
	if kind == "torch" then
		return 1
	elseif kind == "lantern" then
		return 2
	elseif kind == "candles" then
		return 1.4
	end
	return 2.8
end

-- The passage ------------------------------------------------------------------------------------------------------

-- Built steps of the way down: each from its front edge to the next one's, its top at its own height, as deep as the
-- rise under it; a worn edge on each and a low cheek wall on both sides.
local function steps(bp: BP, t: T, style: Style, list: { { number } })
	if #list == 0 then
		return
	end
	local rise = t.down / #list
	local width = t.w - 2
	local trim = style.trim or style.stone
	for i, st in list do
		local s0 = st[1]
		local s1 = if i < #list then list[i + 1][1] else math.min(t.len, s0 + 3)
		local x, z, yaw = place(t, (s0 + s1) / 2, 0)
		local top = st[2]
		local depth = rise + 0.6
		bp:rbox(width, depth, s1 - s0 + 0.1, x, top - depth / 2, z, 0, yaw, 0, o(style.stone, "shell", { q = false }))
		local ex, ez = place(t, s0 + 0.25, 0)
		bp:rbox(width + 0.1, 0.3, 0.5, ex, top - 0.1, ez, 0, yaw, 0, o(trim, "detail", { col = false }))
		for _, side in { -1, 1 } do
			local cx, cz = place(t, (s0 + s1) / 2, side * (width / 2 + 0.6))
			bp:rbox(
				1.2,
				2.2 + depth,
				s1 - s0 + 0.1,
				cx,
				top + 1.1 - depth / 2,
				cz,
				0,
				yaw,
				0,
				o(trim, "shell", {
					q = false,
				})
			)
		end
	end
end

-- Timber frames between the lanterns, rails on sleepers down the middle (the mine).
local function mineWorks(bp: BP, t: T)
	local wood = Kit.timber
	local s = Tunnel.FIRST_LIGHT + Tunnel.LIGHT_EVERY / 2
	while s < t.len - 2 do
		local x, z, yaw = place(t, s, 0)
		local y = CaveTunnel.floorAt(t, s)
		bp:push(x, y, z, 0, yaw, 0)
		for _, side in { -1, 1 } do
			bp:box(1.2, t.h - 4, 1.2, side * (t.w / 2 - 2), (t.h - 4) / 2, 0, o(wood, "shell", { q = false }))
			bp:rbox(
				0.8,
				4.2,
				0.8,
				side * (t.w / 2 - 3.3),
				t.h - 6,
				0,
				0,
				0,
				-side * 40,
				o(wood, "detail", {
					col = false,
				})
			)
		end
		bp:box(t.w - 2.4, 1.2, 1.4, 0, t.h - 3.6, 0, o(wood, "shell", { q = false }))
		bp:pop()
		s += Tunnel.LIGHT_EVERY
	end
	local prev: { number }? = nil
	s = 2
	while s <= t.len do
		local x, z, yaw = place(t, s, 0)
		local y = CaveTunnel.floorAt(t, s)
		bp:rbox(4, 0.3, 0.8, x, y + 0.15, z, 0, yaw, 0, o(Kit.darkBark, "detail", { col = false }))
		if prev then
			for _, side in { -1, 1 } do
				local ax, az = place(t, prev[1], side * 1.4)
				local bx, bz = place(t, s, side * 1.4)
				bp:beam(ax, prev[2] + 0.42, az, bx, y + 0.42, bz, 0.25, o(Kit.iron, "detail", { col = false }))
			end
		end
		prev = { s, y }
		s += 3
	end
end

-- A root hanging from the roof (Studio 2026-12-08: straight boxes read as planks): three round pieces thinning to the
-- tip, each bent a little further off the last. The pieces' axis is local x: rz 90 + a stands it up, leaning a
-- degrees towards -x, then rx b leans it towards +z.
local function root(bp: BP, x: number, y: number, z: number, l: number)
	local rng = bp.rng
	local d = rng:float(0.55, 0.8)
	local a, b = rng:float(-12, 12), rng:float(-12, 12)
	local seg = l / 3
	for i = 1, 3 do
		local ra, rb = math.rad(a), math.rad(b)
		local vx, vy, vz = -math.sin(ra), math.cos(ra) * math.cos(rb), math.cos(ra) * math.sin(rb)
		bp:add(
			"cyl",
			seg + 0.3,
			d,
			d,
			x - vx * seg / 2,
			y - vy * seg / 2,
			z - vz * seg / 2,
			b,
			0,
			90 + a,
			o(ROOT, if i < 3 then "detail" else "fine", { col = false })
		)
		x, y, z = x - vx * seg, y - vy * seg, z - vz * seg
		d *= 0.68
		a += rng:float(-16, 16)
		b += rng:float(-16, 16)
	end
end

-- Roots hanging from the roof (the burrow), some in pairs.
local function roots(bp: BP, t: T)
	local rng = bp.rng
	local s = 8
	while s < t.len do
		local side = rng:float(-0.6, 0.6) * t.w / 2
		local x, z = place(t, s, side)
		local y = CaveTunnel.floorAt(t, s) + t.h - 1
		root(bp, x, y, z, rng:float(3.5, 6.5))
		if rng:float(0, 1) < 0.5 then
			local x2, z2 = place(t, s + rng:float(-1, 1), side + rng:float(-1.5, 1.5))
			root(bp, x2, y, z2, rng:float(2, 3.5))
		end
		s += rng:float(3, 5.5)
	end
end

-- Icicles hanging from the roof (the ice caves).
local function icicles(bp: BP, t: T)
	local rng = bp.rng
	local s = 10
	while s < t.len do
		local side = rng:float(-0.5, 0.5) * t.w / 2
		local x, z = place(t, s, side)
		local y = CaveTunnel.floorAt(t, s) + t.h - 1
		local l = rng:float(1.5, 3.5)
		bp:add(
			"wedge",
			0.6,
			l,
			0.6,
			x,
			y - l / 2,
			z,
			180,
			rng:float(0, 90),
			0,
			o(ICE, "detail", { col = false, t = 0.2 })
		)
		s += rng:float(2.5, 4.5)
	end
end

-- Glowing seams along the walls (the forge).
local function seams(bp: BP, t: T, color: string)
	for _, side in { -1, 1 } do
		local s = 14
		while s < t.len - 4 do
			local x, z, yaw = place(t, s, side * (t.w / 2 + 0.2))
			local y = CaveTunnel.floorAt(t, s) + 3.5
			bp:rbox(1.2, 0.5, 5, x, y, z, 0, yaw, 0, {
				c = color,
				m = "Neon",
				lod = "detail",
				col = false,
				tag = "forge",
				jitter = 0,
			})
			s += 9
		end
	end
end

-- Banners on the walls between the lights (the hold).
local function banners(bp: BP, t: T)
	local s = Tunnel.FIRST_LIGHT + Tunnel.LIGHT_EVERY / 2
	local side = 1
	while s < t.len - 4 do
		local x, z, yaw = place(t, s, side * (t.w / 2 - 1))
		local y = CaveTunnel.floorAt(t, s) + 9.5
		bp:push(x, y, z, 0, yaw, 0)
		bp:box(0.15, 7, 3, 0, 0, 0, o({ c = "#2C3A5A", m = "Fabric" }, "detail", { col = false, tag = "flag" }))
		bp:box(0.3, 0.3, 3.6, 0, 3.6, 0, o(Kit.iron, "fine"))
		bp:box(0.18, 2.6, 1.2, -side * 0.05, 0.6, 0, o({ c = "#C8D4E0", m = "Fabric" }, "fine"))
		bp:add("wedge", 0.16, 1.2, 1.5, 0, -4.1, 0.75, 180, 0, 0, o({ c = "#2C3A5A", m = "Fabric" }, "fine"))
		bp:add("wedge", 0.16, 1.2, 1.5, 0, -4.1, -0.75, 180, 180, 0, o({ c = "#2C3A5A", m = "Fabric" }, "fine"))
		bp:pop()
		s += Tunnel.LIGHT_EVERY
		side = -side
	end
end

local function passage(t: T, style: Style, y0: number): Build
	local m = t.mouth
	local b = Kit.buildAt(`Tunnel_{t.cave}`, "cave", m.x, y0, m.z, m.rot)
	b.under = true
	local bp = b.bp
	local rng = bp.rng
	local list = CaveTunnel.steps(t)
	-- lights along the walls, alternating
	local s = Tunnel.FIRST_LIGHT
	local side = -1
	while s < t.len - 3 do
		local at = onStep(t, list, s)
		local x, z, yaw = place(t, at, side * (t.w / 2 - offWall(style.light)))
		light(bp, style, x, CaveTunnel.walkAt(t, at), z, yaw, side, t.style == "heart")
		s += Tunnel.LIGHT_EVERY
		side = -side
	end
	steps(bp, t, style, list)
	-- rubble along the walls (not on a flight of steps: its cheek walls stand there)
	local flight = if #list > 0 then { list[1][1] - 2, list[#list][1] + 3 } else nil
	local r = 6
	while r < t.len do
		local sd = if rng:float(0, 1) < 0.5 then -1 else 1
		local size = rng:float(0.8, 1.8)
		if not flight or r < flight[1] or r > flight[2] then
			local x, z = place(t, r, sd * (t.w / 2 - 1.2))
			Kit.rock(bp, x, CaveTunnel.walkAt(t, r) - 0.3, z, size, style.rubble, "detail")
		end
		r += rng:float(5, 9)
	end
	local id = t.style
	if id == "mine" then
		mineWorks(bp, t)
	elseif id == "burrow" then
		roots(bp, t)
	elseif id == "ice" or id == "heart" then
		icicles(bp, t)
	elseif id == "forge" then
		seams(bp, t, style.color)
	elseif id == "hold" then
		banners(bp, t)
	elseif id == "moss" then
		local s2 = 6
		while s2 < t.len do
			local sd = if rng:float(0, 1) < 0.5 then -1 else 1
			local x, z, yaw = place(t, s2, sd * (t.w / 2 - 1.5))
			bp:rbox(
				rng:float(3, 6),
				0.3,
				rng:float(2, 4),
				x,
				CaveTunnel.floorAt(t, s2) + 0.1,
				z,
				0,
				yaw,
				0,
				o(MOSS, "detail", {
					col = false,
				})
			)
			s2 += rng:float(4, 7)
		end
	elseif id == "den" or id == "lair" then
		local s2 = 9
		while s2 < t.len do
			local x, z = place(t, s2, rng:float(-0.4, 0.4) * t.w / 2)
			Kit.bones(bp, x, CaveTunnel.floorAt(t, s2), z, 3)
			s2 += rng:float(9, 14)
		end
	elseif id == "barrow" or id == "crypt" then
		-- burial niches in the walls beside the stairs
		local s2 = list[1] and list[1][1] or 12
		local last = list[#list] and list[#list][1] or t.len
		local sd = 1
		while s2 < last do
			local x, z, yaw = place(t, s2, sd * (t.w / 2 - 0.3))
			local y = CaveTunnel.walkAt(t, s2) + 3.4
			bp:push(x, y, z, 0, yaw, 0)
			bp:box(0.6, 3.2, 4.4, 0, 0, 0, o(Kit.dark, "detail", { col = false }))
			bp:box(1.4, 0.5, 5.4, -sd * 0.3, -1.85, 0, o(style.trim or style.stone, "detail", { col = false }))
			bp:box(1.4, 0.5, 5.4, -sd * 0.3, 1.85, 0, o(style.trim or style.stone, "detail", { col = false }))
			bp:pop()
			local sx, sz = place(t, s2, sd * (t.w / 2 - 1.2))
			Kit.skull(bp, sx, y - 1.55, sz, 0.8, yaw + sd * 90)
			s2 += 7
			sd = -sd
		end
	end
	return b
end

-- The hall ---------------------------------------------------------------------------------------------------------

-- A point of the hall in the portal's frame: `a` degrees from the frame's +x (90 = behind the arch, -90 = the way
-- in), `d` studs from the hall's centre (which lies PORTAL_IN of the radius before the arch).
local function ring(t: T, a: number, d: number): (number, number)
	local cz = -t.hall.r * CaveTunnel.PORTAL_IN
	return math.cos(math.rad(a)) * d, cz + math.sin(math.rad(a)) * d
end

-- How high the hall's dome is `d` studs from its centre (over its floor).
local function domeAt(t: T, d: number): number
	local R = t.hall.r
	return (t.hall.h - R) + math.sqrt(math.max(R * R - d * d, 0))
end

local function hallProps(bp: BP, t: T, style: Style)
	local rng = bp.rng
	local id = t.style
	local R = t.hall.r
	for _, side in { -1, 1 } do
		local x, z = ring(t, if side > 0 then 8 else 172, R - 7)
		if id == "hideout" then
			-- the smugglers' store: crates, barrels and a sack
			for k = 0, 2 do
				bp:rbox(
					2.6,
					2.6,
					2.6,
					x + side * (k % 2) * 1.4,
					1.3 + (if k == 2 then 2.6 else 0),
					z + (k - 1) * 2.8,
					0,
					rng:float(-15, 15),
					0,
					o(Kit.planks, "shell", {
						q = false,
					})
				)
			end
			for k = 0, 1 do
				bp:add(
					"cyl",
					3,
					2.4,
					2.4,
					x + side * 2.6,
					1.5,
					z - 3 + k * 2.8,
					0,
					0,
					90,
					o({ c = "#7A5A3A", m = "Wood" }, "detail", {
						col = false,
					})
				)
				bp:add("cyl", 0.2, 2.5, 2.5, x + side * 2.6, 2.4, z - 3 + k * 2.8, 0, 0, 90, o(Kit.iron, "fine"))
			end
			bp:add("ball", 2.2, 1.6, 1.8, x - side * 1, 0.7, z + 4, 0, 30, 0, o(Kit.cloth, "fine"))
		elseif id == "burrow" then
			-- the goblins' heap of junk
			bp:add("ball", 6, 2.4, 5, x, 0.4, z, 0, 0, 0, o(EARTH, "detail", { col = false }))
			for k = 1, 6 do
				bp:rbox(
					rng:float(1, 3),
					rng:float(0.3, 1.2),
					rng:float(1, 3),
					x + rng:float(-2, 2),
					rng:float(0.6, 1.6),
					z + rng:float(-2, 2),
					rng:float(-30, 30),
					rng:float(0, 180),
					rng:float(-30, 30),
					o(if k % 2 == 0 then Kit.greyPlanks else Kit.rag, "detail", { col = false })
				)
			end
		elseif id == "moss" then
			mushrooms(bp, x, 0, z, style.color)
			bp:add("ball", 8, 0.6, 6, x - side * 2, 0, z + 2, 0, 0, 0, o(MOSS, "detail", { col = false }))
		elseif id == "den" or id == "lair" then
			Kit.bones(bp, x, 0, z, 6)
			bp:add(
				"ball",
				7,
				1.2,
				6,
				x,
				0.2,
				z + 1,
				0,
				0,
				0,
				o(if id == "den" then Kit.fur else SOOT, "detail", {
					col = false,
				})
			)
		elseif id == "mine" then
			-- an ore cart and a heap of ore
			bp:push(x, 0, z, 0, side * 20, 0)
			bp:box(3.4, 2.2, 5, 0, 1.9, 0, o(Kit.greyPlanks, "shell", { q = false }))
			bp:box(2.8, 0.8, 4.4, 0, 3, 0, o({ c = "#7A6A5A", m = "Slate" }, "fine"))
			for _, wx in { -1.8, 1.8 } do
				for _, wz in { -1.6, 1.6 } do
					bp:add("cyl", 0.4, 1.4, 1.4, wx, 0.7, wz, 0, 0, 0, o(Kit.iron, "detail", { col = false }))
				end
			end
			bp:pop()
			Kit.rock(bp, x + side * 1.5, 0, z - 5.5, 1.6, { c = "#7A6A5A", m = "Slate" }, "detail")
			Kit.rock(bp, x + side * 0.5, 0, z - 7.5, 1.1, { c = "#D8DCE4", m = "Metal" }, "detail")
		elseif id == "barrow" or id == "crypt" then
			-- a stone coffin on a plinth
			bp:rbox(3.6, 2.4, 7, x, 1.2, z, 0, 90, 0, o(style.stone, "shell", { q = false }))
			bp:rbox(4.2, 0.6, 7.6, x, 2.7, z, 0, 90, 0, o(style.trim or style.stone, "detail", { col = false }))
			Kit.candle(bp, x - 2.6, 3, z - 1.2, 0.8, style.color)
			Kit.candle(bp, x + 2.6, 3, z + 1.2, 1.1, style.color)
		elseif id == "forge" then
			-- an anvil on a stone block, a quench trough
			bp:box(2.6, 2, 2.6, x, 1, z, o(style.stone, "shell", { q = false }))
			bp:box(3.4, 1, 1.4, x, 2.5, z, o(Kit.iron, "detail", { col = false }))
			bp:rbox(0.8, 0.6, 0.8, x + 1.9, 2.6, z, 0, 0, 30, o(Kit.iron, "fine"))
			bp:box(5, 1.6, 2.4, x - side * 1, 0.8, z - 4.5, o(BASALT, "shell", { q = false }))
			bp:box(
				4.4,
				0.2,
				1.8,
				x - side * 1,
				1.5,
				z - 4.5,
				{ c = "#FF8A2A", m = "Neon", lod = "detail", col = false, tag = "ember", jitter = 0 }
			)
		elseif id == "ice" or id == "heart" then
			crystals(bp, x, 0, z, 4.6, style.color, id == "heart")
		elseif id == "hold" then
			-- a weapon rack with spears and a fallen shield
			bp:push(x, 0, z, 0, 90, 0)
			bp:box(4.8, 0.4, 0.6, 0, 3.6, 0, o(Kit.darkBark, "detail", { col = false }))
			for k = -1, 1 do
				bp:rbox(0.25, 7, 0.25, k * 1.4, 3.5, 0.3, -8, 0, 0, o(Kit.bark, "detail", { col = false }))
				bp:box(0.4, 0.8, 0.12, k * 1.4, 7.2, 0.8, o(Kit.iron, "fine"))
			end
			for _, k in { -2.2, 2.2 } do
				bp:box(0.4, 4, 0.4, k, 2, 0, o(Kit.darkBark, "detail", { col = false }))
			end
			bp:pop()
			bp:rbox(
				0.4,
				3.2,
				3.2,
				x + side * 1.5,
				0.4,
				z - 4.5,
				0,
				rng:float(0, 90),
				82,
				o({ c = "#2C3A5A", m = "Wood" }, "detail", {
					col = false,
				})
			)
		end
	end
end

local function hall(t: T, style: Style, y0: number): Build
	local p = t.portal
	local b = Kit.buildAt(`TunnelHall_{t.cave}`, "cave", p.x, y0 + p.y, p.z, p.rot)
	b.under = true
	b.frames = t.id
	local bp = b.bp
	local rng = bp.rng
	local R = t.hall.r
	-- lights round the wall: two beside the way in, two beside the arch
	local away = offWall(style.light)
	for _, a in { -145, -35, 35, 145 } do
		local x, z = ring(t, a, R - away - (if away < 2.5 then 0.5 else 2))
		-- a wall light's wall is out from the centre: its frame turned so local +x points there
		light(bp, style, x, 0, z, -a, 1, t.style == "heart")
	end
	-- pillars beside the arch, up into the dome
	if style.pillars then
		for _, side in { -1, 1 } do
			local x, z = side * 14, 3.5
			local d = math.sqrt(x * x + (z + R * CaveTunnel.PORTAL_IN) ^ 2)
			local h = domeAt(t, d + 1.8) + 1
			local trim = style.trim or style.stone
			bp:add("cyl", h, 3.2, 3.2, x, h / 2, z, 0, 0, 90, o(style.stone, "shell", { q = true }))
			bp:box(4.4, 1.2, 4.4, x, 0.6, z, o(trim, "detail", { col = false }))
			bp:box(4.2, 0.6, 4.2, x, 1.5, z, o(trim, "fine"))
			bp:box(4.4, 1, 4.4, x, h - 4, z, o(trim, "detail", { col = false }))
		end
	end
	-- rocks along the wall, clear of the way in and the arch
	for _, a in { -50, -130, 10, 170, 60, 120 } do
		local x, z = ring(t, a + rng:float(-6, 6), R - 2)
		Kit.rock(bp, x, -0.3, z, rng:float(1.6, 2.6), style.rubble, "detail")
	end
	hallProps(bp, t, style)
	return b
end

-- The Builds of the walk-in cave behind the portal `id` (Data/Portals) on the ground of `ctx`; nothing for a mouth
-- without a passage.
function Tunnel.dress(ctx: Kit.Ctx, id: string, out: { Build })
	local t = CaveTunnel.get(id)
	if not t then
		return
	end
	local style = Tunnel.STYLES[t.style] or Tunnel.STYLES.den
	local y0 = ctx.ground(t.mouth.x, t.mouth.z)
	table.insert(out, passage(t, style, y0))
	table.insert(out, hall(t, style, y0))
end

-- Every walk-in cave of the map of `ctx`.
function Tunnel.dressMap(ctx: Kit.Ctx, out: { Build })
	for _, t in CaveTunnel.onMap(ctx.map) do
		Tunnel.dress(ctx, t.id, out)
	end
end

-- The way in through the facade of the mouth of passage `id` (Tunnel.opening): half its width and its height.
function Tunnel.gateway(id: string): (number, number)
	local t = CaveTunnel.get(id)
	if not t then
		return CaveTunnel.W / 2 + Tunnel.OPENING_PAD, CaveTunnel.H
	end
	return t.w / 2 + Tunnel.OPENING_PAD, t.h
end

-- The way in through a mouth's facade: the box `sx` x `sy` x `sz` centred at (x, y, z) of a frame standing at the
-- mouth (x across, z into the rock), with the passage of `id` cut out of it: a gap OPENING_PAD wider than the
-- passage on each side, from the box's bottom to the passage's height over the floor (y 0). Without a passage the box
-- is whole.
function Tunnel.opening(
	bp: BP,
	id: string,
	sx: number,
	sy: number,
	sz: number,
	x: number,
	y: number,
	z: number,
	opts: any
)
	local t = CaveTunnel.get(id)
	if not t then
		bp:box(sx, sy, sz, x, y, z, opts)
		return
	end
	local half, height = Tunnel.gateway(id)
	local x0, x1 = x - sx / 2, x + sx / 2
	local y0, y1 = y - sy / 2, y + sy / 2
	if x0 < -half then
		local r = math.min(x1, -half)
		bp:box(r - x0, sy, sz, (x0 + r) / 2, y, z, opts)
	end
	if x1 > half then
		local l = math.max(x0, half)
		bp:box(x1 - l, sy, sz, (l + x1) / 2, y, z, opts)
	end
	local top = math.max(y0, height)
	local l, r = math.max(x0, -half), math.min(x1, half)
	if y1 > top and r > l then
		bp:box(r - l, y1 - top, sz, (l + r) / 2, (top + y1) / 2, z, opts)
	end
end

return Tunnel
