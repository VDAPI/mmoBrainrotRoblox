--!strict
-- W28: geometry of an item slot's rarity frame (pure, tested in Lune; drawn by UI/Components/RarityFrame).
-- The frame lies inside the slot (inner stroke) so thick frames never touch the neighbours in a tight grid; its
-- width grows with the rarity (Data/Rarities `frame.thickness`, raised by the owner 2026-10-20, is the width at the
-- 64 px reference slot) and scales with the slot size, so a 40 px phone slot keeps the same proportions as an 84 px
-- smith slot. Everything the frame draws inside the slot (band + inner glow) stays within the icon's margin (ItemIcon
-- is 78 % of the slot).
-- R02 F0b-2 (hud.sloty P2, owner 2026-12-15 rodzina A): every rarity has its own SHAPE as well as its colour, so it reads
-- in greyscale and at 30-40 px: Common plain, Unique two studs on a diagonal, Heroic four studs and an inner rim,
-- Legendary brass corner fittings, a diamond crest on top and an outer light, Mythic the fittings with a lace stud, a
-- gem at the bottom and a breathing light. `shape(id)` gives the record, `fitting` / `crest` the pixel sizes; interaction
-- states never replace the frame (they draw a ring outside the slot, `ring`).

local Rarities = require("../Data/Rarities")

local RarityFrame = {}

RarityFrame.REFERENCE = 64 -- slot size (px) the data thickness is tuned for (Theme.Size.SlotSize)
RarityFrame.MIN_SCALE = 0.65
RarityFrame.MAX_SCALE = 1.3
RarityFrame.ICON_MARGIN = 0.11 -- free border around the icon, as a share of the slot side
RarityFrame.KEYLINE = 1 -- dark outer edge (px) that keeps light frames visible on parchment

local function round(value: number): number
	return math.floor(value * 2 + 0.5) / 2
end

-- Scale of the frame for a slot side (clamped: tiny slots keep a readable frame, huge ones do not get clumsy).
function RarityFrame.scale(size: number): number
	return math.clamp(size / RarityFrame.REFERENCE, RarityFrame.MIN_SCALE, RarityFrame.MAX_SCALE)
end

-- Width (px, step 0.5) of the coloured band of a rarity's frame in a slot of `size` px.
function RarityFrame.band(rarity: number?, size: number): number
	local r = Rarities.get(rarity or Rarities.COMMON)
	return math.max(1.5, round(r.frame.thickness * RarityFrame.scale(size)))
end

-- Width (px) of the inner glow strip measured from the slot edge (band included); never past the icon margin.
function RarityFrame.glow(rarity: number?, size: number): number
	local band = RarityFrame.band(rarity, size)
	return math.max(band, math.min(band * 1.8, size * RarityFrame.ICON_MARGIN))
end

-- Side (px) of a corner stud (Unique and better); 0 = no studs.
function RarityFrame.stud(rarity: number?, size: number): number
	local id = rarity or Rarities.COMMON
	if id < Rarities.UNIQUE then
		return 0
	end
	return math.max(4, round(RarityFrame.band(id, size) * 1.7))
end

-- audyt-plecak2 (P1): the count of diamonds (pips) on the slot's top edge = the rarity's level (Unique 1 ... Mythic
-- 4; Common none). Read without colour, without motion and at a low graphics level.
function RarityFrame.pips(rarity: number?): number
	return Rarities.get(rarity or Rarities.COMMON).frame.pips
end

-- Side (px) of one pip (a square turned 45 degrees: its width on screen is side * sqrt 2); 0 = no pips.
function RarityFrame.pip(rarity: number?, size: number): number
	if RarityFrame.pips(rarity) <= 0 then
		return 0
	end
	return math.max(3.5, round(5 * RarityFrame.scale(size)))
end

-- Distance (px) between the centres of two pips and the width of the whole row.
function RarityFrame.pipPitch(rarity: number?, size: number): number
	return round(RarityFrame.pip(rarity, size) * 1.6)
end

function RarityFrame.pipRow(rarity: number?, size: number): number
	local n = RarityFrame.pips(rarity)
	if n <= 0 then
		return 0
	end
	return (n - 1) * RarityFrame.pipPitch(rarity, size) + RarityFrame.pip(rarity, size) * math.sqrt(2)
end

-- Legendary's gold corner brackets: arm length and thickness (px) of each L.
function RarityFrame.corner(size: number): (number, number)
	local scale = RarityFrame.scale(size)
	return math.floor(size * 0.24 + 0.5), math.max(2, round(2.5 * scale))
end

-- Mythic's double frame: the inner line's inset from the slot edge and its thickness (px), inside the icon margin.
function RarityFrame.double(rarity: number?, size: number): (number, number)
	local line = math.max(1, round(1.2 * RarityFrame.scale(size)))
	local inset = RarityFrame.band(rarity, size) + line
	return inset, line
end

-- Strength of the background tint at its bright edge (transparency: 1 = none). Common items get none.
function RarityFrame.tint(rarity: number?): number
	local id = rarity or Rarities.COMMON
	if id < Rarities.UNIQUE then
		return 1
	end
	return if id >= Rarities.LEGENDARY then 0.55 elseif id >= Rarities.HEROIC then 0.62 else 0.68
end

-- Shapes ------------------------------------------------------------------------------------------------------------

export type Shape = {
	studs: { string }, -- corners that carry a diamond stud: "tl" | "tr" | "bl" | "br"
	innerRim: boolean, -- a light 1 px rim just inside the band (Heroic: apart from the navy board)
	fittings: boolean, -- brass L-shaped fittings over the four corners (Legendary, Mythic)
	crest: string, -- "none" | "diamond" | "gem": ornament: a diamond on the top edge / a gem on the bottom edge
	lace: boolean, -- a small stud at the tip of each fitting (Mythic)
	outerGlow: boolean, -- the rarity light outside the slot
	motion: string, -- "none" | "shimmer" (Legendary) | "breathe" (Mythic)
}

local SHAPES: { [number]: Shape } = {
	[Rarities.COMMON] = table.freeze({
		studs = {},
		innerRim = false,
		fittings = false,
		crest = "none",
		lace = false,
		outerGlow = false,
		motion = "none",
	}),
	[Rarities.UNIQUE] = table.freeze({
		studs = { "tl", "br" },
		innerRim = false,
		fittings = false,
		crest = "none",
		lace = false,
		outerGlow = false,
		motion = "none",
	}),
	[Rarities.HEROIC] = table.freeze({
		studs = { "tl", "tr", "bl", "br" },
		innerRim = true,
		fittings = false,
		crest = "none",
		lace = false,
		outerGlow = false,
		motion = "none",
	}),
	[Rarities.LEGENDARY] = table.freeze({
		studs = {},
		innerRim = false,
		fittings = true,
		crest = "diamond",
		lace = false,
		outerGlow = true,
		motion = "shimmer",
	}),
	[Rarities.MYTHIC] = table.freeze({
		studs = {},
		innerRim = false,
		fittings = true,
		crest = "gem",
		lace = true,
		outerGlow = true,
		motion = "breathe",
	}),
}
for _, shape in SHAPES do
	table.freeze(shape.studs)
end

-- The shape of a rarity (Common for nil or an unknown id).
function RarityFrame.shape(rarity: number?): Shape
	return SHAPES[rarity or Rarities.COMMON] or SHAPES[Rarities.COMMON]
end

-- A short signature of the shape, the same for two rarities only if they look the same without colour.
function RarityFrame.signature(rarity: number?): string
	local s = RarityFrame.shape(rarity)
	return `{#s.studs}|{table.concat(s.studs, ",")}|{s.innerRim}|{s.fittings}|{s.crest}|{s.lace}|{s.outerGlow}`
end

-- Arm length (px) of a corner fitting: about a quarter of the slot, never under 8 px (readable on a 30 px slot).
function RarityFrame.fitting(rarity: number?, size: number): number
	if not RarityFrame.shape(rarity).fittings then
		return 0
	end
	return math.max(8, round(size * 0.25))
end

-- Side (px) of the crest diamond / gem; 0 = none. At least 6 px, about 15% of the slot.
function RarityFrame.crest(rarity: number?, size: number): number
	if RarityFrame.shape(rarity).crest == "none" then
		return 0
	end
	return math.max(6, round(size * 0.15))
end

-- Width (px) of the rarity light outside the slot (Legendary, Mythic); 0 = none. Stays inside the state ring.
function RarityFrame.outer(rarity: number?, size: number): number
	if not RarityFrame.shape(rarity).outerGlow then
		return 0
	end
	return math.clamp(round(size * 0.05), 2, 4)
end

-- The interaction ring (hover, selected, drop ok / bad) lies this many px OUTSIDE the slot (Theme.RarityFrame.Ring).
RarityFrame.RING = 5

-- The ring's offset for a slot side: 5 px on the 64 px slot, 4 px on small phone slots (<= 44 px).
function RarityFrame.ring(size: number): number
	return if size <= 44 then RarityFrame.RING - 1 else RarityFrame.RING
end

-- The smallest gap (px) between slots in a grid so neighbouring rings do not overlap.
function RarityFrame.gap(size: number): number
	return RarityFrame.ring(size) + 1
end

return table.freeze(RarityFrame)
