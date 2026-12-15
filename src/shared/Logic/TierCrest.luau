--!strict
-- 2026-12-15 arena_ranking_wdr (audit arena_ranking P2): the arena tier crests drawn in code (no picture to upload):
-- a shield of one bold numeral (Bronze I .. Grandmaster V) with a thick dark outline, a light rim and the tier's
-- colour (Data/UiPalette.league), "one bold symbol, a strong outline" like the emote icons (owner 2026-12-13). Pure
-- geometry here (Lune: tests/tiercrest.spec); UI/Components/TierCrest draws it from Frames.
--
-- A shield of width w and height h is the union of three boxes: the rounded cap at the top, the straight body under it
-- and a square turned 45 degrees whose upper half hides in the body and whose lower corner is the shield's point
-- (its side corners touch the body's lower corners, so the edges meet without a step). Every layer (outline, rim,
-- fill) is the same shield, the inner ones smaller and centred.

local Arena = require("../Data/Arena")

export type Box = { x: number, y: number, w: number, h: number }
export type Shape = {
	cap: Box, -- rounded (corner radius `radius`)
	radius: number,
	body: Box,
	point: { cx: number, cy: number, side: number }, -- a square of `side` turned 45 degrees round (cx, cy)
	bottom: number, -- y of the point
}
export type Layers = { width: number, outline: Shape, rim: Shape, fill: Shape, shine: Box }

local TierCrest = {}

TierCrest.ASPECT = 0.84 -- width / height
-- The numeral of each tier (the tier's place among Data/Arena.TIERS).
TierCrest.NUMERALS = table.freeze({ "I", "II", "III", "IV", "V", "VI", "VII" })

-- The shield of width w at (x, y) (its height w / ASPECT).
function TierCrest.shape(x: number, y: number, w: number): Shape
	local h = w / TierCrest.ASPECT
	local half = w / 2
	local joint = h - half -- y of the body's lower corners (the square's side corners)
	local capH = math.min(joint, w * 0.5)
	local radius = w * 0.2
	return {
		cap = { x = x, y = y, w = w, h = capH },
		radius = radius,
		body = { x = x, y = y + capH / 2, w = w, h = joint - capH / 2 },
		point = { cx = x + half, cy = y + joint, side = w / math.sqrt(2) },
		bottom = y + h,
	}
end

-- The layers of a crest `height` pixels high: the dark outline, the light rim inside it, the tier's fill, and the
-- shine (a box over the fill's upper part).
function TierCrest.layers(height: number): Layers
	local w = height * TierCrest.ASPECT
	local outline = math.max(1.5, height * 0.07)
	local rim = math.max(1, height * 0.05)
	local function inset(d: number): Shape
		local inner = w - 2 * d
		return TierCrest.shape(d, d, inner)
	end
	local fill = inset(outline + rim)
	return {
		width = w,
		outline = TierCrest.shape(0, 0, w),
		rim = inset(outline),
		fill = fill,
		shine = { x = fill.cap.x, y = fill.cap.y, w = fill.cap.w, h = fill.cap.h * 0.8 },
	}
end

-- The numeral of a tier id ("" for an unknown one).
function TierCrest.numeral(tier: string): string
	for i, t in Arena.TIERS do
		if t.id == tier then
			return TierCrest.NUMERALS[i] or tostring(i)
		end
	end
	return ""
end

return TierCrest
