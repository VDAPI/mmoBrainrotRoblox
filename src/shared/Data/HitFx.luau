--!strict
-- Hit sparks of basic attacks by the target's material (S113, DESIGN-16 §5): texture key (Data/VfxTextures), colour,
-- count (before Config.Vfx limits and low quality), speed and life; `flash` adds Library.impactFlash, `puff` a small
-- smokePuff. The material comes from the same resolver as the hit sounds (S111, Logic/SfxRules.material: the look's
-- hitSound, the family's, flesh); players count as `player` ("armor"). Looks only.
export type Spark = {
	key: string,
	color: string, -- "#RRGGBB"
	count: number,
	speed: { number }, -- { min, max } studs/s
	life: { number }, -- { min, max } seconds
	gravity: number, -- studs/s² down
	flash: boolean?,
	puff: boolean?,
}

export type Mark = { radius: number, arc: number, tilt: number }

local byMaterial: { [string]: Spark } = {
	armor = {
		key = "spark",
		color = "#FFE3A0",
		count = 14,
		speed = { 12, 26 },
		life = { 0.15, 0.35 },
		gravity = 45,
		flash = true,
	},
	stone = {
		key = "spark",
		color = "#E2D8C6",
		count = 9,
		speed = { 8, 18 },
		life = { 0.2, 0.45 },
		gravity = 50,
		flash = true,
		puff = true,
	},
	wood = {
		key = "spark",
		color = "#B8895A",
		count = 10,
		speed = { 6, 15 },
		life = { 0.25, 0.5 },
		gravity = 40,
		flash = true,
	},
	bone = {
		key = "iceShard",
		color = "#EDE6D6",
		count = 9,
		speed = { 6, 13 },
		life = { 0.25, 0.45 },
		gravity = 45,
		flash = true,
	},
	-- owner 2026-12-07 ("dynamiczne"): the most common hit had no flash and dark sparks only, lost on dark hides; a
	-- white flash now marks every hit (no red: no blood)
	flesh = {
		key = "darkSpark",
		color = "#5A4C44",
		count = 10,
		speed = { 5, 12 },
		life = { 0.25, 0.45 },
		gravity = 55,
		flash = true,
	},
	slime = {
		key = "poisonBubble",
		color = "#7ACB3A",
		count = 6,
		speed = { 3, 8 },
		life = { 0.4, 0.6 },
		gravity = 20,
		flash = true,
	},
}

return table.freeze({
	byMaterial = table.freeze(byMaterial),
	default = "flesh",
	player = "armor",
	-- A critical hit: a gold impactFlash this much bigger than a material's flash, and more sparks.
	-- walka-wk: and both bodies freeze `hitstop` seconds (scaled by the "Hit feel" option)
	crit = table.freeze({ flashScale = 1.6, countMul = 1.5, hitstop = 0.05 }),
	flashSize = 2.4, -- studs of the material's white impactFlash
	-- Owner 2026-12-07 ("dynamiczne"): a blade's basic hit cuts a quick crescent across the target, along the blow
	-- (Vfx/Library.slash: the Blender fx_slash mesh, else the painted arc) in the weapon's rarity colour whitened by
	-- `white`; `radius` studs, `arc` degrees, rolled up to `tilt` degrees either way; a critical one `critScale` bigger.
	-- Smashes keep their dust, chips and smoke; ranged motions their shots.
	marks = table.freeze({
		slash1h = table.freeze({ radius = 2.6, arc = 100, tilt = 35 }),
		slash2h = table.freeze({ radius = 3.4, arc = 130, tilt = 25 }),
		thrust = table.freeze({ radius = 3.2, arc = 22, tilt = 10 }),
	}) :: { [string]: Mark },
	markWhite = 0.45,
	markCritScale = 1.3,
	puffSize = 0.6, -- size of the material's smokePuff
	smashTint = "#B8A888", -- the smoke of a smash (mace, hammer) at the target
	surface = 0.6, -- the sparks start this share of the root's half width in front of the target's centre
})
