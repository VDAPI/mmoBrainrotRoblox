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

-- walka-B: one row of the hit recipe (Logic/HitFeel): the freeze of the bodies (s; `heavy` for heavy weapons and the
-- weight of skills, never under HitFx.minFrames frames), the body flash (`flash` opacity 0..1 of the fill, `flashSeconds`
-- its fade, `flashColor` "#RRGGBB"), our camera's jolt towards the blow (`shake` strength, Vfx/CameraShake; 0 = none),
-- the sound on top of the material and the weapon (`sound`, a Data/Sfx key; nil = none) and the body's lean away from
-- the blow (`lean` x the plan's flinch).
export type Tier = {
	hitstop: number,
	heavy: number?,
	flash: number,
	flashSeconds: number,
	flashColor: string,
	shake: number,
	sound: string?,
	lean: number,
	star: boolean?, -- the gold star of a critical (Vfx/WkFx.crit), attacks and skills alike
}

-- 2026-12-23: how a body struck by a skill of an element answers (Logic/SkillJuice.answer; colours and times only, no
-- particles): the flash of an ordinary hit (`color`, `flash` opacity, `seconds`; `twice` = two short flashes), and what
-- the element makes of the weight's stop (`stop` x) and lean (`lean` x). A critical and the kill keep their own flash.
export type ElementFlash = {
	color: string,
	flash: number,
	seconds: number,
	stop: number,
	lean: number,
	twice: boolean?,
}

local byElement: { [string]: ElementFlash } = {
	fire = { color = "#FF9A3C", flash = 0.5, seconds = 0.28, stop = 1, lean = 1 },
	-- frozen stiff: it stands longer and gives less
	ice = { color = "#BFE8FF", flash = 0.5, seconds = 0.22, stop = 1.4, lean = 0.7 },
	lightning = { color = "#C9B8FF", flash = 0.5, seconds = 0.1, stop = 1, lean = 1.2, twice = true },
	poison = { color = "#B6F27A", flash = 0.5, seconds = 0.2, stop = 1, lean = 1 },
	light = { color = "#FFE7A0", flash = 0.5, seconds = 0.2, stop = 1, lean = 1 }, -- the Cleric's skills
}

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

-- walka-B (audits walka-trafienia P1-P4 and walka-reakcje P4, SPOJNE 4, 5, 9): the hit recipe in four rows, one look
-- for an attack and a skill alike: an ordinary hit, a strong one (a critical), the killing blow and a blow on a player
-- (warm, never white like a monster; the screen's warm edges only on our own: `hurt` below).
local tiers: { [string]: Tier } = {
	normal = {
		hitstop = 0.04,
		heavy = 0.06,
		flash = 0.6,
		flashSeconds = 0.15,
		flashColor = "#FFFFFF",
		shake = 0,
		lean = 1,
	},
	strong = {
		hitstop = 0.09,
		flash = 0.7,
		flashSeconds = 0.18,
		flashColor = "#FFE7A6",
		shake = 0.18,
		sound = "hit.crit",
		lean = 1.5,
		star = true,
	},
	kill = {
		hitstop = 0.09,
		flash = 1,
		flashSeconds = 0.22,
		flashColor = "#FFFFFF",
		shake = 0.28,
		sound = "skill.execute", -- the Warrior's finishing chop (an existing key: no new upload)
		lean = 1.6,
	},
	hurt = {
		hitstop = 0,
		flash = 0.4,
		flashSeconds = 0.15,
		flashColor = "#FFB27A",
		shake = 0.3,
		lean = 1,
	},
}

return table.freeze({
	tiers = table.freeze(tiers),
	-- a freeze lasts at least this many frames of the device (2 at 30 fps = 0.067 s), at most maxHitstop s
	minFrames = 2,
	maxHitstop = 0.16,
	-- 2026-12-23: a body stands still at most once in this many seconds (areas tick every 0.4-0.5 s, a party hits together);
	-- a critical and the killing blow always stop it
	stopEvery = 0.25,
	-- the caster of a skill stands still with his blow only this close to the struck body (studs, flat)
	casterReach = 12,
	byElement = table.freeze(byElement),
	throwLean = 1.5, -- a skill that throws the body back leans it this much more
	leanMax = 2, -- the strongest lean of all factors together
	-- two flashes of lightning this far apart (s), at most once in twiceEvery s on one body (flicker)
	twiceGap = 0.06,
	twiceEvery = 0.4,
	-- the option "Hit feel" (settings.shake): 0..feelMax, default 1; scales the flash, the sparks, the freeze, the jolt and
	-- the screen's edges
	feelMax = 1.5,
	feelStep = 0.25,
	-- a killing blow while Auto Hunt runs, or another player's, feels this much of it (the freeze, the flash, the jolt)
	quietKill = 0.5,
	-- Elite II killed by us: a small camera nudge (strength) on top of the killing blow's
	elite2Shake = 0.35,
	-- weapons whose ordinary hit freezes for `heavy` (the weapon's WeaponType)
	heavyWeapons = table.freeze({
		sword2h = true,
		axe2h = true,
		hammer2h = true,
		spear2h = true,
		mace1h = true,
		flail1h = true,
		heavycrossbow = true,
	}) :: { [string]: boolean },
	-- a blow on us of at least minPct of our max HP glows the screen's edge on the monster's side, warm orange (no red, no
	-- drops): from alpha `low` at minPct up to `high` at fullPct; `seconds` its fade; under the low-HP vignette's line
	-- (Config.LowHp.onPct) only a short flash (`lowSeconds`, at most `lowAlpha`) that never adds up over the vignette;
	-- the jolt of such a blow grows from the hurt row's shake to `shakeFull`
	hurt = table.freeze({
		color = "#FF8A3D",
		minPct = 8,
		fullPct = 30,
		low = 0.3,
		high = 0.6,
		seconds = 0.4,
		lowSeconds = 0.14,
		lowAlpha = 0.3,
		shakeFull = 0.5,
	}),
	-- walka-B (P7, a phone): others' hits spark only this close (studs) and with this share of the sparks; a phone keeps
	-- at most phoneFlashes body flashes (Highlights) at once
	otherSparkRadius = 40,
	otherSparkShare = 0.5,
	phoneFlashes = 8,
	byMaterial = table.freeze(byMaterial),
	default = "flesh",
	player = "armor",
	-- A critical hit: a gold impactFlash this much bigger than a material's flash, and more sparks.
	-- (walka-B: the freeze is the recipe's `strong` row)
	crit = table.freeze({ flashScale = 1.6, countMul = 1.5 }),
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
