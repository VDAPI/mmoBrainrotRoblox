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

-- Role -> hex for an outfit's colours (missing outfit colours fall back to grey).
function ClassKit.colors(colors: { [string]: string? }): { [string]: string }
	local out: { [string]: string } = {}
	for name, role in ClassKits.ROLES do
		local base = if role.from then colors[role.from] or colors.main or "#808080" else role.hex or "#808080"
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

-- The listed piece of a mesh name ("w_cuirass", "w_cuirass.003" after an import), or nil.
function ClassKit.piece(kit: string, name: string): ClassKitPieces.Piece?
	local pieces = ClassKitPieces[kit]
	if not pieces then
		return nil
	end
	return pieces[name] or pieces[(string.gsub(name, "%.%d+$", ""))]
end

return ClassKit
