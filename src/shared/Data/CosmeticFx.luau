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
	texture: string?, -- Data/VfxTextures key of its particles (nil: the plain default)
	-- 2026-12-11: born on a shell round the body instead of in its part (the aura: inside the root the figure hid it):
	-- `ring` studs from the root's axis, `span` the lowest and highest point above the root's centre
	ring: number?,
	span: { number }?,
}

export type Trail = {
	height: number, -- studs from the root's centre to each attachment (above and below)
	life: number, -- seconds a point of the ribbon lasts
	alpha: { number }, -- transparency at the root and at the end
	light: number,
	brightness: number?, -- Trail.Brightness (2026-12-12)
}

-- every emitter: born in its part's volume, the same life and fade
-- Owner 2026-12-11 ("the aura can't be seen in the wardrobe, weapon effects and trails weak or not visible at all"):
-- the aura was born inside the root (the body hid it), 0.45 studs, 80 % clear at best; now it rises on a shell round
-- the body with a soft glow inside, bigger and opaque at birth; weapon motes and the trail bigger and brighter.
local LIFE = table.freeze({ 0.8, 1.4 })
local ALPHA = table.freeze({ 0.2, 1 })
local BRIGHT = table.freeze({ 0, 1 })

-- The aura: motes rising on a shell round the body (from the feet to over the head).
CosmeticFx.AURA = table.freeze({
	rate = 28,
	life = table.freeze({ 1.0, 1.6 }),
	speed = 0.5,
	size = 0.7,
	alpha = BRIGHT,
	light = 1,
	rise = 1.8,
	texture = "star",
	ring = 1.6,
	span = table.freeze({ -3, 2.4 }),
}) :: Emitter

-- The aura's glow: a few big soft lights in the body's colour round it (on the root).
CosmeticFx.AURA_GLOW = table.freeze({
	rate = 5,
	life = table.freeze({ 1.0, 1.6 }),
	speed = 0.3,
	size = 3.4,
	alpha = table.freeze({ 0.6, 1 }),
	light = 1,
	rise = 0.4,
	texture = "glow",
}) :: Emitter

-- Owner 2026-12-12 ("auras, trails and weapon effects still need sorting out"): an aura also sends glowing rings out
-- over the ground from the feet (flat particles of the "ring" texture growing from `from` to `to` studs) and lights the
-- ground round the character in its colour; the motes take the aura's own texture (CosmeticFx.auraTexture).
CosmeticFx.AURA_RING = table.freeze({
	rate = 1.4,
	life = 1.5,
	from = 2.5,
	to = 7,
	alpha = table.freeze({ 0.15, 1 }),
	light = 1,
	texture = "ring",
	lift = 2.85, -- studs under the root's centre (just over the soles)
})
CosmeticFx.AURA_LIGHT = table.freeze({ brightness = 1.6, range = 11 })

-- The motes' texture of an aura by its theme (its id): embers, ice shards, a shadow swirl, else stars (single images
-- only: a viewport decal cannot play a flipbook).
function CosmeticFx.auraTexture(id: string): string
	local lower = string.lower(id)
	if string.find(lower, "ember") or string.find(lower, "bloodrose") or string.find(lower, "hearth") then
		return "spark"
	elseif string.find(lower, "frost") or string.find(lower, "winter") or string.find(lower, "rime") then
		return "iceShard"
	elseif string.find(lower, "shadow") then
		return "swirl"
	end
	return "star"
end

-- The weapon effect: slow motes round the held weapon's main part.
CosmeticFx.WEAPON = table.freeze({
	rate = 30,
	life = LIFE,
	speed = 0.8,
	size = 0.55,
	alpha = BRIGHT,
	light = 1,
	rise = 0.4,
	texture = "star",
}) :: Emitter

-- The weapon's glow: a light of the main colour on every weapon effect (world only).
CosmeticFx.WEAPON_LIGHT = table.freeze({ brightness = 1.2, range = 7 })

-- A weapon effect with a second colour (the arena looks, the VIP and season weapons): its motes fade from the main
-- colour into the second, and these sparks of the second colour fly out faster and brighter.
CosmeticFx.WEAPON_SPARKS = table.freeze({
	rate = 10,
	life = LIFE,
	speed = 1.6,
	size = 0.3,
	alpha = ALPHA,
	light = 1,
	rise = 0,
	texture = "spark",
}) :: Emitter

-- The weapon's swing trail: a short ribbon along the blade in the effect's colours (world only: it shows in swings).
CosmeticFx.WEAPON_TRAIL = table.freeze({ life = 0.22, alpha = table.freeze({ 0.3, 1 }), light = 1 })

-- The trail's sparkles: left behind at the feet as the character walks (in the trail's colours, staying where born).
CosmeticFx.TRAIL_SPARKS = table.freeze({
	rate = 22,
	life = table.freeze({ 0.7, 1.2 }),
	speed = 0.3,
	size = 0.5,
	alpha = table.freeze({ 0, 1 }),
	light = 1,
	rise = 0.8,
	texture = "spark",
}) :: Emitter

-- The trail: a band from the trail's colour to its second one, as tall as the root.
CosmeticFx.TRAIL = table.freeze({
	height = 1.6,
	life = 0.9,
	alpha = table.freeze({ 0, 1 }),
	light = 1,
	brightness = 2.5,
}) :: Trail

return CosmeticFx
