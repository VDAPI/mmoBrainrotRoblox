--!strict
-- Which part of a held weapon its effect sits on (2026-12-25, owner: "the auras must fit the weapons"): the blade, the
-- head, the limbs, never the handle. Logic/WeaponWork works it out from the size of the model by the rules here; a model
-- they get wrong has its exact values in `models`. Pure data, no Roblox API.

local WeaponWork = {}

-- The measures of one model (Data/WeaponLooks.Asset.model), every field optional, all of them shares of its whole length
-- as `grip` and `hold` there: `from`, `to` = the working part's ends from the bottom; `wide`, `deep` = HALF of it along
-- +X (the edge, the face) and Z; `x`, `z` = its middle from the box's centre line. tools/weapons/prepare_glb.py prints
-- them. A bow has no `from` / `to` (both limbs), its `wide` = the riser's front from the palm.
export type Marks = {
	from: number?,
	to: number?,
	wide: number?,
	deep: number?,
	x: number?,
	z: number?,
}

-- The exact working part of a model, in the row of its own (Data/WeaponLooks.Asset.work; Logic/WeaponWork.index finds it),
-- studs in the Grip frame at the row's `length`: the origin in the palm (for an off-hand the centre of the thing), +Y to
-- the tip, +X the edge. A blade from the guard to the tip, a head from its bottom to its top, a bow from the end of the
-- lower limb to the end of the upper one; `width` = its whole width along X. It wins over the box and over `Marks`.
export type Work = { from: { number }, to: { number }, width: number }

-- The name of the second mesh of a rare weapon, under VaelthornWeapon / VaelthornOffhand: never measured, never glowing.
WeaponWork.ORNAMENT = "Ornament"

-- For example: sword1h_35 = { from = 0.31, to = 1, wide = 0.05, deep = 0.012, x = 0.01 },
WeaponWork.models = {} :: { [string]: Marks }

-- `tall` = the height of a head against the wider side of the model, held between `least` and `most` of its length;
-- `usual` = the measure (Logic/WeaponWork.measure, studs) at which an effect has its type's own size (WeaponFx.SEATS).
export type Rule = { tall: number, least: number, most: number, usual: number }

local function rule(tall: number, least: number, most: number, usual: number): Rule
	return table.freeze({ tall = tall, least = least, most = most, usual = usual })
end

WeaponWork.RULES = table.freeze({
	sword1h = rule(0, 0, 1, 2.4),
	saber1h = rule(0, 0, 1, 2.6),
	sword2h = rule(0, 0, 1, 3.2),
	dagger = rule(0, 0, 1, 2.4),
	spear2h = rule(1.3, 0.21, 0.26, 5.8),
	axe1h = rule(0.95, 0.26, 0.42, 1),
	mace1h = rule(1, 0.2, 0.42, 1),
	flail1h = rule(1.1, 0.24, 0.45, 0.85),
	scepter = rule(1.3, 0.2, 0.4, 0.65),
	wand = rule(1.4, 0.18, 0.4, 0.32),
	axe2h = rule(0.75, 0.22, 0.4, 1.9),
	halberd = rule(0.75, 0.22, 0.4, 1.5), -- a spear2h over HALBERD
	hammer2h = rule(0.66, 0.18, 0.36, 1.5),
	staff = rule(1.2, 0.13, 0.3, 0.85),
	runestaff = rule(1.3, 0.13, 0.32, 0.8),
	holystaff = rule(1.1, 0.13, 0.3, 0.9),
	shortbow = rule(0, 0, 1, 3.3),
	bow = rule(0, 0, 1, 4.1),
	longbow = rule(0, 0, 1, 5.1),
	crossbow = rule(0, 0, 1, 1.9),
	heavycrossbow = rule(0, 0, 1, 2.4),
	shield = rule(0, 0, 1, 2.2),
	tome = rule(0, 0, 1, 1.1),
	orb = rule(0, 0, 1, 0.8),
	relic = rule(0, 0, 1, 1.1),
} :: { [string]: Rule })

-- a spear whose head is wider than this (studs) is a halberd: its effect sits on its head as on an axe's
WeaponWork.HALBERD = 0.85

WeaponWork.HAND = 0.42 -- studs over the palm that belong to the fist: no effect starts there
WeaponWork.GROW = table.freeze({ power = 0.65, least = 0.8, most = 1.3 }) -- how the effect's size follows the measure
-- the glowing copy of a weapon stands `margin` studs off it for every whole share of its style's `grow`, the same on every
-- side, and never makes a side longer than `most` of it
WeaponWork.COVER = table.freeze({ margin = 0.5, most = 0.3 })
-- the particles: their size follows the effect's (`size` = the seat's size at which they are as in Data/CosmeticStyles),
-- their number the length they are spread over
WeaponWork.MOTES = table.freeze({ size = 0.95, least = 0.85, most = 1.25, span = 1.6, few = 0.85 })
-- The ribbon of a swing starts at this share of the working part, up to the tip: a whole blade's would cover the helmet.
WeaponWork.SWEEP = table.freeze({ blade = 0.55, staff = 0.4 } :: { [string]: number })
-- Flames that flare (Data/CosmeticStyles `flare`: round a head, and on a blade shorter than SHORT studs) fly this many
-- times faster: 0.6-0.8 studs over the tip; on an effect smaller than SMALL.size `more` of both, so a dagger or a wand
-- burns over the shoulder in the game's camera.
WeaponWork.TONGUE = 2.2
WeaponWork.SHORT = 1.8
-- (the lights, stars and leaves of the other effects grow by `lit` there and rise by `lift` studs per second squared)
WeaponWork.SMALL = table.freeze({ size = 0.8, more = 1.3, lit = 1.6, lift = 3 })
-- An off-hand joins the weapon's effect with a glow and `share` of its particles (the weapon keeps the rest); it has no
-- light, solid pieces or burning edge of its own. `veil` = how much of the glow is left on it. A shield glows on its rim
-- only, so its face stays to see: the copy is `out` studs wider on every side and `thin` of its thickness.
WeaponWork.OFFHAND = table.freeze({
	share = 0.35,
	veil = table.freeze({ shield = 0.7, book = 0.3, orb = 0.45 }),
	rim = table.freeze({ out = 0.05, thin = 0.4 }),
})

return WeaponWork
