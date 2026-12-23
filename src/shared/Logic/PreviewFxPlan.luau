--!strict
-- The plan of the wardrobe's effect stand-ins (Vfx/PreviewFx, owner 2026-12-09: "the previews don't work": a
-- ViewportFrame draws no particles, trails or beams). Pure: how many particles a layer of Data/CosmeticStyles lets out
-- in a frame, how a particle grows or shrinks and fades over its life, the path behind the figure along which a trail's
-- particles are born, and which pieces a level-up style plays (as Controllers/EffectsController.levelUpFx does in the world).

local PreviewFxPlan = {}

-- The trail's path: as long as a trail behind a running character (shortened for the small window), bent as if the
-- figure had just run a bend, rippling slowly (SEGMENTS: the steps the tests walk along it).
PreviewFxPlan.TRAIL = table.freeze({
	start = 0.45, -- studs behind the root where the ribbon starts
	length = 4.6,
	bend = 1.3, -- studs sideways at its end
	ripple = 0.16, -- studs of the slow wave
	speed = 2.2, -- the wave's phase per second
	segments = 14,
})

-- A level-up repeats while it is tried on, every REPEAT seconds (the burst lasts about 2.2 s).
PreviewFxPlan.REPEAT = 3.4
-- The window is small: the level-up's stars and shards fly at this share of their speed in the world.
PreviewFxPlan.SPEED_SHARE = 0.45

-- How many motes `rate` per second lets out over `dt` seconds, with the fraction carried to the next frame.
function PreviewFxPlan.count(carry: number, rate: number, dt: number): (number, number)
	local total = carry + rate * math.max(0, dt)
	local n = math.floor(total)
	return n, total - n
end

-- A particle's size and transparency at `t` (0 = born, 1 = gone): from size[1] to size[2] (2026-12-12: some grow,
-- like mist and smoke) and from alpha[1] to alpha[2]; with `hold` it keeps alpha[1] until that share of its life.
function PreviewFxPlan.look(size: { number }, alpha: { number }, t: number, hold: number?): (number, number)
	local u = math.clamp(t, 0, 1)
	local from = hold or 0
	local v = if from < 1 then math.clamp((u - from) / (1 - from), 0, 1) else 0
	return size[1] + (size[2] - size[1]) * u, alpha[1] + (alpha[2] - alpha[1]) * v
end

-- The width share of a flat scrap turning over `turns` half-turns in its life, at `t`: 0 edge-on, 1 face-on (never
-- thinner than its curl shows).
function PreviewFxPlan.turned(turns: number, t: number): number
	return math.max(0.2, math.abs(math.sin(math.pi * turns * t)))
end

-- The path's point at `u` (0 = at the root, 1 = its end) at `clock` seconds, in the root's frame (x right, z back):
-- behind the figure, bending to one side and rippling.
function PreviewFxPlan.trailPoint(u: number, clock: number): (number, number)
	local p = PreviewFxPlan.TRAIL
	local z = p.start + u * p.length
	local x = p.bend * u * u + p.ripple * u * math.sin(u * 6 - clock * p.speed)
	return x, z
end

export type Burst = {
	flash: boolean, -- the flash at the chest
	stars: boolean, -- the fountain of stars in the second colour
	rings: number, -- ring waves at the feet (one opens every style; "rings" and "frost" add more)
	pillar: boolean, -- the column of light
	circle: boolean, -- the rune circle on the ground ("runes")
	embers: boolean, -- rising embers ("embers")
	shards: boolean, -- falling ice shards ("frost")
}

-- What a level-up style plays (Logic/CosmeticRules.levelUpStyle; EffectsController.levelUpFx in the world).
function PreviewFxPlan.burst(style: string): Burst
	local out: Burst = {
		flash = true,
		stars = true,
		rings = 1,
		pillar = false,
		circle = false,
		embers = false,
		shards = false,
	}
	if style == "rings" or style == "frost" then
		out.rings = 4
		out.shards = style == "frost"
	else
		out.pillar = true
		out.circle = style == "runes"
		out.embers = style == "embers"
	end
	return out
end

return PreviewFxPlan
