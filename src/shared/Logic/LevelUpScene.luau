--!strict
-- The level-up effects, pure (postac.awans_uklady, 2026-12-23; before it: one burst in five colourings). Every style of
-- Data/Cosmetics `levelup` is a scene of its own with an opening, a climax and an ending; the scene is a list of actors,
-- each a function of the time alone, so the world (Controllers/EffectsController), the wardrobe (Vfx/PreviewFx) and the
-- review frames (tools/postac/awans) draw the same thing: Vfx/LevelUpFx turns the actors into instances.
--
-- The scene's frame: the origin on the ground between the feet, x right, y up, +z towards the camera at the start (the
-- frame keeps that turn, so a picture made to be seen from one side is seen from it). Studs, radians, seconds. A figure
-- is about 6 studs tall: what is big stands over it (y > 6.5), round it (r > 1.7) or behind it (z < 0).
--   solid  a part `pose` moves: "ball"; "rod" (a cylinder along Y); "spike" (two wedges, or `mesh` when it is imported:
--          its point at +Y, sx wide, sy long, sz thick); "slab" (a block)
--   image  a picture facing the camera, never lit: sx x sy, turned by `roll`
--   flat   a picture lying on the ground, sx across, turned by `yaw`
--   band   a glowing ribbon through `count` + 1 points of `node`; without a width direction it faces the camera
--   burst  particles let go at once (`Burst`): numbers of a ParticleEmitter
-- `extra` actors and bursts are left out on a phone, at low quality and in another player's level-up; what makes the
-- style recognisable is never `extra`. `stay`: it stays where the level-up began, the rest follows the character.

local LevelUpScene = {}

-- x, y, z, pitch, yaw, roll (turned roll, then pitch, then yaw), sx, sy, sz, seen (0 hidden .. 1)
export type Pose = (t: number) -> (number, number, number, number, number, number, number, number, number, number)
-- x, y, z, width, seen, and the direction of the width (0, 0, 0 = facing the camera); u = 0..1 along the ribbon
export type Node = (t: number, u: number) -> (number, number, number, number, number, number, number, number)

export type Actor = {
	kind: string, -- "solid" | "image" | "flat" | "band"
	color: string,
	color2: string?, -- band: the colour at its other end
	shape: string?,
	mesh: string?, -- solid: a mesh of Data/VfxMeshes drawn in place of the spike once it is imported
	material: string?, -- solid: Enum.Material, "Neon" by default
	texture: string?, -- Data/VfxTextures; a band without one is an even, crisp ribbon
	emission: number?, -- band: LightEmission (0.4)
	pose: Pose?,
	node: Node?,
	count: number?,
	extra: boolean?,
	stay: boolean?,
}

export type Burst = {
	at: number,
	texture: string,
	color: string,
	color2: string?,
	count: number,
	x: number,
	y: number,
	z: number,
	box: { number }?, -- they start anywhere in it (0.2 each way without it)
	dir: number?, -- 1 up (default), -1 down
	spread: number, -- degrees either way
	speed: { number },
	life: { number },
	rise: number, -- acceleration up
	drag: number?,
	size: { number }, -- at birth and at the end
	seen: { number }, -- 0..1
	spin: number?, -- degrees per second
	extra: boolean?,
	stay: boolean?,
}

export type Scene = {
	style: string,
	seconds: number,
	peak: number, -- the moment of the climax: the light, the icon
	light: { x: number, y: number, z: number, color: string, range: number, brightness: number },
	actors: { Actor },
	bursts: { Burst },
}

export type Look = { style: string, color: string, color2: string }

-- One character at once; the room the wardrobe keeps for the scene (over the ground, to each side).
LevelUpScene.VIEW = table.freeze({ top = 10.6, half = 4.6 })
LevelUpScene.PAUSE = 0.9 -- seconds between two showings while it is tried on
-- docs/zespol/postac/DODATKI.md §2 and Config.Vfx: the most a full scene and a reduced one may hold (tests check it).
LevelUpScene.BUDGET = table.freeze({
	full = table.freeze({ solids = 24, beams = 18, images = 20, flats = 3, particles = 40, emitters = 3 }),
	reduced = table.freeze({ solids = 16, beams = 12, images = 14, flats = 2, particles = 20, emitters = 2 }),
})
LevelUpScene.LIGHT = table.freeze({ range = 12, brightness = 2 })

local PI, TAU = math.pi, math.pi * 2
local sin, cos, rad = math.sin, math.cos, math.rad

local function clamp01(v: number): number
	return math.clamp(v, 0, 1)
end
-- how far `t` is from `a` to `b`: linear, smooth, fast at first, slow at first, a little past the end and back
local function line(a: number, b: number, t: number): number
	return clamp01((t - a) / (b - a))
end
local function ease(a: number, b: number, t: number): number
	local u = line(a, b, t)
	return u * u * (3 - 2 * u)
end
local function out(a: number, b: number, t: number): number
	local u = 1 - line(a, b, t)
	return 1 - u * u * u
end
local function into(a: number, b: number, t: number): number
	local u = line(a, b, t)
	return u * u
end
local function spring(a: number, b: number, t: number): number
	local u = line(a, b, t) - 1
	return if t <= a then 0 else 1 + 2.7 * u * u * u + 1.7 * u * u
end
local function mix(a: number, b: number, u: number): number
	return a + (b - a) * u
end
-- shown from `a` (in over `fade`) to `b` (out over `away` before it)
local function shown(a: number, fade: number, b: number, away: number, t: number): number
	return line(a, a + fade, t) * (1 - line(b - away, b, t))
end
-- a number of 0..1 that is always the same for the same place in a list
local function hash(i: number, k: number): number
	local v = sin(i * 127.1 + k * 311.7) * 43758.5453
	return v - math.floor(v)
end

local WHITE = "#FFFFFF"

type Make = (c1: string, c2: string) -> Scene
local scenes: { [string]: Make } = {}

local function begin(style: string, seconds: number, peak: number, y: number, color: string): Scene
	local light = { x = 0, y = y, z = 0, color = color, range = 12, brightness = 1.8 }
	return { style = style, seconds = seconds, peak = peak, light = light, actors = {}, bursts = {} }
end

-- A ground picture opening from the feet to `size`, shown until `gone`, turning.
local function ground(
	s: Scene,
	texture: string,
	color: string,
	size: number,
	from: number,
	open: number,
	gone: number,
	seen: number,
	turn: number?,
	extra: boolean?
)
	table.insert(s.actors, {
		kind = "flat",
		texture = texture,
		color = color,
		stay = true,
		extra = extra,
		pose = function(t)
			local d = size * (0.15 + 0.85 * out(from, open, t))
			return 0, 0.06, 0, 0, (turn or 0) * (t - from), 0, d, d, 0, seen * shown(from, 0.08, gone, 0.45, t)
		end,
	})
end

-- A picture that swells in and out at one place: a flash of a small thing, never of the whole screen.
local function gleam(
	s: Scene,
	texture: string,
	color: string,
	x: number,
	y: number,
	z: number,
	size: number,
	at: number,
	long: number,
	extra: boolean?
)
	table.insert(s.actors, {
		kind = "image",
		texture = texture,
		color = color,
		extra = extra,
		pose = function(t)
			local u = line(at, at + long, t)
			local k = size * sin(PI * u ^ 0.6)
			return x,
				y,
				z,
				0,
				0,
				0.6 * u,
				k,
				k,
				0,
				if u <= 0 or u >= 1 then 0 elseif texture == "glow" then 0.55 else 0.95
		end,
	})
end

-- 1. Nothing worn: three arrowheads of light climb over the head ----------------------------------------------------
scenes.herald = function(c1, c2)
	local s = begin("herald", 1.8, 0.75, 7.5, c1)
	-- a thread of light drops from above and strikes the ground
	table.insert(s.actors, {
		kind = "band",
		texture = "bandSoft",
		color = c1,
		color2 = c2,
		count = 1,
		node = function(t, u)
			local low = 13 * (1 - into(0, 0.2, t))
			local y = mix(low, 13, u)
			return 0,
				y,
				-0.8,
				1.3 * (1 - 0.6 * line(0.2, 0.8, t)),
				0.8 * shown(0, 0.05, 0.85, 0.5, t) * (1 - u),
				0,
				0,
				0
		end,
	})
	ground(s, "ring", c1, 8, 0.2, 0.75, 0.9, 0.9)
	for i = 0, 2 do
		for _, side in { -1, 1 } do
			local from = 0.28 + i * 0.13
			table.insert(s.actors, {
				kind = "solid",
				shape = "spike",
				color = if i == 1 then c2 else c1,
				pose = function(t)
					local up = spring(from, from + 0.35, t)
					local y = 5.2 + (2.2 + i * 0.95) * up + 0.8 * into(1.25, 1.8, t)
					local k = up * (1 - ease(1.25 + i * 0.1, 1.55 + i * 0.12, t))
					-- its thick end at the top of the arrowhead, its point out and down
					local long = (1.75 - 0.2 * i) * k
					local roll = side * -rad(122)
					return side * long * 0.42,
						y - long * 0.26,
						-0.3,
						0,
						0,
						roll,
						0.5 * k,
						long,
						0.16,
						math.min(1, k * 1.5)
				end,
			})
		end
	end
	table.insert(s.bursts, {
		at = 0.22,
		texture = "star",
		color = c2,
		count = 12,
		x = 0,
		y = 0.4,
		z = 0,
		box = { 3, 0.2, 3 },
		spread = 25,
		speed = { 5, 9 },
		life = { 0.6, 1.1 },
		rise = -3,
		size = { 0.45, 0 },
		seen = { 1, 0.4 },
	})
	return s
end

-- 2. Radiance: a line of dawn on the ground, the sun rises behind the back, its rays open like a fan ----------------
scenes.sunrise = function(c1, c2)
	local s = begin("sunrise", 2.3, 1.05, 8, c2)
	local SUN = 8.1
	local function height(t: number): number
		return mix(0.2, SUN, ease(0.18, 0.62, t)) + 0.9 * into(1.6, 2.3, t)
	end
	table.insert(s.actors, {
		kind = "band",
		texture = "bandSoft",
		color = c2,
		count = 2,
		node = function(t, u)
			local wide = 5 * out(0, 0.25, t) * (1 - ease(0.3, 0.6, t))
			local a = 1 - math.abs(2 * u - 1)
			return mix(-wide, wide, u), 0.25, -1, 0.9, 0.95 * a * shown(0, 0.08, 0.62, 0.2, t), 0, 0, 0
		end,
	})
	for i = 0, 12 do
		local k = (i - 6) / 6
		local long = if i % 2 == 0 then 2.5 else 1.6
		table.insert(s.actors, {
			kind = "solid",
			shape = "spike",
			color = if i % 2 == 0 then c2 else c1,
			extra = i % 2 == 1,
			pose = function(t)
				local open = spring(0.56, 0.95, t)
				local fly = into(1.5, 2.15, t)
				local a = k * rad(112) * open + 0.05 * sin(t * 2.2)
				local r = 1.35 + 3.2 * fly
				local l = long * math.min(1, open * 1.3) * (1 - fly)
				local x, y = sin(a) * (r + l / 2), cos(a) * (r + l / 2)
				return x, height(t) + y, -0.9, 0, 0, -a, 0.42, l, 0.1, if t < 0.56 then 0 else 1 - fly
			end,
		})
	end
	for i, row in { { 5.2, 0.55, c2 }, { 2.5, 1, c1 } } :: { { any } } do
		table.insert(s.actors, {
			kind = "image",
			texture = "glow",
			color = row[3],
			pose = function(t)
				local d = row[1] * mix(0.45, 1, ease(0.3, 0.95, t)) * (1 - 0.7 * into(1.6, 2.3, t))
				return 0, height(t), -1.1 + 0.05 * i, 0, 0, 0, d, d, 0, row[2] * shown(0.15, 0.15, 2.3, 0.5, t)
			end,
		})
	end
	table.insert(s.actors, {
		kind = "image",
		texture = "ring",
		color = c2,
		pose = function(t)
			local d = 2.75 * spring(0.5, 0.8, t)
			return 0, height(t), -0.85, 0, 0, 0, d, d, 0, shown(0.5, 0.1, 2.1, 0.5, t)
		end,
	})
	table.insert(s.bursts, {
		at = 0.95,
		texture = "spark",
		color = c2,
		count = 18,
		x = 0,
		y = SUN,
		z = -0.8,
		box = { 3.4, 1.6, 0.4 },
		spread = 180,
		speed = { 1, 3 },
		life = { 0.8, 1.3 },
		rise = -5,
		drag = 1,
		size = { 0.6, 0.15 },
		seen = { 1, 0 },
	})
	return s
end

-- 3. Runes: a circle is drawn, six carved stones rise out of it, close into a ring over the head and answer ----------
scenes.runes = function(c1, c2)
	local s = begin("runes", 2.4, 1.32, 8, c1)
	ground(s, "magicCircle", c1, 8.6, 0, 0.35, 1.5, 0.95, 0.9)
	for i = 0, 5 do
		local lit = 0.55 + i * 0.1
		local function place(t: number): (number, number, number, number, number)
			local up = ease(0.35 + i * 0.05, 1.1 + i * 0.03, t)
			local gone = into(1.75, 2.4, t)
			local a = i * TAU / 6 + 3.4 * up + 0.35 * t
			local r = mix(3.4, 2.5, up) + 2.2 * gone
			local y = mix(-0.9, 1, out(0.2 + i * 0.04, 0.45 + i * 0.04, t)) + 7 * up + 1.2 * gone
			return cos(a) * r, y, sin(a) * r, a, 1 - gone
		end
		table.insert(s.actors, {
			kind = "solid",
			shape = "slab",
			color = "#5A6474",
			material = "Slate",
			pose = function(t)
				local x, y, z, a, k = place(t)
				local seen = if t < 0.2 then 0 else math.min(1, k * 1.6)
				return x, y, z, 0.12 * sin(a), cos(a) * 0.7, 0.1 * sin(a * 2 + i), 0.95 * k, 1.5 * k, 0.26 * k, seen
			end,
		})
		table.insert(s.actors, {
			kind = "solid",
			shape = "spike",
			color = "#5A6474",
			material = "Slate",
			pose = function(t)
				local x, y, z, a, k = place(t)
				local seen = if t < 0.2 then 0 else math.min(1, k * 1.6)
				local roll = 0.1 * sin(a * 2 + i)
				local up = 0.98 * k -- the stone's pointed head
				return x - sin(roll) * up,
					y + cos(roll) * up,
					z,
					0.12 * sin(a),
					cos(a) * 0.7,
					roll,
					0.95 * k,
					0.5 * k,
					0.26 * k,
					seen
			end,
		})
		table.insert(s.actors, {
			kind = "image",
			texture = "runeSign",
			color = c1,
			color2 = c2,
			pose = function(t)
				local x, y, z, _, k = place(t)
				local on = 0.35 * line(0.3, 0.5, t) + 0.65 * line(lit, lit + 0.12, t)
				local d = 1.15 * k * (1 + 0.45 * sin(PI * line(1.22, 1.6, t)))
				return x, y + 0.08, z + 0.2, 0, 0, if i % 2 == 0 then 0 else PI, d, d, 0, on * math.min(1, k * 1.5)
			end,
		})
	end
	-- the ring answers: light falls through it on the character
	table.insert(s.actors, {
		kind = "band",
		texture = "bandSoft",
		color = c1,
		color2 = c2,
		count = 1,
		node = function(t, u)
			local low = mix(8.6, 0.1, out(1.22, 1.42, t))
			return 0, mix(low, 8.6, u), -0.9, mix(3.6, 2.6, u), 0.5 * shown(1.22, 0.06, 1.95, 0.5, t), 0, 0, 0
		end,
	})
	gleam(s, "hitStar", c2, 0, 8.2, 0, 3, 1.22, 0.45)
	table.insert(s.bursts, {
		at = 0.3,
		texture = "dust",
		color = "#8A94A4",
		count = 10,
		x = 0,
		y = 0.3,
		z = 0,
		box = { 7, 0.2, 7 },
		spread = 40,
		speed = { 1, 3 },
		life = { 0.5, 0.9 },
		rise = 0,
		drag = 2,
		size = { 0.8, 1.6 },
		seen = { 0.5, 0 },
		extra = true,
		stay = true,
	})
	table.insert(s.bursts, {
		at = 1.28,
		texture = "spark",
		color = c1,
		count = 16,
		x = 0,
		y = 8,
		z = 0,
		box = { 4.6, 0.3, 4.6 },
		spread = 60,
		speed = { 2, 5 },
		life = { 0.5, 0.9 },
		rise = -6,
		size = { 0.5, 0.1 },
		seen = { 1, 0 },
	})
	return s
end

-- 4. Embers: the ground cracks and glows, then throws up a fountain of burning stones -------------------------------
scenes.eruption = function(c1, c2)
	local s = begin("eruption", 2.3, 0.98, 4, c1)
	ground(s, "glow", c1, 7, 0, 0.45, 2, 0.6)
	ground(s, "cracks", c2, 8.5, 0, 0.42, 2.3, 1)
	-- a plume behind the back, tongue after tongue, over the head
	for i = 0, 5 do
		local from = 0.44 + i * 0.09
		table.insert(s.actors, {
			kind = "image",
			texture = "flame",
			color = if i % 3 == 0 then "#D8401C" elseif i % 3 == 1 then c1 else c2,
			extra = i == 1 or i == 4,
			pose = function(t)
				local u = line(from, from + 0.8, t)
				local d = mix(2, 5.6 - 0.45 * i, out(from, from + 0.35, t))
					* (1 - 0.6 * into(from + 0.3, from + 0.8, t))
				return 1.1 * sin(i * 2.4) + 0.25 * sin(t * 11 + i),
					1.2 + 7.6 * out(from, from + 0.8, t),
					-1.6 + 0.06 * i,
					0,
					0,
					0.14 * sin(t * 13 + i * 2) - 0.12 * sin(i * 2.4),
					d * 0.8,
					d * 1.35,
					0,
					if u > 0 and u < 1 then 0.95 * math.min(1, (1 - u) * 2.5) else 0
			end,
		})
	end
	-- the stones: dark, burning, thrown up and out, tumbling, falling in a ring round the character
	local G = 30
	for i = 0, 7 do
		local a = i * TAU / 8 + 0.5 * hash(i, 1)
		local away = 2.4 + 1.1 * hash(i, 2)
		local up = 20 + 3 * hash(i, 3)
		local from = 0.44 + 0.03 * i
		local extra = i % 2 == 1
		local size = 0.62 + 0.4 * hash(i, 4)
		local function where(t: number): (number, number, number, number)
			local age = math.max(0, t - from)
			return cos(a) * away * (0.35 + age), up * age - G * age * age / 2, sin(a) * away * (0.35 + age) - 0.4, age
		end
		table.insert(s.actors, {
			kind = "solid",
			shape = if i % 2 == 0 then "slab" else "spike",
			color = "#4A2E26",
			material = "Slate",
			extra = extra,
			stay = true,
			pose = function(t)
				local x, y, z, age = where(t)
				return x,
					y,
					z,
					age * (5 + i),
					i,
					age * 4 + i,
					size,
					size * 0.8,
					size * 0.7,
					if age > 0 and y > 0 then 1 else 0
			end,
		})
		-- the fire on it, licking away from where it flies
		table.insert(s.actors, {
			kind = "image",
			texture = "flame",
			color = if i % 3 == 0 then c2 else c1,
			extra = extra,
			stay = true,
			pose = function(t)
				local x, y, z, age = where(t)
				local rising = clamp01((up - G * age) / 6 + 0.5)
				local d = size * (2.1 + 0.25 * sin(23 * t + i))
				return x,
					y + d * 0.55 * (1 - 2 * rising),
					z - 0.4,
					0,
					0,
					PI * rising,
					d * 0.95,
					d * 1.5,
					0,
					if age > 0 and y > 0 then 0.9 else 0
			end,
		})
		table.insert(s.actors, {
			kind = "band",
			texture = "bandSoft",
			color = c2,
			color2 = c1,
			count = 2,
			extra = extra,
			stay = true,
			node = function(t, u)
				local x, y, z = where(t - 0.17 * u)
				local _, now, _, age = where(t)
				local seen = if age > 0 and now > 0 then 0.8 * (1 - u) else 0
				return x, math.max(0, y), z, mix(1.05, 0.25, u), seen, 0, 0, 0
			end,
		})
	end
	table.insert(s.bursts, {
		at = 0.42,
		texture = "spark",
		color = c2,
		color2 = c1,
		count = 22,
		x = 0,
		y = 0.3,
		z = 0,
		box = { 4, 0.2, 4 },
		spread = 28,
		speed = { 9, 18 },
		life = { 0.7, 1.3 },
		rise = -10,
		drag = 0.6,
		size = { 0.7, 0.1 },
		seen = { 1, 0.2 },
		stay = true,
	})
	table.insert(s.bursts, {
		at = 1.35,
		texture = "smoke",
		color = "#4A3E3A",
		count = 6,
		x = 0,
		y = 0.4,
		z = 0,
		box = { 5, 0.2, 5 },
		spread = 15,
		speed = { 0.6, 1.4 },
		life = { 0.7, 0.9 },
		rise = 0.5,
		size = { 1, 2 },
		seen = { 0.3, 0 },
		extra = true,
		stay = true,
	})
	return s
end

-- 5. Frost: crystals burst out of the ground, close into a crown over the head, the crown cracks to dust ------------
scenes.icecrown = function(c1, c2)
	local s = begin("icecrown", 2.3, 1.2, 8, c1)
	ground(s, "frostStar", c1, 7.6, 0, 0.35, 1.5, 0.85)
	for i = 0, 6 do
		local a = i * TAU / 7 + 0.3
		local long = if i % 2 == 0 then 3.1 else 2.2
		local from = 0.24 + i * 0.045
		table.insert(s.actors, {
			kind = "solid",
			shape = "spike",
			mesh = "lu_crystal",
			color = if i % 2 == 0 then c1 else c2,
			material = "SmoothPlastic",
			pose = function(t)
				local grow = spring(from, from + 0.2, t)
				local up = ease(0.78, 1.15, t)
				local r = mix(2.9, 1.75, up)
				local turn = a + 1.1 * up
				local l = long * grow * mix(1, 0.86, up)
				local lean = mix(rad(24), rad(17), up)
				local y = mix(0, 6.7, up) + cos(lean) * l / 2 - 0.15
				local x = sin(turn) * (r + sin(lean) * l / 2)
				local z = cos(turn) * (r + sin(lean) * l / 2)
				return x, y, z, lean, turn, 0, 0.95 * grow, l, 0.7 * grow, if t < from or t > 1.55 then 0 else 0.92
			end,
		})
		-- each breaks in two that fly apart
		for k = 0, 1 do
			table.insert(s.actors, {
				kind = "solid",
				shape = "spike",
				color = if k == 0 then c2 else c1,
				extra = k == 1,
				pose = function(t)
					local age = math.max(0, t - 1.55)
					local turn = a + 1.1 + (k - 0.5) * 0.5
					local fast = 4.5 + 3 * hash(i, k + 5)
					local r = 2.2 + fast * age
					local y = 7.4 + k * 1.1 + (3.5 + 2 * k) * age - 13 * age * age
					local d = 0.4 * (1 - into(1.9, 2.3, t))
					return sin(turn) * r,
						y,
						cos(turn) * r,
						0.5 + 7 * age * (0.5 + hash(i, k)),
						turn,
						5 * age,
						d,
						2.6 * d,
						d * 0.7,
						if age > 0 then 0.95 else 0
				end,
			})
		end
	end
	-- a gleam runs round the crown
	for i = 0, 2 do
		local a = i * TAU / 3 + 1.7
		gleam(s, "star", WHITE, sin(a) * 2.5, 9.2, cos(a) * 2.5, 1.9, 1.12 + i * 0.12, 0.3, i > 0)
	end
	table.insert(s.bursts, {
		at = 0.26,
		texture = "snowflake",
		color = c2,
		count = 14,
		x = 0,
		y = 0.3,
		z = 0,
		box = { 6, 0.2, 6 },
		spread = 30,
		speed = { 3, 7 },
		life = { 0.6, 1 },
		rise = -5,
		drag = 1,
		size = { 0.6, 0.2 },
		seen = { 0.95, 0 },
		spin = 120,
		stay = true,
	})
	table.insert(s.bursts, {
		at = 1.55,
		texture = "iceShard",
		color = c1,
		count = 22,
		x = 0,
		y = 8,
		z = 0,
		box = { 4, 2.2, 4 },
		spread = 180,
		speed = { 1.5, 5 },
		life = { 0.4, 0.75 },
		rise = -9,
		drag = 1,
		size = { 0.6, 0.15 },
		seen = { 1, 0 },
		spin = 260,
	})
	return s
end

-- 6. Trophy pillar: arrows strike round the feet, antlers of gold grow over the head, a green light on every tip ----
scenes.antlers = function(c1, c2)
	local s = begin("antlers", 2.4, 1.15, 8.5, c1)
	ground(s, "ring", c1, 6.4, 0.16, 0.5, 0.8, 0.8)
	for i = 0, 4 do
		local a = i * TAU / 5 + 0.62
		local hit = 0.12 + i * 0.05
		local lean = rad(14 + 6 * hash(i, 1))
		for k = 0, 1 do
			-- the shaft, then the feathers at its top
			table.insert(s.actors, {
				kind = "solid",
				shape = if k == 0 then "rod" else "spike",
				color = if k == 0 then "#7A5A38" else "#F3E3B8",
				material = if k == 0 then "Wood" else nil,
				stay = true,
				pose = function(t)
					local drop = 9 * (1 - into(hit - 0.12, hit, t))
					local shake = 0.09
						* sin(60 * (t - hit))
						* (1 - line(hit, hit + 0.35, t))
						* (if t > hit then 1 else 0)
					local l = lean + shake
					local d = if k == 0 then 0.95 else 2.05
					local r = 2.6 + sin(l) * (d + drop)
					local seen = shown(hit - 0.12, 0.04, 2.05, 0.4, t)
					local pitch = if k == 0 then l else l + PI
					local wide = if k == 0 then 0.13 else 0.42
					return sin(a) * r,
						cos(l) * (d + drop) - 0.1,
						cos(a) * r,
						pitch,
						a,
						0,
						wide,
						if k == 0 then 2.3 else 0.95,
						if k == 0 then 0.13 else 0.08,
						seen
				end,
			})
		end
	end
	-- the right antler's beam, as points, and its tines (where on it, which way, how long); the left one mirrors it
	local BEAM = { { 0.35, 6.45 }, { 1.0, 6.95 }, { 1.95, 7.5 }, { 2.75, 8.4 }, { 2.95, 9.5 }, { 2.45, 10.4 } }
	local function on(u: number): (number, number)
		local k = clamp01(u) * (#BEAM - 1)
		local i = math.min(math.floor(k), #BEAM - 2)
		local f = k - i
		local p0, p1, p2, p3 = BEAM[math.max(1, i)], BEAM[i + 1], BEAM[i + 2], BEAM[math.min(#BEAM, i + 3)]
		local function curve(c: number): number
			return 0.5
				* (
					2 * p1[c]
					+ (p2[c] - p0[c]) * f
					+ (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * f * f
					+ (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * f * f * f
				)
		end
		return curve(1), curve(2)
	end
	local TINES = { { 0.16, 0.25, 1.35 }, { 0.42, -0.1, 1.75 }, { 0.64, -0.35, 1.6 }, { 0.8, 1.25, 0.95 } }
	local function lift(t: number): number
		return 0.25 * sin(1.6 * t) * 0.3 + 0.9 * into(1.75, 2.4, t)
	end
	for _, side in { -1, 1 } do
		table.insert(s.actors, {
			kind = "band",
			color = "#9A6E2A",
			color2 = c1,
			emission = 0.15,
			count = 5,
			node = function(t, u)
				local g = ease(0.42, 0.98, t)
				local x, y = on(u * g)
				return side * x,
					y + lift(t),
					-0.35,
					mix(0.5, 0.12, u) * math.min(1, g * 3),
					shown(0.42, 0.05, 2.35, 0.55, t),
					0,
					0,
					0
			end,
		})
		for i, tine in TINES do
			local from = 0.42 + 0.56 * tine[1]
			local x0, y0 = on(tine[1])
			table.insert(s.actors, {
				kind = "band",
				extra = i % 2 == 0,
				color = "#B98A38",
				color2 = c1,
				emission = 0.15,
				count = 1,
				node = function(t, u)
					local l = tine[3] * out(from, from + 0.3, t) * u
					local bend = tine[2] - 0.35 * u
					return side * (x0 + sin(bend) * l),
						y0 + cos(bend) * l + lift(t),
						-0.33,
						mix(0.36, 0.03, u),
						if t < from then 0 else shown(from, 0.03, 2.35, 0.55, t),
						0,
						0,
						0
				end,
			})
			local bend = tine[2] - 0.35
			gleam(
				s,
				"star",
				c2,
				side * (x0 + sin(bend) * tine[3]),
				y0 + cos(bend) * tine[3] + 0.05,
				0,
				1.5,
				0.95 + 0.09 * i,
				0.5,
				i == 4
			)
		end
	end
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = c1,
		pose = function(t)
			return 0, 8.4 + lift(t), -0.9, 0, 0, 0, 6.6, 5, 0, 0.24 * shown(0.6, 0.4, 2.3, 0.7, t)
		end,
	})
	table.insert(s.bursts, {
		at = 1.75,
		texture = "leaf",
		color = c1,
		color2 = c2,
		count = 16,
		x = 0,
		y = 8.6,
		z = -0.3,
		box = { 5.4, 2.4, 0.4 },
		spread = 180,
		speed = { 0.5, 1.6 },
		life = { 0.5, 0.65 },
		rise = -6,
		drag = 1,
		size = { 0.55, 0.4 },
		seen = { 1, 0 },
		spin = 160,
	})
	return s
end

-- 7. The gatherer's ring: vines climb round the body, a flower opens over the head, its petals fall ------------------
scenes.bloom = function(c1, c2)
	local s = begin("bloom", 2.4, 1.3, 8, c2)
	ground(s, "ring", c1, 6.2, 0, 0.35, 1.1, 0.8)
	local TOP = 7.9
	local function vine(k: number, u: number): (number, number, number)
		local a = k * TAU / 3 + 1.15 * TAU * u
		local r = mix(2.7, 1.9, u) * (1 - 0.92 * into(0.78, 1, u))
		return cos(a) * r, 0.05 + (TOP - 0.7) * u ^ 1.15, sin(a) * r
	end
	for k = 0, 2 do
		table.insert(s.actors, {
			kind = "band",
			color = "#3E7A3A",
			color2 = c1,
			emission = 0.1,
			count = 6,
			extra = k == 2,
			node = function(t, u)
				local g = ease(0.05, 0.92, t)
				local x, y, z = vine(k, u * g)
				return x, y, z, mix(0.27, 0.07, u) * math.min(1, g * 4), shown(0.05, 0.05, 2.1, 0.5, t), 0, 0, 0
			end,
		})
		for i = 1, 3 do
			local u = 0.2 + 0.2 * i + 0.04 * k
			local x, y, z = vine(k, u)
			local from = 0.05 + 0.87 * (0.12 + 0.76 * u)
			table.insert(s.actors, {
				kind = "image",
				texture = "leafOne",
				color = if i % 2 == 0 then "#5FA856" else c1,
				extra = k == 2 or i == 2,
				pose = function(t)
					local d = 0.95 * spring(from, from + 0.28, t)
					local fall = into(1.7 + 0.08 * i, 2.4, t)
					local way = if x >= 0 then 1 else -1
					return x * (1 + 0.16 * line(from, from + 0.3, t)) + 0.4 * fall * sin(t * 6 + i),
						y - 2.6 * fall,
						z,
						0,
						0,
						-way * 1.1 + fall * 2.2 * way,
						d * 0.75,
						d,
						0,
						if t < from then 0 else 1 - into(2, 2.4, t)
				end,
			})
		end
	end
	-- the flower, seen from the side like a lotus: a bud that opens, the long petals behind, the pale ones in front
	local HEART = TOP - 0.75
	local ROWS = {
		{ long = 3, color = "#EFA94E", edge = "#D98A3C", at = { -58, -29, 0, 29, 58 } },
		{ long = 2.3, color = "#FFF0C2", edge = "#F7D68A", at = { -84, 84, -40, 40, 0 } },
	}
	for row, r in ROWS do
		for i, deg in r.at do
			local a = rad(deg)
			local side = math.abs(deg) > 50
			table.insert(s.actors, {
				kind = "image",
				texture = "petal",
				color = if side then r.edge else r.color,
				pose = function(t)
					local open = spring(0.92 + 0.1 * row, 1.3 + 0.1 * row, t)
					local go = into(1.68 + 0.05 * i, 2.4, t)
					local long = r.long * mix(0.45, 1, open) * (if side then 0.85 else 1)
					local turn = a * mix(0.12, 1, open) + 0.05 * sin(t * 3 + i) * open
					-- the picture's point is its foot: it stands in the heart
					local x, y = sin(turn) * long * 0.5, cos(turn) * long * 0.5
					return x * (1 + 1.3 * go) + 0.5 * go * sin(5 * t + i),
						HEART + y - 3.4 * go,
						-0.5 + 0.12 * row + 0.015 * i,
						0,
						0,
						-turn + 1.6 * go * (if x > 0 then 1 else -1),
						long * mix(0.3, 0.62, open),
						long,
						0,
						if t < 0.82 then 0 else line(0.82, 0.92, t) * (1 - into(2, 2.4, t))
				end,
			})
		end
	end
	gleam(s, "glow", "#FFC84A", 0, TOP, -0.9, 5.5, 1, 1.1, true)
	table.insert(s.bursts, {
		at = 1.25,
		texture = "spark",
		color = c2,
		count = 16,
		x = 0,
		y = TOP,
		z = 0,
		box = { 1.6, 1.6, 0.4 },
		spread = 180,
		speed = { 2, 5 },
		life = { 0.6, 1.1 },
		rise = -3,
		drag = 1.5,
		size = { 0.45, 0.1 },
		seen = { 1, 0 },
	})
	return s
end

-- 8. The streak's flame: twelve fires light one after another like the hours, the ring lifts and becomes one flame ---
scenes.flamewheel = function(c1, c2)
	local s = begin("flamewheel", 2.4, 1.4, 8, c1)
	ground(s, "ring", c2, 7.6, 0, 0.3, 1.1, 0.75)
	for i = 0, 11 do
		local lit = 0.04 + i * 0.052
		table.insert(s.actors, {
			kind = "image",
			texture = "flame",
			color = if i % 3 == 0 then c1 else c2,
			extra = i % 3 == 2,
			pose = function(t)
				local up = ease(0.72, 1.25, t)
				local a = i * TAU / 12 + 4.4 * up * up
				local r = 3.4 * (1 - up)
				local d = 1.25 * spring(lit, lit + 0.2, t) * mix(1, 0.75, up) * (1 + 0.1 * sin(17 * t + i * 2))
				return sin(a) * r,
					0.62 * d + 7.4 * up * up,
					cos(a) * r,
					0,
					0,
					0.1 * sin(11 * t + i),
					d * 0.8,
					d * 1.3,
					0,
					if t < lit or t > 1.3 then 0 else 0.95
			end,
		})
	end
	-- the one flame: three tongues, the hottest in front
	for i, row in { { 4.6, c2, 0.85 }, { 3.5, c1, 0.95 }, { 1.9, "#FFF0C8", 1 } } :: { { any } } do
		table.insert(s.actors, {
			kind = "image",
			texture = "flame",
			color = row[2],
			pose = function(t)
				local grow = spring(1.16, 1.42, t)
				local gone = into(1.85, 2.4, t)
				local d = row[1] * grow * (1 - 0.75 * gone) * (1 + 0.05 * sin(19 * t + i * 1.7))
				local y = 7.3 + d * 0.42 + 1.9 * gone - 0.15 * i
				return 0.08 * sin(9 * t + i),
					y,
					-0.6 + 0.08 * i,
					0,
					0,
					0.05 * sin(13 * t + i * 2),
					d * 0.72,
					d,
					0,
					if t < 1.16 then 0 else row[3] * (1 - gone)
			end,
		})
	end
	gleam(s, "glow", c1, 0, 8.6, -1, 7, 1.18, 0.9)
	table.insert(s.bursts, {
		at = 1.2,
		texture = "spark",
		color = c1,
		color2 = c2,
		count = 24,
		x = 0,
		y = 7.8,
		z = 0,
		spread = 180,
		speed = { 5, 11 },
		life = { 0.5, 1 },
		rise = -7,
		drag = 1.6,
		size = { 0.7, 0.1 },
		seen = { 1, 0.1 },
	})
	return s
end

-- 9. Hoarfrost: a great snowflake grows on the ground, rises behind the back and turns over the head -----------------
scenes.hoarfrost = function(c1, c2)
	local s = begin("hoarfrost", 2.4, 1.3, 8, c1)
	ground(s, "frostStar", c1, 9, 0, 0.55, 1.15, 1, 0.5)
	-- needles of ice at the ends of its arms
	for i = 0, 5 do
		local a = i * TAU / 6 + 0.27
		local from = 0.36 + 0.03 * i
		table.insert(s.actors, {
			kind = "solid",
			shape = "spike",
			mesh = "lu_crystal",
			color = c2,
			material = "SmoothPlastic",
			stay = true,
			pose = function(t)
				local k = spring(from, from + 0.22, t) * (1 - ease(1.7, 2.1, t))
				local l = (1.5 + 0.6 * (i % 2)) * k
				return sin(a) * 4, l * 0.45, cos(a) * 4, 0.2, a, 0, 0.42 * k, l, 0.42 * k, if t < from then 0 else 0.92
			end,
		})
	end
	local function height(t: number): number
		return mix(0.6, 8.2, ease(0.55, 1.12, t)) + 0.25 * sin(2 * (t - 1.1)) * line(1.1, 1.3, t)
	end
	for i, row in { { 5, 0.95, c1, 0.9 }, { 2.5, 1, c2, -1.6 } } :: { { any } } do
		table.insert(s.actors, {
			kind = "image",
			texture = "frostStar",
			color = row[3],
			pose = function(t)
				local crack = into(1.65, 2, t)
				local d = row[1] * mix(0.55, 1, ease(0.55, 1.15, t)) * (1 + 0.5 * crack)
				return 0,
					height(t),
					-1 + 0.3 * i,
					0,
					0,
					row[4] * (t - 0.5),
					d,
					d,
					0,
					row[2] * shown(0.55, 0.15, 2, 0.32, t)
			end,
		})
	end
	gleam(s, "star", WHITE, 0, 8.2, -0.2, 3.4, 1.12, 0.5)
	for i = 0, 5 do
		local a = i * TAU / 6 + 0.4
		table.insert(s.actors, {
			kind = "solid",
			shape = "spike",
			color = if i % 2 == 0 then c1 else c2,
			extra = i % 2 == 1,
			pose = function(t)
				local age = math.max(0, t - 1.68)
				local r = 1.6 + 6 * age
				local k = 1 - into(2, 2.4, t)
				return sin(a) * r,
					8.2 + cos(a) * r - 7 * age * age,
					-0.5,
					0,
					0,
					-a,
					0.34 * k,
					1.5 * k,
					0.15,
					if age > 0 then 0.95 * math.min(1, 4 * k) else 0
			end,
		})
	end
	table.insert(s.bursts, {
		at = 1.68,
		texture = "snowflake",
		color = c2,
		count = 22,
		x = 0,
		y = 8.2,
		z = -0.4,
		box = { 4, 3, 1 },
		spread = 180,
		speed = { 1, 3.5 },
		life = { 0.5, 0.72 },
		rise = -5,
		drag = 1.2,
		size = { 0.75, 0.3 },
		seen = { 1, 0 },
		spin = 90,
	})
	return s
end

-- 10. Snowstorm: ribbons of wind wind up into a funnel full of snow, it bursts open and the snow falls in silence ----
scenes.blizzard = function(c1, c2)
	local s = begin("blizzard", 2.4, 0.95, 6, c1)
	ground(s, "swirl", c1, 7.5, 0, 0.35, 1.25, 0.8, -7)
	local BURST = 1.12
	ground(s, "ring", c2, 13, BURST - 0.04, 1.6, 1.75, 0.8)
	local function funnel(y: number, t: number): number
		return (1.5 + 0.36 * y) * mix(1.2, 0.9, ease(0.2, 1.05, t)) + 3.4 * out(BURST, 1.75, t)
	end
	for k = 0, 2 do
		table.insert(s.actors, {
			kind = "band",
			texture = "bandSoft",
			color = c1,
			color2 = c2,
			count = 5,
			node = function(t, u)
				-- each winds from the ground to the rim of the funnel and turns with it
				local a = 9.5 * t + k * TAU / 3 + 4.3 * u
				local y = 0.3 + (8.4 + 0.5 * k) * u * ease(0.04 * k, 0.85, t)
				local r = funnel(y, t)
				local seen = math.min(1, 7 * u, 5 * (1 - u)) * shown(0, 0.12, 1.85, 0.65, t)
				return sin(a) * r, y, cos(a) * r, mix(0.6, 1.5, u) * (1 + 0.5 * line(BURST, 1.6, t)), seen, 0, 1, 0
			end,
		})
	end
	-- the flakes: whirled up, thrown out, then falling slowly, swaying
	for i = 0, 15 do
		local y0 = 0.8 + 7.4 * hash(i, 1)
		local a0 = TAU * hash(i, 2)
		local size = 0.55 + 0.55 * hash(i, 3)
		local from = 0.05 + 0.4 * hash(i, 4)
		table.insert(s.actors, {
			kind = "image",
			texture = "snowflake",
			color = if i % 3 == 0 then WHITE else c1,
			extra = i % 2 == 1,
			pose = function(t)
				local free = math.max(0, t - BURST)
				local a = a0 + 8 * math.min(t, BURST) + 1.2 * (1 - math.exp(-4 * free))
				local y = y0 + 1.3 * ease(0, BURST, t) + 1.4 * (1 - math.exp(-3 * free)) - 2 * free * free
				local r = funnel(y0, math.min(t, BURST)) * (0.85 + 0.3 * hash(i, 5)) + 2 * (1 - math.exp(-4 * free))
				return sin(a) * r + 0.3 * sin(3 * t + i) * line(BURST, 1.6, t),
					y,
					cos(a) * r,
					0,
					0,
					2.5 * t + i,
					size,
					size,
					0,
					shown(from, 0.12, 2.4, 0.5, t)
			end,
		})
	end
	table.insert(s.bursts, {
		at = BURST,
		texture = "snowflake",
		color = c1,
		count = 20,
		x = 0,
		y = 5,
		z = 0,
		box = { 3, 6, 3 },
		spread = 180,
		speed = { 5, 10 },
		life = { 0.7, 1.2 },
		rise = -2,
		drag = 3,
		size = { 0.5, 0.25 },
		seen = { 1, 0 },
		spin = 120,
	})
	return s
end

-- 11. Aurora: a line of light runs round over the head and unfurls into hanging curtains ------------------------------
scenes.curtain = function(c1, c2)
	local s = begin("curtain", 2.4, 1.15, 8, c1)
	ground(s, "glow", c1, 7.5, 0.1, 0.7, 2.2, 0.35)
	local COLORS = { { "#5CF0B0", c1 }, { c1, c2 }, { c2, "#B78CFF" } }
	for k = 0, 2 do
		local from = 0.12 * k
		table.insert(s.actors, {
			kind = "band",
			texture = "aurora",
			color = COLORS[k + 1][1],
			color2 = COLORS[k + 1][2],
			emission = 0.55,
			count = 5,
			node = function(t, u)
				-- three arcs side by side round the figure, each a little nearer than the last
				local run = ease(from, from + 0.5, t)
				local a = k * TAU / 3 + 0.35 + u * run * rad(124) + 0.16 * t
				local wave = sin(u * 8 - 3.4 * t + k * 2)
				local r = 3.7 + 0.45 * wave
				local fall = spring(0.5 + 0.1 * k, 1.05 + 0.1 * k, t)
				local tall = mix(0.3, 3.4 + 0.5 * sin(u * 5 + 2 * t + k), clamp01(fall))
					* (1 + 0.35 * into(1.6, 2.4, t))
				-- it hangs from its upper edge; its lower edge stays over the head
				local y = 9.5 - tall / 2 + 0.2 * sin(u * 6 + 2.6 * t) + 1.4 * into(1.55, 2.4, t)
				local ends = math.min(1, 6 * u + 0.15, 6 * (1 - u) + 0.15)
				return sin(a) * r, y, cos(a) * r, tall, ends * shown(from, 0.1, 2.4, 0.75, t), 0, 1, 0
			end,
		})
	end
	for i = 0, 5 do
		local a = i * TAU / 6 + 0.5
		gleam(
			s,
			"star",
			if i % 2 == 0 then WHITE else c2,
			sin(a) * 3.2,
			6.3 + 2.4 * hash(i, 1),
			cos(a) * 3.2,
			1.1,
			0.7 + 0.12 * i,
			0.55,
			i % 2 == 1
		)
	end
	table.insert(s.bursts, {
		at = 1,
		texture = "spark",
		color = c1,
		color2 = c2,
		count = 16,
		x = 0,
		y = 6.6,
		z = 0,
		box = { 7, 0.6, 7 },
		dir = -1,
		spread = 12,
		speed = { 0.6, 1.8 },
		life = { 0.7, 1.2 },
		rise = -1,
		size = { 0.5, 0.1 },
		seen = { 0.9, 0 },
	})
	return s
end

-- 12. Night aurora: two arms climb from the ground and meet in an arch over the head, stars fall along it ------------
scenes.arch = function(c1, c2)
	local s = begin("arch", 2.4, 0.95, 8.5, c2)
	local MEET = 0.68
	local function rim(u: number, away: number): (number, number)
		-- u = 0 on the ground at the right, 1 on the ground at the left
		local a = PI * u
		return cos(a) * (3.9 + away), 0.1 + sin(a) * (7.1 + away)
	end
	local function gone(u: number, t: number): number -- it goes out from the ground up
		return line(0, 1, (2.4 - t) / 0.85 * 1.6 - (1 - u) * 0.6) * line(0, 0.08, t)
	end
	for _, side in { 1, -1 } do
		-- the rib of light from the ground to the top
		table.insert(s.actors, {
			kind = "band",
			texture = "bandSoft",
			color = c1,
			color2 = c2,
			count = 3,
			node = function(t, u)
				local x, y = rim(0.5 * u * ease(0, MEET, t), 0)
				return side * x, y, -1, mix(1.5, 0.8, u), math.min(1, 6 * u) * gone(u, t), 0, 0, 0
			end,
		})
		-- the curtain standing on it, tall over the head, none at the ground
		table.insert(s.actors, {
			kind = "band",
			texture = "aurora",
			color = c1,
			color2 = c2,
			emission = 0.55,
			count = 3,
			node = function(t, u)
				local a = mix(0.1, 0.5, u) * ease(0.02, MEET, t)
				local tall = mix(0.6, 3.5, u ^ 0.8) * (1 + 0.12 * sin(7 * u + 5 * t * side)) * ease(0.15, MEET + 0.1, t)
				local x, y = rim(a, tall * 0.42)
				return side * x, y, -1.1, tall, math.min(1, 4 * u) * gone(u, t), side * cos(PI * a), sin(PI * a), 0
			end,
		})
	end
	gleam(s, "star", c1, 0, 8.4, -0.8, 5.2, MEET - 0.04, 0.6)
	gleam(s, "glow", c2, 0, 8.4, -1.4, 6, MEET - 0.06, 0.9)
	for i = 0, 5 do
		local side = if i % 2 == 0 then 1 else -1
		local from = MEET + 0.12 + 0.13 * i
		local out_ = 0.2 + 0.55 * hash(i, 1)
		local extra = i >= 4
		local function where(t: number): (number, number, number)
			local u = line(from, from + 0.75, t)
			local x, y = rim(0.5 - 0.44 * u ^ 1.3, 0.75 + out_ * (1 + u))
			return side * x, y, u
		end
		table.insert(s.actors, {
			kind = "image",
			texture = "star",
			color = WHITE,
			extra = extra,
			pose = function(t)
				local x, y, u = where(t)
				local d = 1.35 * sin(PI * math.min(1, u * 0.9 + 0.1))
				return x, y, -0.7, 0, 0, 3 * u, d, d, 0, if u > 0 and u < 1 then 1 else 0
			end,
		})
		table.insert(s.actors, {
			kind = "band",
			texture = "bandSoft",
			color = WHITE,
			color2 = c2,
			count = 1,
			extra = true,
			node = function(t, u)
				local x, y = where(t - 0.13 * u)
				local _, _, k = where(t)
				return x, y, -0.75, mix(0.5, 0.1, u), if k > 0 and k < 1 then 0.9 * (1 - u) else 0, 0, 0, 0
			end,
		})
	end
	return s
end

-- 13. Moonglow: the five phases light up in an arc over the head, run together into the full moon, its light falls ---
scenes.phases = function(c1, c2)
	local s = begin("phases", 2.4, 1.5, 8, c1)
	local FACES = { "moonCrescent", "moonHalf", "moonFull", "moonHalf", "moonCrescent" }
	local SIZES = { 1.5, 1.6, 2.1, 1.6, 1.5 }
	local function lift(t: number): number
		return 0.8 * into(1.9, 2.4, t)
	end
	for i = 1, 5 do
		local from = 0.06 + 0.13 * i
		local a0 = rad((i - 3) * 34)
		local full = i == 3
		table.insert(s.actors, {
			kind = "image",
			texture = FACES[i],
			color = if full then WHITE else c1,
			pose = function(t)
				local join = ease(1.02, 1.36, t)
				local a = a0 * (1 - join)
				local d = SIZES[i] * spring(from, from + 0.28, t)
				local seen = line(from, from + 0.08, t)
				if full then
					d *= 1 + 0.62 * spring(1.22, 1.55, t)
					seen *= 1 - line(1.95, 2.4, t)
				else
					d *= 1 - 0.35 * join
					seen *= 1 - line(1.28, 1.38, t)
				end
				-- the last two are the first two turned over
				return sin(a) * 4.1,
					4.5 + cos(a) * 4.1 + lift(t),
					-0.6 - math.abs(i - 3) * 0.04,
					0,
					0,
					(if i > 3 then PI else 0) - a * 0.5,
					d,
					d,
					0,
					if t < from then 0 else seen
			end,
		})
	end
	-- the thread the phases hang on, drawn as they light up
	table.insert(s.actors, {
		kind = "band",
		texture = "bandSoft",
		color = c2,
		color2 = c1,
		count = 4,
		node = function(t, u)
			local a = mix(rad(-68), mix(rad(-68), rad(68), ease(0.1, 0.85, t)), u)
			return sin(a) * 4.1, 4.5 + cos(a) * 4.1, -0.8, 0.22, 0.75 * shown(0.05, 0.1, 1.35, 0.3, t), 0, 0, 0
		end,
	})
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = c2,
		pose = function(t)
			local d = 8.5 * spring(1.2, 1.55, t)
			return 0, 8.6 + lift(t), -1.2, 0, 0, 0, d, d, 0, if t < 1.2 then 0 else 0.75 * shown(1.2, 0.1, 2.35, 0.6, t)
		end,
	})
	-- moonlight: a widening shaft down to the ground
	table.insert(s.actors, {
		kind = "band",
		texture = "bandSoft",
		color = c1,
		color2 = c2,
		count = 1,
		node = function(t, u)
			local low = mix(8, 0.1, out(1.38, 1.62, t))
			return 0, mix(8.2, low, u), -1, mix(4, 5, u), mix(0.6, 0.45, u) * shown(1.38, 0.08, 2.2, 0.5, t), 0, 0, 0
		end,
	})
	ground(s, "glow", c1, 7.5, 1.48, 1.7, 2.3, 0.5)
	table.insert(s.bursts, {
		at = 1.45,
		texture = "star",
		color = c1,
		count = 16,
		x = 0,
		y = 7.4,
		z = -0.4,
		box = { 4.5, 1.5, 2 },
		dir = -1,
		spread = 15,
		speed = { 1, 3 },
		life = { 0.6, 0.95 },
		rise = -1.5,
		size = { 0.45, 0.1 },
		seen = { 0.95, 0 },
	})
	return s
end

-- 14. Moonfire: two cold flames coil up round the body, close over the head and light the ring round a dark moon -----
scenes.eclipse = function(c1, c2)
	local s = begin("eclipse", 2.4, 1.2, 8.3, c2)
	local TOP = 8.5
	local function coil(k: number, u: number): (number, number, number)
		local a = k * PI + 1.6 * TAU * u
		local r = 2.35 * (1 - into(0.72, 1, u))
		return cos(a) * r, 0.2 + (TOP - 0.2) * u, sin(a) * r - 0.6 * u
	end
	for k = 0, 1 do
		local function head(t: number): number
			return ease(0.02, 0.82, t)
		end
		table.insert(s.actors, {
			kind = "band",
			texture = "bandSoft",
			color = c1,
			color2 = c2,
			count = 6,
			node = function(t, u)
				local x, y, z = coil(k, math.max(0, head(t) - 0.42 * u))
				return x, y, z, mix(1.15, 0.3, u), 0.95 * (1 - u) * shown(0, 0.08, 1.12, 0.3, t), 0, 0, 0
			end,
		})
		table.insert(s.actors, {
			kind = "image",
			texture = "flame",
			color = c1,
			pose = function(t)
				local x, y, z = coil(k, head(t))
				local d = 1.6 * (1 + 0.1 * sin(21 * t + k))
				return x,
					y + 0.3,
					z,
					0,
					0,
					0.12 * sin(14 * t + k * 2),
					d * 0.75,
					d * 1.2,
					0,
					shown(0, 0.08, 0.92, 0.1, t)
			end,
		})
	end
	ground(s, "ring", c2, 6.6, 0, 0.35, 0.95, 0.8)
	-- the crown of fire round the moon's dark face
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = c2,
		pose = function(t)
			local d = 7.4 * spring(0.8, 1.1, t) * (1 - 0.8 * into(1.75, 2.1, t))
			return 0, TOP, -1.9, 0, 0, 0, d, d, 0, if t < 0.8 then 0 else 0.8 * (1 - line(2, 2.15, t))
		end,
	})
	for i = 0, 9 do
		table.insert(s.actors, {
			kind = "image",
			texture = "flame",
			color = if i % 2 == 0 then c1 else c2,
			extra = i % 2 == 1,
			pose = function(t)
				local grow = spring(0.82 + 0.02 * i, 1.12 + 0.02 * i, t)
				local back = into(1.72, 2.05, t)
				local a = i * TAU / 10 + 0.8 * t + 3 * back
				local long = (if i % 2 == 0 then 2.2 else 1.6) * grow * (1 - back) * (1 + 0.12 * sin(16 * t + 2.3 * i))
				local r = (0.95 + long * 0.42) * (1 - 0.6 * back)
				return sin(a) * r, TOP + cos(a) * r, -1.4, 0, 0, -a, long * 0.62, long, 0, if t < 0.82 then 0 else 0.95
			end,
		})
	end
	table.insert(s.actors, {
		kind = "image",
		texture = "ring",
		color = c1,
		pose = function(t)
			local d = 2.75 * spring(0.8, 1.05, t) * (1 - into(1.72, 2.05, t))
			return 0, TOP, -0.2, 0, 0, 0, d, d, 0, if t < 0.8 then 0 else 1
		end,
	})
	table.insert(s.actors, {
		kind = "solid",
		shape = "ball",
		color = "#15122A",
		material = "SmoothPlastic",
		pose = function(t)
			local d = 2.3 * spring(0.8, 1.05, t) * (1 - into(1.72, 2.05, t))
			return 0, TOP, -0.9, 0, 0, 0, d, d, d, if t < 0.8 or d < 0.05 then 0 else 1
		end,
	})
	gleam(s, "hitStar", c1, 0, TOP, 0, 3.6, 2, 0.35)
	table.insert(s.bursts, {
		at = 2,
		texture = "spark",
		color = c1,
		color2 = c2,
		count = 20,
		x = 0,
		y = TOP,
		z = -0.5,
		spread = 180,
		speed = { 4, 8 },
		life = { 0.25, 0.4 },
		rise = 0,
		drag = 2,
		size = { 0.7, 0.1 },
		seen = { 1, 0.2 },
	})
	return s
end

-- 15. The howl: stars join into a wolf's head, it comes alive, lifts its muzzle and howls -----------------------------
-- the wolf looks to the right; the lines run over the picture wolf_howl.png (tools/vfx/make_textures.py draws it over
-- these same points), 1 = the side of the picture, from its middle
LevelUpScene.WOLF = table.freeze({
	size = 5.4,
	neck = { -0.14, -0.36 }, -- it turns round this point
	mouth = { 0.4, 0.1 },
	lines = {
		-- brow and muzzle, from the ear's tip to the nose
		{ { -0.2, 0.455 }, { -0.03, 0.275 }, { 0.13, 0.252 }, { 0.25, 0.17 }, { 0.43, 0.13 } },
		-- the jaw and the throat down to the chest
		{ { 0.385, -0.02 }, { 0.22, -0.075 }, { 0.12, -0.12 }, { 0.15, -0.265 }, { 0.1, -0.39 } },
		-- the back of the head and the mane
		{ { -0.2, 0.455 }, { -0.23, 0.255 }, { -0.335, 0.11 }, { -0.405, -0.07 }, { -0.44, -0.3 } },
	},
	eye = { 0.1, 0.142 },
})
scenes.howl = function(c1, c2)
	local s = begin("howl", 2.5, 1.35, 8, c1)
	local W = LevelUpScene.WOLF
	local MID = 8.6
	local function lift(t: number): number
		return rad(-7) + rad(39) * ease(0.86, 1.18, t) - rad(5) * sin(PI * line(1.18, 1.9, t))
	end
	-- a point of the picture in the scene, turned with the head
	local function at(p: { number }, t: number): (number, number)
		local a = lift(t)
		local x, y = p[1] - W.neck[1], p[2] - W.neck[2]
		return (W.neck[1] + x * cos(a) - y * sin(a)) * W.size, MID + (W.neck[2] + x * sin(a) + y * cos(a)) * W.size
	end
	for k, points in W.lines do
		table.insert(s.actors, {
			kind = "band",
			texture = "bandSoft",
			color = "#E4DCFF",
			color2 = c1,
			count = 4,
			node = function(t, u)
				local reach = u * ease(0.22 + 0.08 * k, 0.62 + 0.08 * k, t) * (#points - 1)
				local i = math.min(math.floor(reach), #points - 2)
				local f = reach - i
				local p, q = points[i + 1], points[i + 2]
				local x, y = at({ mix(p[1], q[1], f), mix(p[2], q[2], f) }, t)
				return x,
					y,
					-0.4,
					0.26,
					shown(0.22 + 0.08 * k, 0.05, 2.25, 0.5, t) * mix(0.9, 0.55, line(0.9, 1.2, t)),
					0,
					0,
					0
			end,
		})
		for i, p in points do
			if i % 2 == 1 and not (k == 3 and i == 1) then
				table.insert(s.actors, {
					kind = "image",
					texture = "star",
					color = WHITE,
					extra = i == 3,
					pose = function(t)
						local from = 0.03 * i + 0.05 * k
						local x, y = at(p, t)
						local d = 1.05 * spring(from, from + 0.25, t) * (1 + 0.15 * sin(9 * t + 2 * i + k))
						return x,
							y,
							-0.3,
							0,
							0,
							0.3 * t,
							d,
							d,
							0,
							if t < from then 0 else shown(from, 0.05, 2.3, 0.5, t)
					end,
				})
			end
		end
	end
	table.insert(s.actors, {
		kind = "image",
		texture = "wolfHowl",
		color = c1,
		pose = function(t)
			local x, y = at({ 0, 0 }, t)
			local up = 0.8 * into(1.9, 2.5, t)
			return x, y + up, -0.6, 0, 0, lift(t), W.size, W.size, 0, 0.96 * shown(0.62, 0.3, 2.5, 0.55, t)
		end,
	})
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = c2,
		pose = function(t)
			return -0.3, MID, -1.2, 0, 0, 0, 8, 7.4, 0, 0.85 * shown(0.4, 0.4, 2.5, 0.7, t)
		end,
	})
	table.insert(s.actors, {
		kind = "image",
		texture = "star",
		color = "#FFE9A8",
		pose = function(t)
			local x, y = at(W.eye, t)
			local d = 0.9 * spring(0.86, 1.1, t)
			return x, y, -0.2, 0, 0, 0, d, d, 0, if t < 0.86 then 0 else shown(0.86, 0.05, 2.2, 0.4, t)
		end,
	})
	-- the voice: rings leaving the muzzle, each wider and fainter
	for i = 0, 2 do
		local from = 1.16 + 0.2 * i
		table.insert(s.actors, {
			kind = "image",
			texture = "ring",
			color = if i == 1 then WHITE else c1,
			pose = function(t)
				local u = line(from, from + 0.7, t)
				local x, y = at(W.mouth, t)
				local a = lift(t)
				local far = 0.3 + 2.4 * u
				local d = 0.5 + 2.7 * u
				return x + cos(a) * far,
					y + sin(a) * far,
					-0.5,
					0,
					0,
					a,
					d * 0.42,
					d,
					0,
					if u > 0 and u < 1 then (1 - u) ^ 0.8 else 0
			end,
		})
	end
	ground(s, "ring", c1, 7.6, 1.16, 1.75, 2, 0.8)
	table.insert(s.bursts, {
		at = 1.95,
		texture = "star",
		color = c1,
		count = 16,
		x = -0.2,
		y = MID,
		z = -0.4,
		box = { 3.4, 3.6, 0.4 },
		spread = 30,
		speed = { 1.5, 3.5 },
		life = { 0.4, 0.55 },
		rise = 1,
		size = { 0.6, 0.1 },
		seen = { 1, 0 },
	})
	return s
end

-- 16. Moonrise: a great crescent swings up from behind the shoulder, stars hang from it on threads --------------------
scenes.moonrise = function(c1, c2)
	local s = begin("moonrise", 2.4, 1.25, 8.5, c1)
	local function way(t: number): (number, number)
		local u = ease(0.05, 0.92, t)
		local a = mix(rad(-118), 0, u)
		return sin(a) * 4.4, 4 + cos(a) * 4.7 + 1 * into(1.85, 2.4, t)
	end
	local function tilt(t: number): number
		return mix(rad(75), rad(-18), ease(0.05, 1, t)) + 0.05 * sin(3 * t)
	end
	local SIZE = 4.4
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = c2,
		pose = function(t)
			local x, y = way(t)
			return x + 0.2, y, -1.5, 0, 0, 0, 7, 7, 0, 0.4 * shown(0.05, 0.3, 2.4, 0.6, t)
		end,
	})
	table.insert(s.actors, {
		kind = "image",
		texture = "moonCrescent",
		color = c1,
		pose = function(t)
			local x, y = way(t)
			return x - 1, y, -0.9, 0, 0, tilt(t), SIZE, SIZE, 0, shown(0.05, 0.12, 2.4, 0.5, t)
		end,
	})
	-- its silver path behind it
	table.insert(s.actors, {
		kind = "band",
		texture = "bandSoft",
		color = c1,
		color2 = c2,
		count = 6,
		node = function(t, u)
			local x, y = way(math.max(0.05, t - 0.16 - 0.45 * u))
			return x,
				y,
				-1.3,
				mix(2.6, 0.4, u),
				0.75 * math.min(1, 5 * u) * (1 - u) * shown(0.25, 0.1, 1.35, 0.4, t),
				0,
				0,
				0
		end,
	})
	-- three stars let down from the crescent, swinging: where on its lower edge, how long a thread
	local HOOKS = { { -1.4, -1.85, 1 }, { -0.4, -1.6, 0.8 }, { 0.5, -0.8, 1.7 } }
	for i = -1, 1 do
		local from = 0.86 + 0.1 * (i + 1)
		local on = HOOKS[i + 2]
		local function hang(t: number): (number, number, number, number)
			local x, y = way(t)
			local x0, y0 = x + on[1], y + on[2]
			local l = on[3] * spring(from, from + 0.4, t)
			local a = 0.22 * sin(5 * (t - from) + i) * math.exp(-0.7 * math.max(0, t - from))
			return x0, y0, x0 + sin(a) * l, y0 - cos(a) * l
		end
		table.insert(s.actors, {
			kind = "band",
			color = c1,
			count = 1,
			node = function(t, u)
				local x0, y0, x1, y1 = hang(t)
				return mix(x0, x1, u), mix(y0, y1, u), -0.8, 0.06, 0.9 * shown(from, 0.05, 2.3, 0.5, t), 0, 0, 0
			end,
		})
		table.insert(s.actors, {
			kind = "image",
			texture = "star",
			color = if i == 0 then WHITE else c1,
			pose = function(t)
				local _, _, x1, y1 = hang(t)
				local d = (if i == 0 then 1.9 else 1.5) * (1 + 0.15 * sin(8 * t + 2 * i))
				return x1, y1, -0.6, 0, 0, 0, d, d, 0, shown(from, 0.08, 2.35, 0.5, t)
			end,
		})
	end
	ground(s, "glow", c1, 8, 0.7, 1.2, 2.3, 0.45)
	table.insert(s.bursts, {
		at = 0.95,
		texture = "spark",
		color = c1,
		count = 18,
		x = 0,
		y = 8.6,
		z = -0.8,
		box = { 4, 2.6, 0.4 },
		dir = -1,
		spread = 25,
		speed = { 0.8, 2.4 },
		life = { 0.7, 1.2 },
		rise = -1.5,
		size = { 0.5, 0.1 },
		seen = { 0.95, 0 },
	})
	return s
end

-- The scene of a level-up look (Logic/CosmeticRules.levelUpStyle); an unknown style plays the plain one.
function LevelUpScene.build(look: Look): Scene
	local make = scenes[look.style] or scenes.herald
	return make(look.color, look.color2)
end

function LevelUpScene.has(style: string): boolean
	return scenes[style] ~= nil
end

LevelUpScene.STYLES = {} :: { string }
for style in scenes do
	table.insert(LevelUpScene.STYLES, style)
end
table.sort(LevelUpScene.STYLES)

-- What a scene holds at most, by the names of BUDGET (a spike counts once: it is one mesh, or two wedges).
function LevelUpScene.cost(scene: Scene, reduced: boolean): { [string]: number }
	local out_ = { solids = 0, beams = 0, images = 0, flats = 0, particles = 0, emitters = 0 }
	for _, a in scene.actors do
		if not (reduced and a.extra) then
			if a.kind == "solid" then
				out_.solids += 1
			elseif a.kind == "band" then
				out_.beams += LevelUpScene.segments(a, reduced)
			elseif a.kind == "image" then
				out_.images += 1
			else
				out_.flats += 1
			end
		end
	end
	for _, b in scene.bursts do
		if not (reduced and b.extra) then
			out_.particles += LevelUpScene.particles(b, reduced)
			out_.emitters += 1
		end
	end
	return out_
end

-- The beams of a band and the particles of a burst; fewer in a reduced scene.
function LevelUpScene.segments(a: Actor, reduced: boolean): number
	local n = a.count or 1
	return if reduced and n > 3 then math.ceil(n * 0.7) else n
end
function LevelUpScene.particles(b: Burst, reduced: boolean): number
	return if reduced then math.ceil(b.count * 0.5) else b.count
end

return LevelUpScene
