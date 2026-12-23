--!strict
-- How a dye (Data/Cosmetics `dye`) colours a painted body B outfit (Data/OutfitDyes), pure. The dye map's cloth is
-- multiplied by the tint in linear light, so its folds and worn edges stay.

local HairTint = require("./HairTint")
local OutfitDyes = require("../Data/OutfitDyes")

local OutfitDye = {}

local function linear(c: number): number
	return if c <= 0.04045 then c / 12.92 else ((c + 0.055) / 1.055) ^ 2.4
end

local function encoded(c: number): number
	return if c <= 0.0031308 then c * 12.92 else 1.055 * c ^ (1 / 2.4) - 0.055
end

local function hexOf(r: number, g: number, b: number): string
	local function byte(c: number): number
		return math.floor(math.clamp(encoded(c), 0, 1) * 255 + 0.5)
	end
	return string.format("#%02X%02X%02X", byte(r), byte(g), byte(b))
end

local function linearOf(hex: string): (number, number, number)
	local r, g, b = HairTint.channels(hex)
	return linear(r), linear(g), linear(b)
end

-- The SurfaceAppearance.Color of the dye colour `main` ("#RRGGBB", OutfitDye.colorOf): softened by SOFT, lifted by DEPTH, its hue kept where a
-- channel would pass 1 (a tint only darkens).
function OutfitDye.tint(main: string): string
	local r, g, b = linearOf(main)
	local y = 0.2126 * r + 0.7152 * g + 0.0722 * b
	r += (y - r) * OutfitDyes.SOFT
	g += (y - g) * OutfitDyes.SOFT
	b += (y - b) * OutfitDyes.SOFT
	local k = math.min(OutfitDyes.DEPTH, 1 / math.max(r, g, b, 1e-6))
	return hexOf(r * k, g * k, b * k)
end

-- The mean colour of the cloth once dyed.
function OutfitDye.dyed(main: string): string
	local r, g, b = linearOf(OutfitDye.tint(main))
	return hexOf(r * OutfitDyes.LEVEL, g * OutfitDyes.LEVEL, b * OutfitDyes.LEVEL)
end

-- The colour of a dye (Data/Cosmetics `dye`) on a body B outfit: its own there (`bodyB`), else its main colour.
function OutfitDye.colorOf(dye: { main: string, bodyB: string? }): string
	return dye.bodyB or dye.main
end

-- Whether a dye hardly shows on the body B outfit `outfit`: its cloth already has nearly that colour (the wardrobe says
-- so before the player pays). False for an unknown outfit.
function OutfitDye.same(outfit: string?, dye: { main: string, bodyB: string? }): boolean
	local cloth = if outfit then OutfitDyes.cloth[outfit] else nil
	return cloth ~= nil and HairTint.distance(cloth, OutfitDye.dyed(OutfitDye.colorOf(dye))) < OutfitDyes.SAME
end

return OutfitDye
