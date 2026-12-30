--!strict
-- Colours of a Blender class kit (Data/ClassKits): every colour role of the kit from the outfit's colours; which piece is
-- which, and how a chest piece keeps off the face on a body bigger than the modelled one.

local ClassKits = require("../Data/ClassKits")
local ClassKitPieces = require("../Data/ClassKitPieces")

local ClassKit = {}

local function channels(hex: string): (number, number, number)
	local h = string.gsub(hex, "#", "")
	local r = tonumber(string.sub(h, 1, 2), 16) or 128
	local g = tonumber(string.sub(h, 3, 4), 16) or 128
	local b = tonumber(string.sub(h, 5, 6), 16) or 128
	return r, g, b
end

-- `hex` towards white (shade > 0) or black (shade < 0).
function ClassKit.shade(hex: string, shade: number): string
	local r, g, b = channels(hex)
	local target = if shade > 0 then 255 else 0
	local t = math.clamp(math.abs(shade), 0, 1)
	local function mix(c: number): number
		return math.clamp(math.floor(c + (target - c) * t + 0.5), 0, 255)
	end
	return string.format("#%02X%02X%02X", mix(r), mix(g), mix(b))
end

-- Whether `kit` is a known kit (its pieces are listed).
function ClassKit.known(kit: string?): boolean
	return kit ~= nil and ClassKitPieces[kit] ~= nil
end

-- Owner 2026-12-07 (NPC kits): whether `kit` has a piece on the Head (a hat, a hood, a helmet): the hair is not worn
-- under it once the kit's model is placed (Util/AvatarBuild); a beard stays.
local headKits: { [string]: boolean } = {}
for kit, pieces in ClassKitPieces do
	for _, piece in pieces do
		if piece.attach == "Head" then
			headKits[kit] = true
			break
		end
	end
end

function ClassKit.coversHair(kit: string?): boolean
	return kit ~= nil and headKits[kit] == true
end

-- The hairstyle a sculpted head wears under the headwear of `kit` (Data/ClassKits.HAIR_UNDER) for the choice `hairId`;
-- nil = none is seen under it. Only for kits that cover the hair.
function ClassKit.hairUnder(kit: string?, hairId: string): string?
	if not kit or not ClassKits.HAIR_UNDER[kit] then
		return nil
	end
	return ClassKits.HAIR_UNDER_SWAP[hairId] or hairId
end

-- Role -> hex for an outfit's colours (missing outfit colours fall back to grey).
function ClassKit.colors(colors: { [string]: string? }): { [string]: string }
	local out: { [string]: string } = {}
	for name, role in ClassKits.ROLES do
		-- a role with both `from` and `hex` takes the outfit's colour when it has one, else its own hex
		local own = if role.from then colors[role.from] else nil
		local base = own or role.hex or (if role.from then colors.main else nil) or "#808080"
		out[name] = if role.shade and role.shade ~= 0
			then ClassKit.shade(base :: string, role.shade)
			else base :: string
	end
	return out
end

-- A piece's place on its live part (Util/AvatarBuild.placeKit): its centre and half extents along the part's axes.
export type Box = { x: number, y: number, z: number, hx: number, hy: number, hz: number }

-- Studio review 2026-12-09 (a big body: the fur collar up to the eyes): how far a chest piece must go down so it keeps
-- the height over the shoulders it was modelled with, grown as the head grows, not as the torso does (the head sits on
-- the torso and keeps its own size). `box` is the piece on the live UpperTorso, `restTop` its top over the part's centre
-- as modelled, `neckRest` the modelled part's half height, `partHalf` the live part's, `headGrow` the live head's
-- height over the modelled one. Only pieces that rise over the shoulders in front of the neck and around the middle (a
-- collar, a mantle, a hood down) move, and only down: a pauldron or a cape at the back keeps its seat.
function ClassKit.neckDrop(box: Box, restTop: number, neckRest: number, partHalf: number, headGrow: number): number
	if restTop <= neckRest then
		return 0
	end
	if box.z - box.hz >= -0.15 * headGrow then
		return 0 -- nothing of it in front of the neck
	end
	if math.abs(box.x) - box.hx >= 0.5 * headGrow then
		return 0 -- off to one side, over a shoulder
	end
	local wanted = partHalf + (restTop - neckRest) * headGrow
	return math.max(0, box.y + box.hy - wanted)
end

-- Studio round 8 (2026-12-09, a stride in the warlock's and the cleric's robes): the robe's tubes round the legs reach
-- 0.7-0.95 studs from a leg's axis, the bare leg 0.5, so a tabard or a stole kept off the bare leg (Logic/ClothSway)
-- still vanished into the forward leg's tube. Every kit piece on a leg widens that leg for the hanging panels: how far
-- it reaches across (x) and front to back (z) from the leg's axis at the leg's top and bottom end. `box` is the piece on
-- its leg (the leg's frame), `partHalf` the leg's half length. A tall piece is taken as a cone widening downwards by
-- LEG_TAPER studs per stud (a robe's tube: 0.06-0.12 in the kits), its box being its bottom; a piece reaches an end of
-- the leg it comes within LEG_END of, and one in the middle of the leg counts whole at both ends. Nil = not at that end.
ClassKit.LEG_TAPER = 0.08
ClassKit.LEG_END = 0.3

-- 2026-12-12 (owner: the plate outfit's cape stood off the thighs): `z` is how far the piece reaches in front of the
-- leg's axis, `back` behind it (a tasset or a knee cop in front no longer thickens the leg behind, under a cape).
export type Reach = { x: number, z: number, back: number }

function ClassKit.legReach(box: Box, partHalf: number): (Reach?, Reach?)
	local w = math.abs(box.x) + box.hx
	local front, back = math.max(0, box.hz - box.z), math.max(0, box.z + box.hz)
	local y0, y1 = box.y - box.hy, box.y + box.hy
	local function at(y: number): Reach
		local narrower = ClassKit.LEG_TAPER * (math.clamp(y, y0, y1) - y0)
		return {
			x = math.max(0, w - narrower),
			z = math.max(0, front - narrower),
			back = math.max(0, back - narrower),
		}
	end
	local whole = { x = w, z = front, back = back }
	local nearTop = y1 >= partHalf - ClassKit.LEG_END
	local nearBottom = y0 <= -partHalf + ClassKit.LEG_END
	local top: Reach? = if nearTop then at(partHalf) elseif not nearBottom then whole else nil
	local bottom: Reach? = if nearBottom then at(-partHalf) elseif not nearTop then table.clone(whole) else nil
	return top, bottom
end

-- 2026-12-09: the long panels of a kit cut at their folds (tools/kits/fold_parts.py) are pieces of the shared parts kit
-- (Data/ClassKits.PARTS) in the group fold_<kit without kit_>, named fold_<kit>-<piece>_<k>: segment k of the kit's
-- piece (0 hangs from the hinge, k >= 1 from its fold: Data/ClassKitPieces fold). The piece a name stands for, and its
-- segment (nil when the name is no segment).
function ClassKit.foldOf(name: string): (string, number?)
	local piece, k = string.match(name, "^fold_[%w_]+%-(.+)_(%d+)$")
	if piece and k then
		return piece, tonumber(k)
	end
	return name, nil
end

-- The parts kit's group of `kit`'s segments.
function ClassKit.foldGroup(kit: string): string
	return "fold_" .. (string.gsub(kit, "^kit_", ""))
end

-- 2026-12-09 (a robe's tube kicked back into a cape): how far a piece on a leg reaches past the leg's bottom end along
-- the leg (`box` and `partHalf` as legReach); 0 when it stops short of it.
function ClassKit.legPast(box: Box, partHalf: number): number
	return math.max(0, -partHalf - (box.y - box.hy))
end

-- The listed piece of a mesh name ("w_cuirass", "w_cuirass.003" after an import), or nil.
function ClassKit.piece(kit: string, name: string): ClassKitPieces.Piece?
	local pieces = ClassKitPieces[kit]
	if not pieces then
		return nil
	end
	return pieces[name] or pieces[(string.gsub(name, "%.%d+$", ""))]
end

return ClassKit
