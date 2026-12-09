--!strict
-- The effect cosmetics (Data/Cosmetics kinds "aura", "trail", "weapon") in numbers, shared by the effect on a character
-- in the world (Util/CosmeticLook: a ParticleEmitter on the root, a Trail between two attachments of the root, a
-- ParticleEmitter on the weapon) and its stand-in in the wardrobe's preview (Vfx/PreviewFx, 2026-12-09: a ViewportFrame
-- draws no particles or trails), so the two never drift apart.

local CosmeticFx = {}

export type Emitter = {
	rate: number, -- particles per second
	life: { number }, -- seconds, the shortest and the longest
	speed: number, -- studs per second at most (at least half of it), in any direction
	size: number, -- studs at birth, shrinking to nothing
	alpha: { number }, -- transparency at birth and at the end
	light: number, -- LightEmission
	rise: number, -- studs per second squared upwards
}

export type Trail = {
	height: number, -- studs from the root's centre to each attachment (above and below)
	life: number, -- seconds a point of the ribbon lasts
	alpha: { number }, -- transparency at the root and at the end
	light: number,
}

-- every emitter: born in its part's volume, the same life and fade
local LIFE = table.freeze({ 0.8, 1.4 })
local ALPHA = table.freeze({ 0.2, 1 })

-- The aura: motes round the body rising (on the HumanoidRootPart).
CosmeticFx.AURA = table.freeze({
	rate = 14,
	life = LIFE,
	speed = 1.5,
	size = 0.45,
	alpha = ALPHA,
	light = 0.7,
	rise = 2.5,
}) :: Emitter

-- The weapon effect: slow motes round the held weapon's main part.
CosmeticFx.WEAPON = table.freeze({
	rate = 18,
	life = LIFE,
	speed = 0.6,
	size = 0.3,
	alpha = ALPHA,
	light = 0.7,
	rise = 0,
}) :: Emitter

-- A weapon effect with a second colour (the arena looks, the VIP and season weapons): its motes fade from the main
-- colour into the second, and these sparks of the second colour fly out faster and brighter.
CosmeticFx.WEAPON_SPARKS = table.freeze({
	rate = 6,
	life = LIFE,
	speed = 1.4,
	size = 0.18,
	alpha = ALPHA,
	light = 1,
	rise = 0,
}) :: Emitter

-- The trail: a band from the trail's colour to its second one, as tall as the root.
CosmeticFx.TRAIL = table.freeze({
	height = 0.9,
	life = 0.45,
	alpha = table.freeze({ 0.2, 1 }),
	light = 0.6,
}) :: Trail

return CosmeticFx
