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
--   image  a picture facing the camera, never lit: sx x sy, turned by `roll`; with color2 its colour runs from `color` at
--          its foot to `color2` at its top (in a viewport one colour between them)
--   flat   a picture lying on the ground, sx across, turned by `yaw`
--   band   a glowing ribbon through `count` + 1 points of `node`; without a width direction it faces the camera. Without a
--          texture it is even and crisp, and its colour runs along it: rays, antlers and cracks of fire are such bands, not
--          Neon parts (at most BUDGET.neon of those); `sharp` keeps its corners, `point` = it ends in a point, `tip` = it dies away there
--   burst  particles let go at once (`Burst`): numbers of a ParticleEmitter
-- `extra` actors and bursts are left out on a phone, at low quality and in another player's level-up; what makes the
-- style recognisable is never `extra`. `stay`: it stays where the level-up began, the rest follows the character.
-- A style that is nothing without its own pictures (NEEDS) plays the effect it had before (`before`) until they are uploaded.

local VfxTextures = require("../Data/VfxTextures")

local LevelUpScene = {}

-- x, y, z, pitch, yaw, roll (turned roll, then pitch, then yaw), sx, sy, sz, seen (0 hidden .. 1)
export type Pose = (t: number) -> (number, number, number, number, number, number, number, number, number, number)
-- x, y, z, width, seen, and the direction of the width (0, 0, 0 = facing the camera); u = 0..1 along the ribbon
export type Node = (t: number, u: number) -> (number, number, number, number, number, number, number, number)

export type Actor = {
	kind: string, -- "solid" | "image" | "flat" | "band"
	color: string,
	color2: string?, -- band: the colour at its other end; image: at its top
	shape: string?,
	mesh: string?, -- solid: a mesh of Data/VfxMeshes drawn in place of the spike once it is imported
	material: string?, -- solid: Enum.Material, "Neon" by default
	texture: string?, -- Data/VfxTextures; a band without one is an even, crisp ribbon
	emission: number?, -- band: LightEmission (0.4)
	pose: Pose?,
	node: Node?,
	count: number?,
	sharp: boolean?, -- band
	point: boolean?, -- band
	turning: boolean?, -- band: a loop round the figure; in the wardrobe, seen from low, it is drawn in soft patches
	tip: number?, -- band: the last share of its length (0..1) over which it dies to nothing
	half: number?, -- solid "spike": only its right (1) or left (2) wedge, so the two may lean back from a ridge between them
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
	full = table.freeze({ solids = 24, beams = 18, images = 20, flats = 3, particles = 40, emitters = 3, neon = 15 }),
	reduced = table.freeze({ solids = 16, beams = 12, images = 14, flats = 2, particles = 20, emitters = 2, neon = 15 }),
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

-- a colour darkened to `k` of its light
local function dim(hex: string, k: number): string
	local parts = {}
	for i = 2, 6, 2 do
		table.insert(parts, string.format("%02X", math.round((tonumber(string.sub(hex, i, i + 1), 16) or 0) * k)))
	end
	return "#" .. table.concat(parts)
end

local WHITE = "#FFFFFF"

type Make = (c1: string, c2: string, ready: (key: string) -> boolean) -> Scene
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

-- A climax on the ground: a wave of light running out from the feet to `size` across. At most three
-- styles have it (a test counts them), the others leave a mark of their own.
local function wave(s: Scene, color: string, size: number, at: number, seen: number, texture: string?, extra: boolean?)
	table.insert(s.actors, {
		kind = "flat",
		texture = texture or "ring",
		color = color,
		stay = true,
		extra = extra,
		pose = function(t)
			local d = size * (0.2 + 0.8 * out(at, at + 0.5, t))
			return 0, 0.08, 0, 0, 0, 0, d, d, 0, seen * shown(at, 0.05, at + 0.8, 0.5, t)
		end,
	})
end

-- The climax's light lying on the ground, until `gone`.
local function shine(s: Scene, color: string, size: number, at: number, gone: number, seen: number, extra: boolean?)
	table.insert(s.actors, {
		kind = "flat",
		texture = "glow",
		color = color,
		stay = true,
		extra = extra,
		pose = function(t)
			local d = size * (0.6 + 0.4 * out(at, at + 0.35, t))
			return 0, 0.05, 0, 0, 0, 0, d, d, 0, seen * shown(at, 0.2, gone, 0.6, t)
		end,
	})
end

-- The angles of a thing turned round its own Y axis by `spin` before it is pitched and yawed.
local function spun(pitch: number, yaw: number, spin: number): (number, number, number)
	local sp, cp = sin(pitch), cos(pitch)
	local ss, cs = sin(spin), cos(spin)
	return math.asin(math.clamp(sp * cs, -1, 1)), yaw + math.atan2(ss, cp * cs), math.atan2(sp * ss, cp)
end

-- A shaft of light from `top` down to the ground, `wide` there: a picture, so no ribs show in it as in a chain of beams.
local function shaft(
	s: Scene,
	color: string,
	color2: string,
	top: number,
	wide: number,
	z: number,
	at: number,
	gone: number,
	seen: number,
	high: ((t: number) -> number)?
)
	table.insert(s.actors, {
		kind = "image",
		texture = "lightShaft",
		color = color, -- at the ground
		color2 = color2,
		pose = function(t)
			local y = if high then high(t) else top
			local long = math.max(0.1, y * out(at, at + 0.22, t))
			return 0,
				y - long / 2,
				z,
				0,
				0,
				0,
				wide * mix(0.5, 1, out(at, at + 0.3, t)),
				long,
				0,
				seen * shown(at, 0.06, gone, 0.5, t)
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

-- 1. Nothing worn: a sword is raised. A spark falls and strikes the ground, the sword climbs out of the ring it leaves,
-- turning once, and stops over the head; light runs up its blade to the point and flashes there; then the sword drives down
-- a hand's breadth, light falls from it round the figure, and that blow sends the wave out. It goes from the pommel to
-- the point in gold dust ---------------------------------------------------------------------------------------------------
scenes.herald = function(c1)
	local s = begin("herald", 2, 0.8, 7.5, c1)
	-- the spark strikes; the sword stands; the light sets out from the guard, reaches the point; the blow; it crumbles
	local STRUCK, UP, RUN, FLASH, BLOW = 0.16, 0.56, 0.64, 0.8, 0.98
	local CRUMBLE, GONE, END = 1.34, 1.78, 1.96
	local GOLD, DEEP, PALE = "#D9A23C", "#A87420", "#FFF4D4"
	local function left(t: number): number
		return 1 - ease(1.4, END, t)
	end
	-- the spark and its trail: a deep gold one, so it is seen by day, a pale thread in it
	for i = 0, 1 do
		table.insert(s.actors, {
			kind = "band",
			texture = "bandSoft",
			color = if i == 0 then DEEP else "#FFE9A8",
			color2 = if i == 0 then GOLD else PALE,
			emission = if i == 0 then 0 else 0.3,
			count = 1,
			extra = i == 1,
			node = function(t, u)
				local low = 12 * (1 - into(0, STRUCK, t))
				local seen = shown(0, 0.03, 0.42, 0.24, t) * (1 - 0.8 * u)
				local wide = (if i == 0 then 1.7 else 0.7) * (1 - 0.7 * line(STRUCK, 0.42, t))
				return 0, mix(low, 12, u), -0.8 + 0.05 * i, wide, seen, 0, 0, 0
			end,
		})
	end
	table.insert(s.actors, {
		kind = "image",
		texture = "star",
		color = "#FFE9A8",
		pose = function(t)
			local d = 2 + 1.4 * sin(PI * line(STRUCK - 0.03, STRUCK + 0.2, t))
			return 0,
				math.max(0.5, 12 * (1 - into(0, STRUCK, t))),
				-0.7,
				0,
				0,
				2 * t,
				d,
				d,
				0,
				shown(0, 0.03, 0.34, 0.16, t)
		end,
	})
	-- the ring: cut into the ground by the spark, opened wide by the blow
	table.insert(s.actors, {
		kind = "flat",
		texture = "oathRing",
		color = "#F2C560",
		stay = true,
		pose = function(t)
			local strike = out(BLOW, BLOW + 0.12, t)
			local d = 7.6 * (0.3 + 0.7 * out(STRUCK, 0.45, t)) + 0.9 * strike
			return 0,
				0.06,
				0,
				0,
				0.5 * (1 - out(STRUCK, 0.6, t)) + 0.26 * strike,
				0,
				d,
				d,
				0,
				mix(0.85, 1, strike) * line(STRUCK - 0.02, STRUCK + 0.03, t) * left(t)
		end,
	})
	wave(s, "#E8BC5A", 9.8, BLOW, 0.72)
	-- a deep amber under it, so the ring stands out on a bright ground as well
	shine(s, "#8A6420", 8.4, STRUCK - 0.02, END, 0.36, true)

	-- the sword: metal in flat tones, the light side and the dark one of a blade with a ridge, a pale edge round it, a
	-- groove with a lit lip; old gold dark in its hollows. Its own frame: y = 0 at the guard, the point at TIP
	local SHOULDER, TIP, FOOT = 2.05, 2.8, -1.2
	local function height(t: number): number
		local blow = 0.75 * ease(BLOW - 0.1, BLOW, t) - 0.45 * spring(BLOW + 0.03, BLOW + 0.35, t)
		return mix(-3.2, 7.2, out(STRUCK + 0.04, UP, t)) + 0.22 * ease(FLASH - 0.04, BLOW - 0.1, t) - blow
	end
	local function turning(t: number): number
		return -TAU * (1 - spring(0.16, UP + 0.08, t)) - 0.22
	end
	-- how far up it has crumbled, in its own frame
	local function crumbled(t: number): number
		return mix(FOOT - 0.05, TIP + 0.15, line(CRUMBLE, GONE, t))
	end
	local function lean(t: number): number -- its depth: it climbs well behind the back, clear of the head, then over it
		return mix(-2.3, -1, ease(0.32, UP, t))
	end
	-- x, y, z of its middle in the sword's frame, size, colour, and how it leans
	type Piece = {
		shape: string,
		half: number?,
		at: { number },
		size: { number },
		color: string,
		lean: number,
		roll: number,
		material: string?,
		extra: boolean?,
	}
	local function piece(p: Piece)
		table.insert(s.actors, {
			kind = "solid",
			shape = p.shape,
			half = p.half,
			color = p.color,
			material = p.material,
			extra = p.extra,
			pose = function(t)
				local yaw = turning(t)
				local x, y, z = p.at[1], p.at[2], p.at[3]
				local sx, long, cut = p.size[1], p.size[2], crumbled(t)
				local low, high = y - long / 2, y + long / 2
				local seen = 1
				-- not before it is out of the ground: the wardrobe has none to hide it
				if height(t) + low < -0.1 then
					seen = 0
				elseif p.shape == "slab" and p.roll == 0 or p.shape == "spike" then
					-- the blade is eaten from below
					if cut >= high - 0.05 then
						seen = 0
					elseif cut > low then
						if p.shape == "spike" then
							sx *= (high - cut) / long
						end
						long, y = high - cut, (high + cut) / 2
					end
				else
					seen = 1 - line(y - 0.12, y + 0.12, cut)
				end
				return x * cos(yaw) + z * sin(yaw),
					height(t) + y,
					lean(t) - x * sin(yaw) + z * cos(yaw),
					0,
					yaw + p.lean,
					p.roll,
					sx,
					long,
					p.size[3],
					seen
			end,
		})
	end
	local LEAN, HALF = 0.45, 0.3
	local across, back = HALF * cos(LEAN), -HALF * sin(LEAN)
	for _, side in { 1, -1 } do
		local tone = if side < 0 then "#D3DAE2" else "#76828F"
		piece({
			shape = "slab",
			at = { side * across / 2, SHOULDER / 2, back / 2 },
			size = { HALF, SHOULDER, 0.05 },
			color = tone,
			lean = side * LEAN,
			roll = 0,
		})
		piece({
			shape = "spike",
			half = if side > 0 then 1 else 2,
			at = { 0, (SHOULDER + TIP) / 2, back / 2 },
			size = { 2 * across, TIP - SHOULDER, 0.05 },
			color = if side < 0 then "#EEF3F8" else "#8D99A7",
			lean = 0,
			roll = 0,
		})
		-- the metal over it: the gold of the guard mirrored at its foot, then grey, bright towards the point
		table.insert(s.actors, {
			kind = "band",
			color = if side < 0 then "#D8A860" else "#5E4526",
			color2 = if side < 0 then "#F6FAFF" else "#97A4B3",
			emission = 0,
			count = 2,
			node = function(t, u)
				local yaw, cut = turning(t), crumbled(t)
				local y = mix(math.clamp(cut, 0.02, SHOULDER), SHOULDER, u)
				local x, z = side * across * 0.5, back / 2 + 0.05
				local on = if height(t) < 0 or cut >= SHOULDER - 0.05 or cos(yaw + side * LEAN) < 0.1 then 0 else 0.92
				local wx, wz = cos(yaw + side * LEAN), -sin(yaw + side * LEAN)
				return x * cos(yaw) + z * sin(yaw),
					height(t) + y,
					lean(t) - x * sin(yaw) + z * cos(yaw),
					HALF * 0.98,
					on,
					wx,
					0,
					wz
			end,
		})
		-- the arms of the guard, turned up at their ends
		piece({
			shape = "slab",
			at = { side * 0.52, -0.05, 0 },
			size = { 0.92, 0.155, 0.2 },
			color = if side < 0 then "#BE9648" else "#84662E",
			lean = 0,
			roll = side * 0.16,
		})
		piece({
			shape = "slab",
			at = { side * 1.01, 0.08, 0.02 },
			size = { 0.2, 0.2, 0.22 },
			color = if side < 0 then "#F0CE7E" else "#CB9A40",
			lean = 0,
			roll = PI / 4,
			material = "SmoothPlastic",
		})
	end
	-- the edge that catches the light
	piece({
		shape = "slab",
		at = { 0, SHOULDER / 2, back - 0.04 },
		size = { 2 * across + 0.1, SHOULDER, 0.05 },
		color = PALE,
		lean = 0,
		roll = 0,
	})
	piece({
		shape = "spike",
		at = { 0, (SHOULDER + TIP + 0.12) / 2, back - 0.04 },
		size = { 2 * across + 0.1, TIP + 0.12 - SHOULDER, 0.05 },
		color = PALE,
		lean = 0,
		roll = 0,
	})
	-- the groove, and its lip in the light
	piece({
		shape = "slab",
		at = { 0, 0.8, 0.07 },
		size = { 0.13, 1.5, 0.05 },
		color = "#36404C",
		lean = 0,
		roll = 0,
		material = "SmoothPlastic",
	})
	piece({
		shape = "slab",
		at = { 0.075, 0.8, 0.08 },
		size = { 0.05, 1.5, 0.05 },
		color = "#C9D3DE",
		lean = 0,
		roll = 0,
		extra = true,
	})
	-- the block of the guard with a plate on it, the grip, the pommel in its setting
	-- (the small gold is not Neon: the glowing parts of a player are 15 in all, his worn light and weapon among them)
	for _, p in
		{
			{ "slab", -0.06, 0, 0.4, 0.4, 0.34, "#8A5C1D", PI / 4, "SmoothPlastic" },
			{ "slab", -0.06, 0.19, 0.22, 0.22, 0.06, "#F0CE7E", PI / 4, "SmoothPlastic" },
			{ "rod", -0.56, 0, 0.18, 0.74, 0.18, "#3A2418", 0, "SmoothPlastic" },
			{ "rod", -0.56, 0, 0.22, 0.07, 0.22, "#B8872F", 0, "SmoothPlastic", true },
			{ "ball", -1.05, 0, 0.4, 0.4, 0.4, "#9A6A22", 0, "SmoothPlastic" },
			{ "ball", -1.03, 0.14, 0.22, 0.22, 0.22, "#F0CE7E", 0, "SmoothPlastic", true },
		} :: { { any } }
	do
		piece({
			shape = p[1],
			at = { 0, p[2], p[3] },
			size = { p[4], p[5], p[6] },
			color = p[7],
			lean = 0,
			roll = p[8],
			material = p[9],
			extra = p[10],
		})
	end

	-- the light it draws behind it out of the ground
	table.insert(s.actors, {
		kind = "band",
		texture = "bandSoft",
		color = "#FFE9A8",
		color2 = GOLD,
		count = 2,
		tip = 0.4,
		node = function(t, u)
			local top = height(t) - 0.9
			return 0,
				mix(top, math.max(0.1, height(t - 0.18) - 3), u),
				-1.2,
				if u < 0.25 then 0.2 + 4 * u else mix(1.4, 0.6, u),
				0.85 * shown(0.18, 0.05, 0.74, 0.25, t),
				0,
				0,
				0
		end,
	})
	-- the blow: light falls from the sword to the ground behind the figure, wider than it, as the wave starts there
	table.insert(s.actors, {
		kind = "image",
		texture = "lightShaft",
		color = "#EDB845",
		color2 = "#FFE6A0",
		pose = function(t)
			local top = height(t) + 0.4
			local low = mix(top - 0.2, -0.3, line(BLOW - 0.07, BLOW + 0.01, t))
			return 0,
				(top + low) / 2,
				-1.5,
				0,
				0,
				0,
				mix(3.4, 6, out(BLOW - 0.07, BLOW + 0.25, t)),
				top - low,
				0,
				0.8 * shown(BLOW - 0.07, 0.04, BLOW + 0.36, 0.28, t)
		end,
	})
	-- the flash: light runs up the blade from the guard, draws a gleam along it, and bursts at the point
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = "#FFF6DC",
		pose = function(t)
			local u = ease(RUN, FLASH, t)
			return 0,
				height(t) + mix(0.1, TIP - 0.5, u),
				lean(t) + 0.35,
				0,
				0,
				0,
				0.75,
				1.9,
				0,
				shown(RUN, 0.04, FLASH + 0.06, 0.08, t)
		end,
	})
	table.insert(s.actors, {
		kind = "image",
		texture = "star",
		color = "#FFF6DC",
		pose = function(t)
			local u = ease(RUN, FLASH, t)
			local d = 1.1 * line(RUN, RUN + 0.05, t) + 1.2 * sin(PI * line(FLASH - 0.03, FLASH + 0.36, t) ^ 0.5)
			return 0,
				height(t) + mix(0.1, TIP + 0.02, u),
				lean(t) + 0.45,
				0,
				0,
				0.5 * t,
				d,
				d,
				0,
				shown(RUN, 0.04, FLASH + 0.38, 0.2, t)
		end,
	})
	-- its backing, deeper than the blade is pale: old gold, by day too
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = "#CFA648",
		pose = function(t)
			local flash = sin(PI * line(FLASH - 0.06, FLASH + 0.5, t) ^ 0.6)
			local d = 4.6 * out(0.25, UP, t) + 1.2 * flash
			return 0,
				height(t) + 0.9,
				-1.9,
				0,
				0,
				0,
				d,
				d,
				0,
				(0.36 + 0.24 * flash) * line(0.2, 0.42, t) * (1 - ease(CRUMBLE, GONE, t))
		end,
	})
	-- the glowing seam where it turns to dust
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = "#FFCF66",
		pose = function(t)
			local y = math.min(crumbled(t), TIP)
			local guard = 1 - ease(0.15, 0.6, math.abs(y))
			return 0,
				height(t) + y,
				lean(t) + 0.4,
				0,
				0,
				0,
				1.1 + 1.7 * guard,
				0.7,
				0,
				0.95 * shown(CRUMBLE, 0.05, GONE + 0.08, 0.12, t)
		end,
	})
	-- few big sparks off the point, out and down; then the dust it falls into
	table.insert(s.bursts, {
		at = FLASH + 0.02,
		texture = "spark",
		color = "#FFE9A8",
		color2 = GOLD,
		count = 11,
		x = 0,
		y = 10,
		z = -0.6,
		box = { 0.4, 0.3, 0.3 },
		spread = 100,
		speed = { 10, 15 },
		life = { 0.7, 1.05 },
		rise = -20,
		drag = 1,
		size = { 1.35, 0.5 },
		seen = { 1, 0.1 },
	})
	for i = 0, 1 do
		table.insert(s.bursts, {
			at = if i == 0 then CRUMBLE + 0.06 else CRUMBLE + 0.24,
			texture = "glow",
			color = "#FFDB80",
			color2 = GOLD,
			count = if i == 0 then 12 else 16,
			x = 0,
			y = if i == 0 then 6.7 else 8.4,
			z = -0.8,
			box = if i == 0 then { 2.2, 0.9, 0.2 } else { 0.5, 2.2, 0.2 },
			spread = 75,
			speed = { 0.6, 2.4 },
			life = { 0.45, 0.74 },
			rise = 2.2,
			drag = 1,
			size = { 0.3, 0.08 },
			seen = { 1, 0.15 },
			extra = i == 0,
		})
	end
	return s
end

-- 2. Radiance: a line of dawn on the ground, the sun rises behind the back, its rays open like a fan ----------------
scenes.sunrise = function(c1, c2)
	local s = begin("sunrise", 2.3, 1.05, 8, c2)
	local SUN = 7.9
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
	-- the rays, from the whole rim: long ones, short dark ones between them; pale at the sun, gold at the point. Each grows
	-- from nothing, one after another from the top down both sides; they die out whole, before the sun does
	for i = 0, 15 do
		local long = if i == 0 then 2.2 elseif i % 2 == 0 then 2.45 else 1.6
		local a0 = i * TAU / 16
		local order = if i <= 8 then 2 * i else 2 * (16 - i) + 1
		local from = 0.5 + 0.02 * order
		table.insert(s.actors, {
			kind = "band",
			color = if i % 2 == 0 then "#FFE694" else "#EFB440",
			color2 = if i % 2 == 0 then "#E08A1E" else "#B8660F",
			emission = 0.1,
			count = 1,
			point = true,
			tip = 0.45,
			extra = i % 2 == 1,
			node = function(t, u)
				local grown = spring(from, from + 0.24, t) * (1 + 0.07 * sin(5 * t + 2.4 * i) * line(1, 1.2, t))
				local go = ease(1.45 + 0.006 * order, 1.73 + 0.006 * order, t)
				local a = a0 + 0.06 * sin(t * 2.2)
				local r = 1.28 + long * grown * u + 0.25 * go
				local wide = (if i % 2 == 0 then 0.62 else 0.5) * math.min(1, 1.6 * grown)
				local seen = if t < from then 0 else 1 - go
				return sin(a) * r, height(t) + cos(a) * r, -0.95 - 0.04 * (i % 2), wide * (1 - u), seen, 0, 0, 0
			end,
		})
	end
	-- its light on the ground: beams of dawn running out from the feet
	ground(s, "rays", "#FFD98A", 10.5, 0.7, 1.2, 2.1, 0.95, 0.12)
	shine(s, "#FFD98A", 7.5, 0.75, 2.2, 0.6)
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
	local s = begin("runes", 2.4, 1.32, 8, "#E4E2DE") -- a blue light would paint the grey stones blue
	-- the circle: dim while the stones climb, bright and wide when they answer
	table.insert(s.actors, {
		kind = "flat",
		texture = "magicCircle",
		color = c1,
		stay = true,
		pose = function(t)
			local answer = out(1.2, 1.45, t)
			local d = 8 * (0.15 + 0.85 * out(0, 0.35, t)) + 1.4 * answer
			return 0, 0.06, 0, 0, 0.9 * t + 0.5 * answer, 0, d, d, 0, mix(0.7, 1, answer) * shown(0, 0.08, 2.15, 0.6, t)
		end,
	})
	shine(s, c1, 8, 1.2, 2.2, 0.6)
	local SIGNS = { "runeSign", "runeSignB", "runeSignC" }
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
		local left = i % 2 == 0
		-- a standing stone broken off aslant: a slab and one wedge on it; a carved line lies over the seam between the two
		for part = 0, 1 do
			table.insert(s.actors, {
				kind = "solid",
				shape = if part == 0 then "slab" else "spike",
				half = if part == 0 then nil elseif left then 1 else 2,
				color = "#77746F", -- a warm grey: the night turns it to plain stone
				material = "Slate",
				pose = function(t)
					local x, y, z, a, k = place(t)
					local seen = if t < 0.2 then 0 else math.min(1, k * 1.6)
					local yaw, roll = cos(a) * 0.7, 0.1 * sin(a * 2 + i)
					if part == 0 then
						return x, y, z, 0, yaw, roll, 0.95 * k, 1.5 * k, 0.26 * k, seen
					end
					local along, up = (if left then -0.475 else 0.475) * k, 1.02 * k
					local side = along * cos(roll) - up * sin(roll)
					return x + side * cos(yaw),
						y + along * sin(roll) + up * cos(roll),
						z - side * sin(yaw),
						0,
						yaw,
						roll,
						1.9 * k,
						0.56 * k,
						0.26 * k,
						seen
				end,
			})
		end
		table.insert(s.actors, {
			kind = "band",
			color = c1,
			emission = 0.5,
			count = 1,
			node = function(t, u)
				local x, y, z, a, k = place(t)
				local yaw, roll = cos(a) * 0.7, 0.1 * sin(a * 2 + i)
				local along, up = (u - 0.5) * 0.97 * k, 0.74 * k
				local on = 0.35 * line(0.3, 0.5, t) + 0.65 * line(lit, lit + 0.12, t)
				local side, front = along * cos(roll) - up * sin(roll), 0.17 * k
				return x + side * cos(yaw) + front * sin(yaw),
					y + along * sin(roll) + up * cos(roll) + 0.02,
					z - side * sin(yaw) + front * cos(yaw),
					0.075 * k,
					if t < 0.2 then 0 else 0.5 * on * math.min(1, k * 1.5),
					-sin(roll),
					cos(roll),
					0
			end,
		})
		table.insert(s.actors, {
			kind = "image",
			texture = SIGNS[i % 3 + 1],
			color = c1,
			pose = function(t)
				local x, y, z, _, k = place(t)
				local on = 0.35 * line(0.3, 0.5, t) + 0.65 * line(lit, lit + 0.12, t)
				local d = 1.05 * k * (1 + 0.45 * sin(PI * line(1.22, 1.6, t)))
				return x, y + 0.12, z + 0.5, 0, 0, 0, d, d, 0, on * math.min(1, k * 1.5)
			end,
		})
	end
	-- the ring answers: light falls through it on the character
	shaft(s, c2, c1, 8.6, 6.4, -0.9, 1.22, 2, 0.62)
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

-- 4. Embers: the ground cracks, a wall of fire stands up behind the back and throws out lumps of lava -------------------------------
scenes.eruption = function(c1, c2, ready)
	local s = begin("eruption", 2.3, 0.98, 4, c1)
	ground(s, "glow", c1, 8, 0, 0.45, 2.1, 0.75)
	ground(s, "cracks", c2, 9, 0, 0.42, 2.3, 1)
	-- the fire: tongues rooted in the ground behind the back, the tall ones in the middle; their feet die away. x, tall, delay
	local FIRE = {
		{ 0.1, 10.6, 0.04, "#FF8A2E", "#A82810" },
		{ -1.25, 9, 0, "#FF7A2A", "#B02A12" },
		{ 1.35, 8.4, 0.06, "#FF8A2E", "#C4341A" },
		{ -2.35, 6.2, 0.1, "#FFA63A", "#D8401C" },
		{ 2.45, 5.6, 0.13, "#FFA63A", "#D8401C" },
		{ -0.35, 8.1, 0.12, "#FFC24A", "#F0701E" },
	} :: { { any } }
	-- the picture's lowest third is clear: it stands that much deeper and is drawn taller. Its stand-in has a whole foot
	local grown, root = 1.36, 0.2
	if not ready("fireTongue") then
		grown, root = 1, 0.455
	end
	for i, row in FIRE do
		local from = 0.42 + row[3]
		table.insert(s.actors, {
			kind = "image",
			texture = "fireTongue",
			color = row[4],
			color2 = row[5],
			extra = i == 2 or i == 3,
			pose = function(t)
				local go = into(1.25 + 0.03 * i, 1.85 + 0.03 * i, t)
				local tall = row[2]
					* spring(from, from + 0.42, t)
					* (1 + 0.06 * sin(15 * t + 2.3 * i))
					* (1 - 0.72 * go)
				local lean = 0.05 * sin(9 * t + 1.9 * i) - 0.03 * row[1]
				local high = tall * grown
				local y = root * high + 0.4 * hash(i, 9) - 0.2
				return row[1] + sin(-lean) * y,
					y,
					-1.9 + 0.05 * i,
					0,
					0,
					lean,
					0.62 * tall ^ 0.92 * (0.5 + 0.5 * grown),
					high,
					0,
					if t < from then 0 else 0.96 * (1 - go)
			end,
		})
	end
	-- the lumps: two rough boulders grown into one another, a jagged crack of fire across them; thrown up and out, tumbling,
	-- falling in a ring round the character
	local G = 30
	for i = 0, 6 do
		local a = i * TAU / 7 + 0.5 * hash(i, 1) + 0.3
		if sin(a) > 0 and math.abs(cos(a)) < 0.6 then
			a = if cos(a) >= 0 then rad(50) else rad(130) -- none flies up before the figure
		end
		local away = 1.88 + 0.75 * hash(i, 2)
		local up = 20 + 3 * hash(i, 3)
		local from = 0.44 + 0.03 * i
		local extra = i % 2 == 1
		local size = 0.95 + 0.4 * hash(i, 4)
		local spinX, spinZ = 3.2 + 2.2 * hash(i, 5), 2.4 + 2 * hash(i, 6)
		local function where(t: number): (number, number, number, number)
			local age = math.max(0, t - from)
			return cos(a) * away * (0.35 + age), up * age - G * age * age / 2, sin(a) * away * (0.35 + age) - 0.4, age
		end
		for k = 0, 1 do
			table.insert(s.actors, {
				kind = "solid",
				shape = "spike",
				mesh = "lu_crystal",
				color = if k == 0 then "#35251F" else "#4A352B",
				material = "Slate",
				extra = extra,
				stay = true,
				pose = function(t)
					local x, y, z, age = where(t)
					local pitch, roll = age * spinX + i, age * spinZ + 2 * i
					return x,
						y,
						z,
						pitch + k * (1.2 + 0.5 * hash(i, 7)),
						1.3 * i + k * 0.9,
						roll + k * 1.7,
						size * (if k == 0 then 1.05 else 0.8),
						size * (if k == 0 then 0.95 else 1.12),
						size * (if k == 0 then 0.85 else 0.7),
						if age > 0 and y > 0 then 1 else 0
				end,
			})
		end
		-- the crack: a crooked line over the side turned to the camera, so it is never lost behind the lump
		if i < 5 then
			table.insert(s.actors, {
				kind = "band",
				color = "#FFE08A",
				color2 = "#FF6A1A",
				emission = 0.6,
				count = 2,
				sharp = true,
				extra = extra,
				stay = true,
				node = function(t, u)
					local x, y, z, age = where(t)
					local turn = age * spinZ + 2 * i
					-- a short piece, a corner, a long one; between the corners a straight line
					local function at(first: number, corner: number, last: number): number
						return if u < 0.5 then mix(first, corner, 2 * u) else mix(corner, last, 2 * u - 1)
					end
					local across = at(-0.44, -0.12, 0.47) * size
					local off = at(-0.18, 0.17, -0.1) * size * (if i % 2 == 0 then 1 else -1)
					return x + cos(turn) * across - sin(turn) * off,
						y + sin(turn) * across + cos(turn) * off + 0.18 * size,
						z + 0.52 * size,
						at(0.03, 0.18, 0.04) * size,
						if age > 0 and y > 0 then 1 else 0,
						0,
						0,
						0
				end,
			})
		end
		-- where it strikes the ground: a flash of 0.15 s
		local land = from + 2 * up / G
		table.insert(s.actors, {
			kind = "image",
			texture = "hitStar",
			color = "#FFD27A",
			extra = extra,
			stay = true,
			pose = function(t)
				local u = line(land - 0.02, land + 0.13, t)
				local x, _, z = where(land)
				local d = 2.9 * size * mix(0.55, 1, 1 - (1 - u) ^ 2)
				return x, 0.35 * size, z + 0.4, 0, 0, i, d, d * 0.8, 0, if u <= 0 or u >= 1 then 0 else (1 - u) ^ 0.5
			end,
		})
		-- the fire on it, licking away from where it flies
		table.insert(s.actors, {
			kind = "image",
			texture = "fireTongue",
			color = if i % 3 == 0 then "#FFC24A" else "#FF9A34",
			color2 = if i % 3 == 0 then "#E8641E" else "#C4341A",
			extra = extra,
			stay = true,
			pose = function(t)
				local x, y, z, age = where(t)
				local rising = clamp01((up - G * age) / 6 + 0.5)
				local d = size * (1.8 + 0.2 * sin(23 * t + i))
				return x,
					y + d * 0.6 * (1 - 2 * rising),
					z - 0.55 * size,
					0,
					0,
					PI * rising,
					d * 0.85,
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
			count = 1,
			extra = extra,
			stay = true,
			node = function(t, u)
				local x, y, z = where(t - 0.16 * u)
				local _, now, _, age = where(t)
				local seen = if age > 0 and now > 0 then 0.75 * (1 - u) else 0
				return x, math.max(0, y), z - 0.3, mix(1.1, 0.25, u), seen, 0, 0, 0
			end,
		})
	end
	table.insert(s.bursts, {
		at = 0.42,
		texture = "spark",
		color = c2,
		color2 = c1,
		count = 26,
		x = 0,
		y = 0.3,
		z = -0.6,
		box = { 5, 0.2, 3 },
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
		z = -1,
		box = { 5, 0.2, 3 },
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
				local turn = a + 1.1 * up
				-- the ones that pass before the figure swing out by a stud, and to the side, so they do not cross it
				local r = mix(2.9, 1.75, up) + 1.1 * sin(PI * up) * math.max(0, cos(turn))
				local l = long * grow * mix(1, 0.86, up)
				local lean = mix(rad(24), rad(17), up)
				local y = mix(0, 6.7, up) + cos(lean) * l / 2 - 0.15
				local x = sin(turn) * (r + sin(lean) * l / 2)
				x += 1.5 * sin(PI * up) * math.max(0, cos(turn)) ^ 2 * (if sin(turn) >= 0 then 1 else -1)
				local z = cos(turn) * (r + sin(lean) * l / 2)
				return x, y, z, lean, turn, 0, 0.95 * grow, l, 0.7 * grow, if t < from or t > 1.55 then 0 else 0.92
			end,
		})
		-- each breaks in two that fly apart, tumbling: splinters and lumps, from 0.4 to 1.3 of the middle size
		for k = 0, 1 do
			local turn = a + 1.1 + (k - 0.5) * 0.6
			local share = ((i * 2 + k) * 5 % 14) / 13 -- every size once, none beside its like
			local small = 0.38 * mix(0.4, 1.3, share)
			local slim = 1.1 + 0.8 * hash(i, k + 2)
			local fast = mix(6.6, 3.4, share) + 0.8 * hash(i, k + 5) -- the small ones fly further
			table.insert(s.actors, {
				kind = "solid",
				shape = "spike",
				mesh = "lu_crystal",
				color = if (i + k) % 2 == 0 then c2 else c1,
				material = "SmoothPlastic",
				extra = k == 1,
				pose = function(t)
					local age = math.max(0, t - 1.55)
					local r = 2.1 + fast * age
					local y = 7.3 + 1.2 * k + (3.6 + 2 * k) * age - 13 * age * age
					local d = small * (1 - into(2, 2.3, t))
					return sin(turn) * r,
						y,
						cos(turn) * r * 0.7,
						rad(20) + (5 + 4 * hash(i, 8)) * age,
						turn,
						(if k == 0 then 6 else -7) * age,
						slim * d,
						(4.4 - 0.8 * slim) * d,
						0.8 * slim * d,
						if age > 0 then 0.95 else 0
				end,
			})
		end
	end
	-- the cold rolls out from under it
	ground(s, "dustRing", "#BFE3FF", 10, 0.95, 1.8, 2.3, 0.5, 0.3)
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
		count = 14,
		x = 0,
		y = 8,
		z = 0,
		box = { 4, 2.2, 4 },
		spread = 180,
		speed = { 1.5, 5 },
		life = { 0.4, 0.75 },
		rise = -9,
		drag = 1,
		size = { 0.95, 0.3 },
		seen = { 1, 0 },
		spin = 260,
	})
	return s
end

-- 6. Trophy pillar: arrows strike round the feet, antlers of gold grow over the head, a green light on every tip ----
scenes.antlers = function(c1, c2)
	local s = begin("antlers", 2.4, 1.15, 8.5, c1)
	-- the hunter's circle: the arrows strike its rim, then it lights up
	table.insert(s.actors, {
		kind = "flat",
		texture = "runeHunter",
		color = c1,
		stay = true,
		pose = function(t)
			local lit = out(0.98, 1.2, t)
			local d = 6.6 * (0.2 + 0.8 * out(0.05, 0.45, t)) + 0.9 * lit
			return 0, 0.06, 0, 0, 0.35 * t + 0.4 * lit, 0, d, d, 0, mix(0.55, 1, lit) * shown(0.05, 0.1, 2.15, 0.5, t)
		end,
	})
	shine(s, c1, 6.5, 0.9, 2.2, 0.35, true)
	for i = 0, 4 do
		local a = i * TAU / 5 + 0.62
		local hit = 0.14 + i * 0.11
		local lean = rad(14 + 6 * hash(i, 1))
		-- the shaft, then three narrow feathers standing round its top
		for k = 0, 3 do
			table.insert(s.actors, {
				kind = "solid",
				shape = if k == 0 then "rod" else "spike",
				half = if k == 0 then nil else 1,
				color = if k == 0 then "#7A5A38" elseif k == 1 then "#D9A83E" else "#F3E3B8",
				material = if k == 0 then "Wood" else "SmoothPlastic",
				stay = true,
				extra = i == 4,
				pose = function(t)
					local drop = 9 * (1 - into(hit - 0.12, hit, t))
					local shake = if t < hit then 0 else 0.2 * sin(48 * (t - hit)) * (1 - line(hit, hit + 0.5, t)) ^ 2
					local l = lean + shake
					local d = if k == 0 then 1.05 else 1.92
					local r = 2.6 + sin(l) * (d + drop)
					local seen = shown(hit - 0.12, 0.04, 2.05, 0.4, t)
					local x, y, z = sin(a) * r, cos(l) * (d + drop) - 0.1, cos(a) * r
					if k == 0 then
						return x, y, z, l, a, 0, 0.13, 2.5, 0.13, seen
					end
					-- a feather is half a spike with its straight side on the shaft, narrow towards the arrow's point
					local pitch, yaw, roll = spun(l + PI, a, k * TAU / 3 + 0.5)
					return x, y, z, pitch, yaw, roll, 0.62, 0.95, 0.05, seen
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
				point = true,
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
				1.05,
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
			return 0, 8.4 + lift(t), -0.9, 0, 0, 0, 6.6, 5, 0, 0.1 * shown(0.6, 0.4, 2.3, 0.7, t)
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
scenes.bloom = function(c1, c2, ready)
	local s = begin("bloom", 2.4, 1.3, 8, c2)
	-- a wreath of leaves and small flowers grows on the ground and turns slowly
	ground(s, "wreath", "#A8E09A", 8.4, 0, 0.5, 2.4, 1, 0.22)
	local TOP = 7.9
	-- from the ground to the brow, swaying from side to side behind the body, then behind the head up into the flower
	local function vine(k: number, u: number): (number, number, number)
		local round, high = math.min(1, u / 0.82), ease(0.7, 1, u)
		local x = mix(2.3, 1.95, round)
		if k == 2 then
			x *= 0.9 * sin(3.1 * PI * round + 0.4)
		else
			x *= (if k == 0 then 1 else -1) * cos(1.9 * PI * round)
		end
		return x * (1 - high), 0.25 + 5.65 * round + 1.5 * high, -1.05 - 0.12 * k + 0.2 * high
	end
	for k = 0, 2 do
		table.insert(s.actors, {
			kind = "band",
			color = "#3F7A3C",
			color2 = "#6CA85A",
			emission = 0.05,
			count = 6,
			extra = k == 2,
			node = function(t, u)
				local g = ease(0.05, 0.92, t)
				local x, y, z = vine(k, u * g)
				return x, y, z, mix(0.28, 0.07, u ^ 0.8) * math.min(1, g * 4), shown(0.05, 0.05, 2.1, 0.5, t), 0, 0, 0
			end,
		})
		for i = 1, if k == 2 then 1 else 3 do
			local u = 0.02 + 0.215 * i + 0.03 * k
			local x, y, z = vine(k, u)
			local from = 0.05 + 0.87 * (0.12 + 0.76 * u)
			table.insert(s.actors, {
				kind = "image",
				texture = "leafOne",
				color = "#3F7A3C",
				color2 = if i % 2 == 0 then "#9CCB7C" else c1,
				extra = k == 2 or i == 1,
				pose = function(t)
					local d = 0.95 * spring(from, from + 0.28, t)
					local fall = into(1.5 + 0.08 * i, 2.2, t)
					local way = if x >= 0 then 1 else -1
					return x * (1 + 0.16 * line(from, from + 0.3, t)) + 0.4 * fall * sin(t * 6 + i),
						y - 2.6 * fall,
						z,
						0,
						0,
						-way * 1.1 + fall * 2.2 * way,
						d * 0.7,
						d,
						0,
						if t < from then 0 else 1 - into(1.8, 2.2, t)
				end,
			})
		end
	end
	-- the flower, seen from the side like a lotus: a bud that opens, the long dark petals behind, the pale ones well in front
	local HEART = TOP - 0.85
	local PAINTED = ready("flowerPetal")
	local ROWS = {
		{
			long = 3.2,
			z = -0.95,
			foot = "#A84A14",
			tip = "#EFA44A",
			tint = "#E8A878",
			at = { -78, 78, -52, 52, -26, 26, 0 },
		},
		{ long = 2.35, z = -0.3, foot = "#C8641E", tip = "#FFD98A", tint = WHITE, at = { -66, 66, -34, 34, 0 } },
	}
	for row, r in ROWS do
		for i, deg in r.at do
			local a = rad(deg)
			local way = if deg > 0 or (deg == 0 and row == 1) then 1 else -1 -- it leaves to this side, so none falls on the head
			table.insert(s.actors, {
				kind = "image",
				texture = "flowerPetal",
				color = if PAINTED then r.tint else r.foot,
				color2 = if PAINTED then nil else r.tip,
				extra = math.abs(deg) == 78,
				pose = function(t)
					local open = spring(0.92 + 0.1 * row, 1.3 + 0.1 * row, t)
					local go = into(1.5 + 0.03 * i, 2.2, t)
					local long = r.long * mix(0.45, 1, open) * (1 - 0.12 * math.abs(deg) / 78)
					local turn = a * mix(0.12, 1, open) + 0.05 * sin(t * 3 + i) * open
					-- the picture's point is its foot: it stands in the heart
					local x, y = sin(turn) * long * 0.47, cos(turn) * long * 0.47
					return x + (2.6 - 0.35 * math.abs(x)) * way * go,
						HEART + y - 2 * go * go,
						r.z + 0.02 * i,
						0,
						0,
						-turn - 0.9 * go * way,
						long * mix(0.26, 0.5, open),
						long,
						0,
						if t < 0.82 then 0 else line(0.82, 0.92, t) * (1 - into(1.8, 2.2, t))
				end,
			})
		end
	end
	shine(s, "#FFC05A", 6.5, 1.05, 2.2, 0.4, true)
	gleam(s, "glow", "#FFC84A", 0, TOP, -1.2, 5, 1, 1.1, true)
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

-- 8. The streak's flame: twelve fires climb in a spiral into a ring turning round one great flame ---------------------
scenes.flamewheel = function(c1, c2, ready)
	local s = begin("flamewheel", 2.4, 1.4, 8, c1)
	-- the fires burn a ring into the ground; its embers glow up to the climax and die with the flame
	ground(s, "scorch", if ready("scorch") then WHITE else "#3A241A", 8.8, 0, 0.45, 2.35, 0.95)
	table.insert(s.actors, {
		kind = "flat",
		texture = "glow",
		color = "#FF8A34",
		stay = true,
		pose = function(t)
			local heat = 0.4 + 0.12 * sin(9 * t) + 0.35 * ease(0.9, 1.4, t)
			return 0, 0.08, 0, 0, 0, 0, 8, 8, 0, heat * shown(0, 0.2, 2.3, 0.8, t)
		end,
	})
	-- they climb in a spiral and close into a ring that goes on turning round the great flame; three sizes of them
	local SIZES = { 1.5, 0.8, 1.1 }
	for i = 0, 11 do
		local lit = 0.04 + i * 0.045
		table.insert(s.actors, {
			kind = "image",
			texture = "fireTongue",
			color = "#FFD060",
			color2 = if i % 2 == 0 then "#F0701E" else "#D9481C",
			extra = i % 3 == 2,
			pose = function(t)
				local up = ease(0.56 + 0.012 * i, 1.2 + 0.012 * i, t)
				local gone = into(1.9, 2.4, t)
				local a = i * TAU / 12 + 4.6 * up + 3.4 * math.max(0, t - 0.9)
				local r = mix(3.3, 3, up) + 0.5 * sin(PI * up) + 1.2 * gone
				local d = SIZES[i % 3 + 1]
					* spring(lit, lit + 0.2, t)
					* (1 + 0.1 * sin(17 * t + i * 2))
					* (1 - 0.6 * gone)
				return sin(a) * r,
					0.5 * d + 7.6 * up + 0.5 * gone,
					cos(a) * r - 0.4 * up,
					0,
					0,
					0.1 * sin(11 * t + i),
					d * 0.8,
					d * 1.3,
					0,
					if t < lit then 0 else 1 - gone
			end,
		})
	end
	-- the great flame: a dark tongue behind, two to the sides, one in front: x, lean, tall, colours; its heart has no edge
	local TONGUES = {
		{ -0.62, 0.26, 3.5, "#FF8A2E", "#B92C14" },
		{ 0.66, -0.24, 3.1, "#FF8A2E", "#C4341A" },
		{ 0.05, 0, 4.3, "#FFB23E", "#D8401C" },
		{ -0.04, 0.03, 3.1, "#FFD25E", "#FF9A34" },
	} :: { { any } }
	for i, row in TONGUES do
		table.insert(s.actors, {
			kind = "image",
			texture = "fireTongue",
			color = row[4],
			color2 = row[5],
			pose = function(t)
				local grow = spring(1.1 + 0.03 * i, 1.38 + 0.03 * i, t)
				local gone = into(1.85, 2.4, t)
				local d = row[3] * grow * (1 - 0.75 * gone) * (1 + 0.05 * sin(19 * t + i * 1.7))
				local lean = row[2] + 0.05 * sin(13 * t + i * 2)
				return row[1] * grow * (1 - gone) - sin(lean) * d * 0.3 + 0.05 * sin(9 * t + i),
					6.6 + 0.1 * i + d * 0.44 + 1.9 * gone,
					-1.1 + 0.32 * i, -- the camera looks down: what stands higher is nearer to it, so the low heart comes well forward
					0,
					0,
					lean,
					d * 0.92,
					d,
					0,
					if t < 1.1 + 0.03 * i then 0 else 1 - gone
			end,
		})
	end
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = "#FFE9A8",
		pose = function(t)
			local grow = spring(1.24, 1.5, t)
			local gone = into(1.85, 2.4, t)
			local d = grow * (1 - 0.6 * gone) * (1 + 0.05 * sin(17 * t))
			return 0.04 * sin(11 * t),
				7.95 + 1.9 * gone,
				0.5,
				0,
				0,
				0,
				2.1 * d,
				3.1 * d,
				0,
				if t < 1.24 then 0 else 0.95 * (1 - gone)
		end,
	})
	gleam(s, "glow", c2, 0, 8.4, -1, 4.2, 1.15, 1)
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

-- 9. Hoarfrost: a great snowflake grows over the head arm by arm, then falls as rime and whitens the ground -----------------
scenes.hoarfrost = function(c1, c2)
	local s = begin("hoarfrost", 2.4, 1.28, 8, c1)
	local HIGH, FALL = 8.35, 1.62
	-- six long arms grow from the middle one after another, six short dark ones between them when the last one stands
	for i = 0, 11 do
		local short = i >= 6
		local k = i % 6
		local from = if short then 0.92 + 0.03 * k else 0.1 + 0.13 * k
		local long = if short then 1.6 else 2.65
		-- they let go one after another too, the first one first
		local off = FALL + (if short then 0 else 0.07 * k)
		table.insert(s.actors, {
			kind = "image",
			texture = "frostArm",
			color = if short then "#4F90CC" else c1,
			color2 = if short then "#8CC4F0" else c2,
			extra = short,
			pose = function(t)
				local grown = spring(from, from + 0.3, t)
				local l = long * grown
				local a = k * TAU / 6 + (if short then PI / 6 else 0) + 0.3 * t
				local fall = into(off, off + 0.5, t)
				local gone = line(off, off + 0.42, t)
				return sin(a) * l * 0.49,
					HIGH + cos(a) * l * 0.49 - 1.7 * fall,
					if short then -1.1 else -0.9,
					0,
					0,
					-a,
					l * 0.62 * math.min(1, 0.4 + 0.6 * grown),
					l,
					0,
					if t < from then 0 else line(from, from + 0.06, t) * (1 - gone) * (if short then 0.85 else 1)
			end,
		})
	end
	-- the heart it grows from
	table.insert(s.actors, {
		kind = "image",
		texture = "frostStar",
		color = c2,
		pose = function(t)
			local d = 0.7 * spring(0, 0.2, t) + 0.75 * spring(0.85, 1.2, t)
			return 0,
				HIGH - 1.7 * into(FALL + 0.3, 2.35, t),
				-0.75,
				0,
				0,
				-0.5 * t,
				d,
				d,
				0,
				shown(0, 0.08, 2.2, 0.35, t)
		end,
	})
	-- light runs out along the arms when the flake is whole
	gleam(s, "glow", "#9CD2FF", 0, HIGH, -1.4, 6.5, 1.02, 0.8)
	for i = 0, 2 do
		local a = i * TAU / 3 + 0.3 * 1.3
		gleam(s, "star", WHITE, sin(a) * 2.5, HIGH + cos(a) * 2.5, -0.5, 1.5, 1.12 + 0.1 * i, 0.36, i > 0)
	end
	-- the rime creeps over the ground under it, thicker while it falls
	table.insert(s.actors, {
		kind = "flat",
		texture = "rime",
		color = "#CBE4FF", -- 15% of blue in it
		stay = true,
		pose = function(t)
			local d = 9.6 * (0.3 + 0.55 * out(0.75, 1.3, t) + 0.15 * out(1.6, 2, t))
			return 0, 0.06, 0, 0, 0.4, 0, d, d, 0, shown(0.75, 0.3, 2.4, 0.4, t) * mix(0.75, 1, line(1.6, 1.9, t))
		end,
	})
	shine(s, "#7FB8E8", 7, 1.05, 2.2, 0.4, true)
	table.insert(s.bursts, {
		at = FALL,
		texture = "snowflake",
		color = c2,
		count = 16,
		x = 0,
		y = HIGH - 0.4,
		z = -0.5,
		box = { 5, 4.2, 0.6 },
		dir = -1,
		spread = 25,
		speed = { 0.6, 2.4 },
		life = { 0.65, 0.95 },
		rise = -9,
		drag = 0.4,
		size = { 0.6, 0.25 },
		seen = { 1, 0.1 },
		spin = 120,
	})
	table.insert(s.bursts, {
		at = FALL + 0.1,
		texture = "glow",
		color = "#D6EEFF",
		count = 22,
		x = 0,
		y = HIGH - 0.8,
		z = -0.4,
		box = { 5, 4, 0.8 },
		dir = -1,
		spread = 15,
		speed = { 1, 4 },
		life = { 0.6, 0.9 },
		rise = -10,
		drag = 0.3,
		size = { 0.32, 0.14 },
		seen = { 1, 0.2 },
	})
	return s
end

-- 10. Snowstorm: a whirlwind of snow winds itself up from the ground in three whole turns, wider and wider, and never
-- lets go: at the climax it spins up, dashes of snow tear off it all round, a great flake rides at the front of its top
-- turn with six smaller ones strung out behind it down the same path. Then it opens and blows apart ----------------------
scenes.blizzard = function(c1)
	local s = begin("blizzard", 2.5, 1.5, 6, c1)
	local PEAK, LOOSE = 1.42, 2.0
	local TOP, TURNS = 8.8, 3.35 * TAU
	-- how far it has turned: steadily, much faster at the climax
	local function spin(t: number): number
		return 2.6 * t + 6.5 * ease(PEAK - 0.12, LOOSE + 0.1, t)
	end
	-- the wind in it: waves of thicker snow that run up its turns, faster from the climax on
	local function wind(t: number): number
		return 9 * t + 9 * ease(PEAK - 0.1, LOOSE + 0.3, t)
	end
	-- a place on its path, u = 0 at the feet, 1 over the head: once to twice as wide as the figure; it leans towards the
	-- camera, so its turns open into loops when seen from low as well; at the end it opens and lets go
	local function path(t: number, a: number, u: number, open: number?): (number, number, number)
		local r = mix(1.45, 3.1, u ^ 0.9) * mix(0.7, 1, out(0, 0.6, t))
			+ 0.3 * sin(PI * line(PEAK - 0.1, PEAK + 0.5, t))
			+ (open or 2.2) * into(LOOSE - 0.1, 2.5, t) * (0.4 + 0.6 * u)
		return sin(a) * r, 0.35 + (TOP - 0.35) * u - 0.33 * r * cos(a), cos(a) * r
	end
	-- what passes before the figure lets it through
	local function clear(a: number, y: number, left: number): number
		return mix(1, left, ease(0.35, 0.85, cos(a)) * (1 - ease(5.8, 7, y)))
	end

	-- the snow on the ground: swept into arms, then blown out into drifts while a second sweep takes its place
	for i = 0, 1 do
		local from = if i == 0 then 0 else PEAK - 0.08
		table.insert(s.actors, {
			kind = "flat",
			texture = "snowWhirl",
			color = WHITE,
			stay = true,
			pose = function(t)
				local d = if i == 0
					then 9.4 * (0.25 + 0.75 * out(0, 0.5, t)) + 1.6 * ease(PEAK, 2.4, t)
					else mix(5, 13.4, out(from, 2.3, t))
				local seen = if i == 0
					then 0.95 * shown(0, 0.1, 2.46, 0.75, t)
					else 0.9 * shown(from, 0.12, 2.4, 0.75, t)
				return 0, 0.06 + 0.03 * i, 0, 0, 0.9 * spin(t) + 1.1 * i, 0, d, d, 0, seen
			end,
		})
	end
	-- snow hanging in the air inside it
	table.insert(s.actors, {
		kind = "image",
		texture = "lightShaft",
		color = "#A9CBEA", -- it stands on its head: narrow at the feet, wide over the head
		pose = function(t)
			return 0, 4.6, -1.4, 0, 0, PI, 7.6, 9.8, 0, 0.22 * shown(0.35, 0.5, 2.4, 0.5, t)
		end,
	})
	-- the whirlwind, one unbroken path
	table.insert(s.actors, {
		kind = "band",
		texture = "snowWind",
		color = "#DCECFF",
		color2 = "#EAF4FF",
		emission = 0.05,
		count = 17,
		turning = true,
		node = function(t, u)
			local a = spin(t) + TURNS * u
			local x, y, z = path(t, a, u)
			-- it is wound up from the ground
			local head = 1.12 * ease(0, 0.62, t)
			local there = 1 - ease(head - 0.12, head, u)
			local wave = 0.82 + 0.18 * sin(TURNS * u * 0.8 - wind(t))
			local ends = math.min(1, 9 * u + 0.15) * (1 - line(0.92, 1, u))
			local last = 1 - ease(LOOSE, 2.46, t)
			return x,
				y,
				z,
				mix(1.15, 2.3, u)
					* (0.55 + 0.45 * wave)
					* mix(0.8, 1.25, ease(PEAK - 0.15, PEAK + 0.1, t))
					* (1 - 0.88 * ease(0.9, 1, u)),
				clamp01(wave * ends * there * last * clear(a, y, 0.32)),
				0.5 * sin(a),
				0.85,
				0.5 * cos(a)
		end,
	})

	-- the flakes, on that very path: angle from the camera at the climax, place on the path, size, tilt out of the picture
	-- (each its own, 20-60 degrees). The great one leads, the others follow it down, every one smaller
	local BIG = 2.8
	local FLAKES = {
		{ -0.95, 0.97, 1, 0.36 },
		{ -2.15, 0.9, 0.6, 0.8 },
		{ -2.95, 0.86, 0.52, 0.5 },
		{ -3.7, 0.81, 0.45, 1.0 },
		{ -4.4, 0.75, 0.38, 0.62 },
		{ -5.05, 0.64, 0.31, 0.9 },
		{ -7.4, 0.46, 0.25, 0.42 },
	}
	for i, row in FLAKES do
		table.insert(s.actors, {
			kind = "image",
			texture = "stormFlake",
			color = if i % 2 == 1 then WHITE else "#DCEBFA",
			pose = function(t)
				-- carried up the turns, then slowly on with the top one, and off it with the last of the wind
				local rise = out(0.25 + 0.05 * i, PEAK + 0.05, t)
				local u = row[2] * (0.12 + 0.88 * rise)
				local a = row[1] - TURNS * 0.42 * (1 - rise) + 0.4 * (t - 1.5) * line(1, 1.6, t)
				local x, y, z = path(t, a, u, 0.7)
				local d = BIG * row[3] * mix(if i == 1 then 0.4 else 0.75, 1, ease(1, PEAK + 0.08, t))
				d *= 1 + (if i == 1 then 0.12 else 0) * sin(PI * line(PEAK, PEAK + 0.3, t))
				local tilt = row[4] + 0.18 * sin(3 * t + i)
				local turn = (if i % 2 == 0 then 1.5 else -0.7) * t + 1.3 * i
				return x,
					y,
					z,
					0,
					0,
					turn,
					d,
					d * cos(tilt),
					0,
					shown(0.3 + 0.05 * i, 0.15, 2.5, 0.42, t) * clear(a, y + (if i == 1 then 3 * rise else 0), 0.1)
			end,
		})
	end

	-- dashes of snow torn off the turns all round at the climax and flung outwards along the spin
	for i = 0, 9 do
		local from = PEAK - 0.06 + 0.055 * (i * 3 % 10)
		local long = 0.42 + 0.14 * hash(i, 5)
		local u0 = 0.25 + 0.72 * hash(i, 1)
		local a0 = i * TAU / 10 + 0.4 * hash(i, 2)
		local size = 3 + 1.8 * hash(i, 3)
		table.insert(s.actors, {
			kind = "image",
			texture = "snowStreak",
			color = WHITE,
			extra = i % 2 == 1,
			pose = function(t)
				local u = line(from, from + long, t)
				local a = a0 + 1.7 * u
				local x, y, z = path(t, a, u0)
				local off = 1 + 0.75 * u * u
				-- along the turn as the camera sees it (from some twenty degrees up)
				local roll = math.atan2(0.52 * sin(a) + 0.12, cos(a) + 0.35 * sin(a))
				return x * off,
					y + 0.5 * u,
					z * off,
					0,
					0,
					roll,
					size * (0.55 + 0.45 * sin(PI * u)) * (0.55 + 0.45 * math.abs(cos(a))),
					0.62,
					0,
					if u <= 0 or u >= 1 then 0 else math.sqrt(sin(PI * u)) * clear(a, y - 1.6, 0.08)
			end,
		})
	end
	-- the small snow: some carried up from the start, the rest thrown out of the whole whirlwind
	table.insert(s.bursts, {
		at = PEAK,
		texture = "glow",
		color = WHITE,
		color2 = "#BCD8F2",
		count = 24,
		x = 0,
		y = 5.2,
		z = 0,
		box = { 4, 6, 4 },
		spread = 88,
		speed = { 6, 12 },
		life = { 0.6, 1 },
		rise = -5,
		drag = 2,
		size = { 0.42, 0.16 },
		seen = { 1, 0.1 },
	})
	table.insert(s.bursts, {
		at = PEAK + 0.1,
		texture = "snowflake",
		color = "#EAF4FF",
		count = 9,
		x = 0,
		y = 6.5,
		z = 0,
		box = { 5, 5, 4 },
		spread = 88,
		speed = { 4, 8 },
		life = { 0.7, 1.05 },
		rise = -4,
		drag = 1.6,
		size = { 0.5, 0.3 },
		seen = { 0.95, 0 },
		spin = 160,
	})
	table.insert(s.bursts, {
		at = 0.35,
		texture = "glow",
		color = WHITE,
		count = 7,
		x = 0,
		y = 0.6,
		z = 0,
		box = { 3.4, 0.6, 3.4 },
		spread = 25,
		speed = { 5, 8 },
		life = { 0.7, 1 },
		rise = 1,
		drag = 0.6,
		size = { 0.34, 0.14 },
		seen = { 0.9, 0.1 },
		extra = true,
	})
	return s
end

-- 11. Aurora: a line of light runs round at the knees and three curtains of the aurora stand up from it, wound into each
-- other round the figure: over the head behind it, to the waist in front, so it stays in sight -------------------------
scenes.curtain = function(_, c2, ready)
	local s = begin("curtain", 2.4, 1.1, 7.6, "#A8E8DC")
	-- on the head and shoulders alone: its reach ends over the ground, which keeps its own colour (Play, 2026-12-24)
	s.light.range, s.light.brightness = 6.5, 0.6
	-- a faint mirror of the curtain within its ring; until that picture is uploaded a green pool and a violet one
	if ready("auroraGround") then
		table.insert(s.actors, {
			kind = "flat",
			texture = "auroraGround",
			color = WHITE,
			stay = true,
			pose = function(t)
				local d = 5.6 * mix(0.45, 1, out(0.35, 1.05, t))
				return 0.2 * sin(2.2 * t),
					0.06,
					0.4,
					0,
					0.07 * sin(1.7 * t),
					0,
					d,
					d,
					0,
					0.28 * shown(0.35, 0.4, 2.2, 0.7, t)
			end,
		})
	end
	local pools: { string } = if ready("auroraGround") then {} else { "#4FE0A4", "#9A78F0" }
	for i, hue in pools do
		table.insert(s.actors, {
			kind = "flat",
			texture = "glow",
			color = hue,
			stay = true,
			pose = function(t)
				local a = i * PI + 1.6 * t
				local d = 4.6 * (0.3 + 0.7 * out(0.35, 1.1, t))
				return 1.1 * cos(a),
					0.05 + 0.01 * i,
					1.1 * sin(a),
					0,
					0,
					0,
					d,
					d,
					0,
					0.18 * shown(0.35, 0.4, 2.2, 0.7, t)
			end,
		})
	end
	-- each curtain runs two thirds of a turn and winds inwards, so there are two everywhere, one behind the other. Deep
	-- colours and little LightEmission: a body with a hem and folds, not a glow
	local HUES = { "#2FE08C", "#3FB4F0", "#9A62F5" }
	for k = 0, 2 do
		local from = 0.08 * k
		table.insert(s.actors, {
			kind = "band",
			texture = "aurora",
			color = HUES[k + 1],
			color2 = HUES[(k + 1) % 3 + 1],
			emission = 0.2,
			count = 5,
			node = function(t, u)
				local run = ease(from, from + 0.5, t)
				local place = k * TAU / 3 - 0.35 + u * run * rad(236) + 0.22 * t
				local front = (1 + cos(place)) / 2
				local fold = sin(5 * PI * u + 3 * t + 2 * k)
				local rise = clamp01(spring(0.42 + 0.07 * k, 1 + 0.07 * k, t)) + 0.1 * sin(PI * line(1, 1.4, t))
				-- the folds deepen as it stands up: the first line runs smooth
				local r = mix(4, 3, u) + 0.42 * fold * math.min(1, rise)
				local tall = mix(0.5, mix(7.2, 3, front ^ 0.8) + 0.35 * sin(2 * place - 3 * t), rise)
				-- it stands on its hem; at the end it lifts off and goes out
				local hem = mix(0.9, 0.35, front) + 0.15 * sin(3 * place + 2.6 * t) + 1.6 * into(1.6, 2.4, t)
				local ends = math.min(1, 6 * u, 6 * (1 - u))
				return sin(place) * r,
					hem + tall / 2,
					cos(place) * r,
					tall,
					ends * shown(from, 0.1, 2.4, 0.65, t),
					0,
					1,
					0
			end,
		})
	end
	-- sparks of starlight along the upper edge
	for i = 0, 5 do
		local a = PI + (i - 2.5) * 0.62
		gleam(
			s,
			"star",
			if i % 2 == 0 then WHITE else c2,
			sin(a) * 3.5,
			5.4 + 1.6 * hash(i, 1),
			cos(a) * 3.5,
			1,
			0.8 + 0.12 * i,
			0.55,
			i % 2 == 1
		)
	end
	table.insert(s.bursts, {
		at = 1,
		texture = "spark",
		color = HUES[1],
		color2 = HUES[3],
		count = 16,
		x = 0,
		y = 5.6,
		z = -1,
		box = { 7, 1, 5 },
		dir = -1,
		spread = 12,
		speed = { 0.6, 1.8 },
		life = { 0.7, 1.2 },
		rise = -1,
		size = { 0.4, 0.1 },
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
			tip = 0.1,
			node = function(t, u)
				-- it runs a little past the top: the two die into each other there
				local x, y = rim(0.545 * u * ease(0, MEET, t), 0)
				return side * x, y, -1, mix(1.5, 0.8, u), math.min(1, 6 * u) * gone(u, t), 0, 0, 0
			end,
		})
		-- the curtain standing on it, tall over the head, none at the ground; the two run on past the top and fade
		-- into each other there, so there is no seam
		table.insert(s.actors, {
			kind = "band",
			texture = "aurora",
			color = c1,
			color2 = c2,
			emission = 0.55,
			count = 3,
			tip = 0.1,
			node = function(t, u)
				local a = mix(0.1, 0.59, u) * ease(0.02, MEET, t)
				local tall = mix(0.6, 3.5, u ^ 0.8) * (1 + 0.12 * sin(7 * u + 5 * t)) * ease(0.15, MEET + 0.1, t)
				local x, y = rim(a, tall * 0.42)
				return side * x,
					y,
					-1.1,
					tall,
					math.min(1, 4 * u) * mix(1, 0.6, u) * gone(u, t),
					side * cos(PI * a),
					sin(PI * a),
					0
			end,
		})
	end
	gleam(s, "star", c1, 0, 8.1, -0.8, 3, MEET - 0.04, 0.6)
	gleam(s, "glow", c2, 0, 8.1, -1.4, 4.5, MEET - 0.06, 0.9)
	-- a pool of light where each arm stands on the ground, and a faint one between them
	for _, side in { 1, -1 } do
		table.insert(s.actors, {
			kind = "flat",
			texture = "glow",
			color = c1,
			stay = true,
			pose = function(t)
				local d = 3.2 * out(0, 0.3, t) + 1 * out(MEET, MEET + 0.3, t)
				return side * 3.6, 0.06, -0.6, 0, 0, 0, d, d, 0, 0.62 * shown(0, 0.1, 2.3, 0.7, t)
			end,
		})
	end
	shine(s, c2, 7, MEET - 0.05, 2.1, 0.45, true)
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
	local SIZES = { 1.9, 1.8, 2.2, 1.8, 1.9 }
	local function lift(t: number): number
		return 0.8 * into(1.9, 2.4, t)
	end
	for i = 1, 5 do
		local from = 0.06 + 0.13 * i
		local a0 = rad((i - 3) * 35)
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
	-- moonlight: a shaft widening over the character down to the ground, where it draws the moon's own face
	shaft(s, c1, c2, 8.3, 8.4, -1, 1.3, 2.25, 0.8)
	ground(s, "moonFull", dim(c1, 0.8), 8.6, 1.34, 1.62, 2.35, 0.55, 0.15)
	shine(s, c2, 9, 1.32, 2.3, 0.4)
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
scenes.eclipse = function(c1, c2, ready)
	local s = begin("eclipse", 2.4, 1.2, 8.3, c2)
	local TOP = 8.3
	-- the two flames: coiling up round the body, then circling the moon until it goes out
	local function path(k: number, t: number): (number, number, number)
		local h = ease(0.02, 0.86, t)
		local a = k * PI - 1.25 + 1.35 * TAU * h + 3.6 * math.max(0, t - 0.6)
		local r = mix(2.35, 3.05, h)
		return cos(a) * r, 0.3 + (TOP - 0.3) * h - 0.45 * sin(a) * h, sin(a) * r - 0.6 * h
	end
	for k = 0, 1 do
		table.insert(s.actors, {
			kind = "band",
			texture = "bandSoft",
			color = c1,
			color2 = c2,
			count = 6,
			node = function(t, u)
				local x, y, z = path(k, math.max(0, t - 0.34 * u))
				return x, y, z, mix(1, 0.15, u), 0.95 * (1 - u) * shown(0, 0.08, 2.1, 0.3, t), 0, 0, 0
			end,
		})
		table.insert(s.actors, {
			kind = "image",
			texture = "fireTongue",
			color = WHITE,
			color2 = "#8E9CFF",
			pose = function(t)
				local x, y, z = path(k, t)
				local d = 1.7 * (1 + 0.1 * sin(21 * t + k))
				return x,
					y + 0.45,
					z,
					0,
					0,
					0.12 * sin(14 * t + k * 2),
					d * 0.8,
					d * 1.2,
					0,
					shown(0, 0.08, 2.15, 0.25, t)
			end,
		})
	end
	-- the same crown on the ground, turning: the light round the shadow the figure stands in
	table.insert(s.actors, {
		kind = "flat",
		texture = "corona",
		color = c1,
		stay = true,
		pose = function(t)
			local d = 13.5 * (0.35 + 0.65 * out(0.88, 1.25, t))
			return 0,
				0.07,
				0,
				0,
				0.9 * (t - 0.9) + 2 * into(1.72, 2.15, t),
				0,
				d,
				d,
				0,
				0.8 * shown(0.88, 0.1, 2.15, 0.45, t)
		end,
	})
	shine(s, "#7C6CF0", 7.5, 0.9, 2.1, 0.7)
	local function size(t: number): number
		return spring(0.8, 1.1, t) * (1 - into(1.78, 2.05, t))
	end
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = c2,
		pose = function(t)
			local d = 6.6 * size(t)
			return 0, TOP, -2.1, 0, 0, 0, d, d, 0, if t < 0.8 then 0 else 0.75 * (1 - line(2, 2.15, t))
		end,
	})
	-- the uneven crown of fire, two of it turning against each other, with a few long tongues
	for i, row in { { 7.4, c2, -0.7, -1.9 }, { 6.3, c1, 1.1, -1.8 } } :: { { any } } do
		table.insert(s.actors, {
			kind = "image",
			texture = "corona",
			color = row[2],
			pose = function(t)
				local d = row[1] * size(t) * (1 + 0.03 * sin(13 * t + i))
				local turn = row[3] * (t - 0.8) + 4 * into(1.72, 2.05, t) + 1.9 * i
				return 0, TOP, row[4], 0, 0, turn, d, d, 0, if t < 0.8 then 0 else 1
			end,
		})
	end
	-- a smooth dark disc, 92% of the ring of light round it
	local RING = 2.75
	table.insert(s.actors, {
		kind = "image",
		texture = "ring",
		color = WHITE,
		color2 = c1,
		pose = function(t)
			local d = RING / 0.92 * size(t) -- the picture's line runs at 0.92 of its side
			return 0, TOP, if ready("moonFull") then -1.6 else -1.7, 0, 0, 0, d, d, 0, if t < 0.8 then 0 else 1
		end,
	})
	-- the dark moon: its own face, barely lit; until that picture is uploaded a dark ball
	local function dark(t: number, share: number): (number, number)
		local d = 0.92 * RING * size(t)
		return d / share, if t < 0.8 or d < 0.05 then 0 else 1
	end
	if ready("moonFull") then
		table.insert(s.actors, {
			kind = "image",
			texture = "moonFull",
			color = "#322A66",
			pose = function(t)
				local d, seen = dark(t, 0.81) -- the disc's share of the picture
				return 0, TOP, -1.75, 0, 0, 0.3 - 0.25 * t, d, d, 0, seen
			end,
		})
	else
		table.insert(s.actors, {
			kind = "solid",
			shape = "ball",
			color = "#0E0B1E",
			material = "SmoothPlastic",
			pose = function(t)
				local d, seen = dark(t, 1)
				return 0, TOP, -1.35, 0, 0, 0, d, d, d, seen
			end,
		})
	end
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
	local s = begin("howl", 2.4, 1.35, 8, c1)
	local W = LevelUpScene.WOLF
	local MID = 8.3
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
						local d = 0.72 * spring(from, from + 0.25, t) * (1 + 0.15 * sin(9 * t + 2 * i + k))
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
			local up = 0.8 * into(1.85, 2.4, t)
			return x, y + up, -0.6, 0, 0, lift(t), W.size, W.size, 0, 0.96 * shown(0.62, 0.3, 2.4, 0.5, t)
		end,
	})
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = c2,
		pose = function(t)
			return -0.3, MID, -1.2, 0, 0, 0, 8, 7.4, 0, 0.85 * shown(0.4, 0.4, 2.4, 0.6, t)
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
	-- the voice: open arcs leaving the muzzle one after another, each wider and fainter
	for i = 0, 2 do
		local from = 1.06 + 0.2 * i
		table.insert(s.actors, {
			kind = "image",
			texture = "voiceArc",
			color = if i == 1 then WHITE else "#DCD0FF",
			pose = function(t)
				local u = line(from, from + 0.75, t)
				local x, y = at(W.mouth, t)
				local a = lift(t) + 0.12
				local d = 1.5 + 2 * u
				-- the arc itself lies at 0.3 of the picture right of its middle
				local far = 0.5 + 1.6 * u - 0.3 * d
				return x + cos(a) * far,
					y + sin(a) * far,
					-0.5,
					0,
					0,
					a,
					d,
					d,
					0,
					if u > 0 and u < 1 then (1 - u) ^ 0.6 else 0
			end,
		})
	end
	wave(s, c1, 8, 1.16, 1)
	shine(s, c1, 7, 1.1, 2.2, 0.45)
	table.insert(s.bursts, {
		at = 1.85,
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

-- 16. Moonrise: a great crescent rises straight up from behind the back, stars come out behind it, mist on the ground ---
scenes.moonrise = function(c1, c2)
	local s = begin("moonrise", 2.4, 1.3, 8.5, c1)
	local TOP, SIZE = 8, 5.5
	local function height(t: number): number
		return mix(2.2, TOP, ease(0.1, 0.95, t)) + 0.5 * into(1.9, 2.4, t)
	end
	table.insert(s.actors, {
		kind = "image",
		texture = "glow",
		color = c2,
		pose = function(t)
			return 0.3, height(t), -2.1, 0, 0, 0, 7.6, 7.6, 0, 0.5 * shown(0.1, 0.4, 2.4, 0.6, t)
		end,
	})
	table.insert(s.actors, {
		kind = "image",
		texture = "moonCrescent",
		color = c1,
		pose = function(t)
			-- the lit side is off the picture's middle: the crescent itself stands over the figure
			return -0.75,
				height(t),
				-1.7,
				0,
				0,
				rad(-16) + 0.03 * sin(3 * t),
				SIZE,
				SIZE,
				0,
				shown(0.05, 0.15, 2.4, 0.5, t)
		end,
	})
	-- its light on what it leaves behind it: a pale shaft down to the ground
	shaft(s, c2, c1, 7.3, 6, -2, 0.2, 2.15, 0.55, function(t)
		return height(t) - 1.2
	end)
	-- stars come out behind it one after another, in an arch from side to side, clear of its horn
	for i = 0, 8 do
		local a = rad(-82 + 164 * i / 8)
		local from = 0.86 + 0.055 * i
		local size = if i % 2 == 0 then 1.1 else 0.75
		table.insert(s.actors, {
			kind = "image",
			texture = "star",
			color = if i % 2 == 0 then WHITE else c1,
			extra = i % 4 == 1,
			pose = function(t)
				local flash = 1 + 0.5 * sin(PI * line(from, from + 0.3, t))
				local d = size * spring(from, from + 0.2, t) * flash * (1 + 0.12 * sin(8 * t + 2 * i))
				return sin(a) * 3.9,
					7.7 + cos(a) * 3.05 + 0.5 * into(1.9, 2.4, t),
					-2.3,
					0,
					0,
					0,
					d,
					d,
					0,
					if t < from then 0 else shown(from, 0.05, 2.35, 0.5, t)
			end,
		})
	end
	-- thin mist along the ground, moonlight on it
	ground(s, "dustRing", "#A9AEDC", 8.6, 0.1, 1.6, 2.35, 0.15, 0.35)
	shine(s, c1, 7.5, 0.85, 2.3, 0.5)
	table.insert(s.bursts, {
		at = 0.35,
		texture = "dust",
		color = "#D4D8F6",
		count = 16,
		x = 0,
		y = 0.7,
		z = -0.2,
		box = { 6.2, 0.2, 3.4 },
		spread = 95,
		speed = { 0.3, 0.9 },
		life = { 1.5, 1.95 },
		rise = 0,
		drag = 0.5,
		size = { 2.5, 3.6 },
		seen = { 0.24, 0 },
		spin = 14,
		stay = true,
	})
	return s
end

-- The effects of before 2026-12-23 (EffectsController.levelUpFx then): the flash, the stars, the ring wave, and "rings"
-- three waves more, "pillar" the pillar of light, "runes" the pillar over a rune circle. Only for NEEDS.
local function before(kind: string, c1: string, c2: string): Scene
	local s = begin(kind, 2.2, 0.12, 5, c1)
	s.light.range, s.light.brightness = 24, 3
	gleam(s, "glow", c1, 0, 3.5, 0, 5, 0, 0.3)
	local function ring(color: string, radius: number, at: number)
		table.insert(s.actors, {
			kind = "flat",
			texture = "ring",
			color = color,
			stay = true,
			pose = function(t)
				local u = line(at, at + 0.7, t)
				local d = 2 * radius * mix(0.3, 1, 1 - (1 - u) ^ 2)
				return 0, 0.08, 0, 0, 0, 0, d, d, 0, if t < at then 0 else 0.9 * (1 - u)
			end,
		})
	end
	ring(c1, 7, 0)
	if kind == "rings" then
		ring(c2, 7, 0.35)
		ring(c1, 9, 0.7)
	else
		for i, row in { { c1, 80, 40, 1, 6 }, { c2, 0.3, 0.2, 4, 22 } } :: { { any } } do
			table.insert(s.actors, {
				kind = "solid",
				shape = "rod",
				color = row[1],
				stay = true,
				pose = function(t)
					local u = 1 - (1 - line(0, 2.2, t)) ^ 2
					local d = row[4] + row[5] * u
					return 0, row[3], 0, 0, 0, 0, d, row[2], d, (0.9 - 0.05 * i) * (1 - u)
				end,
			})
		end
	end
	if kind == "runes" then
		ground(s, "magicCircle", c1, 12, 0, 0.1, 2.2, 0.9, 0.6)
	end
	table.insert(s.bursts, {
		at = 0,
		texture = "star",
		color = c2,
		count = 24,
		x = 0,
		y = 0.5,
		z = 0,
		spread = 35,
		speed = { 6, 15 },
		life = { 0.9, 1.6 },
		rise = 3,
		drag = 3,
		size = { 0.9, 0.5 },
		seen = { 1, 0 },
	})
	return s
end

-- The pictures a style is nothing without, and the effect it plays while one of them waits for its upload.
LevelUpScene.NEEDS = table.freeze({
	howl = { pictures = { "wolfHowl" }, before = "runes" },
	phases = { pictures = { "moonCrescent", "moonHalf", "moonFull" }, before = "rings" },
	moonrise = { pictures = { "moonCrescent" }, before = "pillar" },
} :: { [string]: { pictures: { string }, before: string } })

local function uploaded(key: string): boolean
	local entry = VfxTextures.get(key)
	return entry ~= nil and entry.id ~= ""
end

-- The scene of a level-up look (Logic/CosmeticRules.levelUpStyle); an unknown style plays the plain one. `whole`: as if
-- every picture were uploaded (the tests, the review frames).
function LevelUpScene.build(look: Look, whole: boolean?): Scene
	local needs = LevelUpScene.NEEDS[look.style]
	if needs and not whole then
		for _, key in needs.pictures do
			if not uploaded(key) then
				return before(needs.before, look.color, look.color2)
			end
		end
	end
	local make = scenes[look.style] or scenes.herald
	return make(look.color, look.color2, function(key)
		return whole == true or uploaded(key)
	end)
end

function LevelUpScene.has(style: string): boolean
	return scenes[style] ~= nil
end

LevelUpScene.STYLES = {} :: { string }
for style in scenes do
	table.insert(LevelUpScene.STYLES, style)
end
table.sort(LevelUpScene.STYLES)

-- What a scene holds at most, by the names of BUDGET (a spike counts once: it is one mesh, or two wedges; `neon` counts the
-- glowing parts themselves).
function LevelUpScene.cost(scene: Scene, reduced: boolean): { [string]: number }
	local out_ = { solids = 0, beams = 0, images = 0, flats = 0, particles = 0, emitters = 0, neon = 0 }
	for _, a in scene.actors do
		if not (reduced and a.extra) then
			if a.kind == "solid" then
				out_.solids += 1
				if (a.material or "Neon") == "Neon" then
					out_.neon += if a.shape == "spike" and not a.half then 2 else 1
				end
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
