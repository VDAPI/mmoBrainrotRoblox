--!strict
-- 2026-12-09 (owner: "I float in some places on invisible things"): who collides when a kit model replaces a
-- Blueprint slot (Util/BlueprintBuild, Util/KitAssets). Before, the slot's colliding shell pieces always stayed as
-- invisible collision. A city house's model is fitted to the lot's depth and shares one model across floor counts,
-- so the generator's 3-floor house (its roof, walls, chimney) stood invisible over a lower model: players walked and
-- stood in the air above the roofs.
--   * a slot placed on the server's shell level collides through its model's own parts, the hidden pieces are not
--     built (the model is the only thing a player can stand on) ...
--   * ... except the keys of Data/Kit.KEEP_PIECES (trees, undergrowth, town walls, bridges) and models with a Box or
--     Hull collision (Util/KitAssets.solidOk: a box round a colossus would be an invisible block): those keep their
--     hidden shell pieces, but only those inside the placed model's box (a hidden piece over the model's top or
--     beside it loses its collision).
-- Pure (no Roblox API): boxes are axis-aligned world boxes { min = {x, y, z}, max = {x, y, z} }.

local Kit = require("../Data/Kit")

local KitCollision = {}

export type Box = { min: { number }, max: { number } }

-- How far (studs) a hidden piece may reach past the model's box and still collide: a roof's eaves, a trunk's foot.
KitCollision.SLACK = 1
-- How far a hidden piece's top may rise over the model's top (a merlon's cap on a stretched wall piece).
KitCollision.TOP_SLACK = 0.5

-- Does the slot `key` collide through its kit model (true) or through its hidden shell pieces (false)?
function KitCollision.modelCollides(key: string): boolean
	for _, prefix in Kit.KEEP_PIECES do
		if string.sub(key, 1, #prefix) == prefix then
			return false
		end
	end
	return true
end

-- 2026-12-23 (miasto-plynnosc): the meshes of a Blender model (`<part>__<Material>`) that never collide when the model
-- collides by itself: skins, panes, flowers, gilt and small goods over a wall, a post or a box that does. Each was one
-- more collision body of every city house and street lamp. Water, cloth, boards, metal and stone keep theirs.
local TRIM: { [string]: boolean } = {
	brud = true,
	mech = true,
	fugi = true,
	okna = true,
	szyba = true,
	szklo = true,
	ogien = true,
	kwiaty = true,
	liscie = true,
	zloto = true,
	lina = true,
	kreda = true,
	chleb = true,
	jablka = true,
	gruszki = true,
}

-- Does the mesh `name` of a model that collides by itself collide? A name without a material always does.
function KitCollision.meshCollides(name: string): boolean
	local base = string.match(name, "^(.-)__%a+$")
	if not base then
		return true
	end
	for word in string.gmatch(base, "[^_]+") do
		if TRIM[word] then
			return false
		end
	end
	return true
end

-- Does a hidden shell piece with the world box `piece` keep its collision under a placed model with the world box
-- `model`? Its top must stay under the model's top and its centre within the model's footprint (both with slack).
function KitCollision.keepPiece(piece: Box, model: Box): boolean
	if piece.max[2] > model.max[2] + KitCollision.TOP_SLACK then
		return false
	end
	local s = KitCollision.SLACK
	for _, axis in { 1, 3 } do
		local mid = (piece.min[axis] + piece.max[axis]) / 2
		if mid < model.min[axis] - s or mid > model.max[axis] + s then
			return false
		end
		-- a piece hanging far past the side (a long beam) stands where nothing is drawn
		if piece.min[axis] < model.min[axis] - 4 * s or piece.max[axis] > model.max[axis] + 4 * s then
			return false
		end
	end
	return true
end

-- The axis-aligned world box of a box of half sizes `half` turned by the 3x3 rotation `r` (row-major, as
-- CFrame:GetComponents gives it) around `centre`.
function KitCollision.aabb(centre: { number }, r: { number }, half: { number }): Box
	local ext = {}
	for row = 0, 2 do
		ext[row + 1] = math.abs(r[row * 3 + 1]) * half[1]
			+ math.abs(r[row * 3 + 2]) * half[2]
			+ math.abs(r[row * 3 + 3]) * half[3]
	end
	return {
		min = { centre[1] - ext[1], centre[2] - ext[2], centre[3] - ext[3] },
		max = { centre[1] + ext[1], centre[2] + ext[2], centre[3] + ext[3] },
	}
end

return KitCollision
