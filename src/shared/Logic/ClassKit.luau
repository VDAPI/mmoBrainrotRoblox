--!strict
-- Colours of a Blender class kit (Data/ClassKits): every colour role of the kit from the outfit's colours.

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

-- The listed piece of a mesh name ("w_cuirass", "w_cuirass.003" after an import), or nil.
function ClassKit.piece(kit: string, name: string): ClassKitPieces.Piece?
	local pieces = ClassKitPieces[kit]
	if not pieces then
		return nil
	end
	return pieces[name] or pieces[(string.gsub(name, "%.%d+$", ""))]
end

return ClassKit
