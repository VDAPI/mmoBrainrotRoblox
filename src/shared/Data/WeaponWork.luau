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
-- lower limb to the end of the upper one, a crossbow's prod from horn to horn (along Z, one Y; `width` = its thickness); `width` = its whole width along X. It wins over the box and over `Marks`.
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
WeaponWork.SWEEP = table.freeze({ blade = 0.55, staff = 0.9 } :: { [string]: number })
-- ... on a staff and on a hidden weapon (HIDDEN), whose tips fly by the helmet, it lies `PAST` studs farther out; the weapon's own ribbon of a signature is this share as wide there
WeaponWork.PAST = 0.3
WeaponWork.NARROW = 0.7
-- Flames that flare (Data/CosmeticStyles `flare`) round a head fly this many times faster: 0.6-0.8 studs over the tip.
WeaponWork.TONGUE = 2.2
-- On a halberd they stay on the metal: no flame bigger than `share` of the head, `high` times as fast, rising by `lift`
-- studs per second squared less.
WeaponWork.CLING = table.freeze({ share = 0.45, high = 0.4, lift = -2.4 })
-- A blade or a small head whose tip is nearer to the palm than `reach` studs (a dagger, a short sword, a wand) is hidden
-- behind the wearer's pauldron in the game's camera: its particles are born on its outer part, from the share `from` of
-- it to `past` studs over the tip, `out` studs away from the body, `lit` times bigger, and rise by `lift` studs per second
-- squared more. A flame there is a tongue along the blade, `flame` times bigger, in a haze `haze` times as big.
WeaponWork.BLADE = 1.2 -- the flames of a long blade
WeaponWork.HAZE = 0.7 -- the size of a flame's haze on any blade: the steel shows through
WeaponWork.HIDDEN = table.freeze({
	reach = 1.95,
	from = 0.45,
	past = 0.25,
	out = 0.4,
	lit = 2.1,
	most = 1.6, -- studs: no light, star or whirl grows bigger by it
	lift = 1.6,
	flame = 1.45,
	high = 2.6, -- how many times as fast that tongue goes, along the blade and off the tip
	fall = -1.5, -- ... and how much less it rises
	haze = 1.1,
	more = 1.3, -- of a flame round a small head
	flake = 1.3, -- of a great snowflake (Data/WeaponFx flakes), which sits by the tip there
	back = table.freeze({ wand = true } :: { [string]: boolean }), -- held the other way round: +Z is the body's side
})
-- The weapons of which the game's camera sees little past the helmet: layers with `behind` are that many times bigger there.
WeaponWork.BEHIND = table.freeze({
	sword1h = true,
	saber1h = true,
	axe1h = true,
	mace1h = true,
	flail1h = true,
	scepter = true,
	spear2h = true,
	halberd = true,
} :: { [string]: boolean })
-- The layers marked `lead` (Data/CosmeticStyles) carry an effect that has no solid pieces. From behind only the point of a
-- spear and the outer half of a sword's blade are seen past the helmet, so there they are `more` times bigger again, no
-- end of theirs over `most` studs, and born between the shares `from` and `to` of the working part, `past` studs nearer to
-- the tip and `out` studs away from the body.
local function lead(more: number, from: number, to: number, past: number, out: number): Lead
	return table.freeze({ more = more, from = from, to = to, past = past, out = out })
end
export type Lead = { more: number, from: number, to: number, past: number, out: number }
WeaponWork.LEAD = table.freeze({
	spear2h = lead(1.5, 0.35, 1, 0.35, 0),
	halberd = lead(1.5, 0.3, 1, 0.35, 0),
	sword1h = lead(1.3, 0.5, 1, 0.1, 0.3),
	saber1h = lead(1.3, 0.5, 1, 0.1, 0.3),
} :: { [string]: Lead })
WeaponWork.LEAD_MOST = 1.6
-- A leading layer marked `calm` is `share` as big and `drop` studs nearer to the hand on these weapons.
WeaponWork.CALM = table.freeze({
	halberd = table.freeze({ drop = 0.25, share = 0.85 }),
} :: { [string]: { drop: number, share: number } })
-- The spots of a layer with `few` on a hidden weapon: from its tip in shares of its working part (of a stud at least), and
-- studs away from the body. Where such a layer leads it keeps `FEW_LEAD` of that rate.
WeaponWork.FEW = table.freeze({
	table.freeze({ -0.6, 0.45 }),
	table.freeze({ -0.15, 0 }),
	table.freeze({ 0.2, 0.5 }),
	table.freeze({ -0.3, 0.95 }),
})
WeaponWork.FEW_LEAD = 1.3
-- The spots of a layer with `prod` on a crossbow: studs over the top, studs from the front end, the share of the prod's
-- half; `rate` of its rate; `over` = studs over the middle line of a prod its row gives, so that it does not hide them.
WeaponWork.PROD = table.freeze({
	over = 0.08,
	rate = 0.7,
	spots = table.freeze({
		table.freeze({ 0.15, 0.25, -0.85 }),
		table.freeze({ 0.4, -0.3, 0.45 }),
		table.freeze({ -0.2, -0.3, 0.9 }),
		table.freeze({ 0.25, -0.85, -0.3 }),
	}),
})
-- The ribbon of a hidden weapon is not drawn where its tip is over the head: nearer than `side` studs to the body's middle
-- and higher than `high` over the root's.
WeaponWork.HELMET = table.freeze({ side = 1.25, high = 0.9 })
-- The glow of a spear ends this many studs before its butt: from behind the lit end was a lamp on the wearer's cape.
WeaponWork.BUTT = 0.7
-- An off-hand joins the weapon's effect with a glow and `share` of its particles (the weapon keeps the rest); it has no
-- light, solid pieces or burning edge of its own. `veil` = how much of the glow is left on it. A shield and a book glow
-- on their rim only (a book on its clasps too), so the face stays to see: the copy is `out` studs wider on every side and
-- `thin` of its thickness. An effect with
-- `marks` (Data/CosmeticStyles) shows them there instead, on SPOTS places of the edge, under a stronger glow (`marked`).
WeaponWork.OFFHAND = table.freeze({
	share = 0.35,
	veil = table.freeze({ shield = 0.7, book = 0.8, orb = 0.45 }),
	marked = table.freeze({ shield = 1, book = 1, orb = 0.7 }),
	rim = table.freeze({ out = 0.05, thin = table.freeze({ shield = 0.4, book = 0.9 }) }),
})
-- where those marks sit: degrees round the edge, and how fast each one beats against the others
WeaponWork.SPOTS = table.freeze({
	table.freeze({ 38, 1 }),
	table.freeze({ 142, 0.86 }),
	table.freeze({ 218, 1.12 }),
	table.freeze({ 322, 0.93 }),
})

return WeaponWork
