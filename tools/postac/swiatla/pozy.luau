--!strict
-- The pieces of a worn light at given moments as JSON for render.py: the data of Data/CosmeticLights moved by the game's
-- own Logic/LightMotion. Run from the repo root: lune run tools/postac/swiatla/pozy.luau light_ogniki 0.475,5.475 > OUT.json

local process = require("@lune/process")
local serde = require("@lune/serde")
local stdio = require("@lune/stdio")

local CosmeticLights = require("../../../src/shared/Data/CosmeticLights")
local Cosmetics = require("../../../src/shared/Data/Cosmetics")
local LightMotion = require("../../../src/shared/Logic/LightMotion")
local VfxTextures = require("../../../src/shared/Data/VfxTextures")

local BEADS = 16 -- samples of the ribbon

local id = process.args[1]
local light = CosmeticLights.get(id) :: CosmeticLights.Light
local def = Cosmetics.get(id) :: any
local frames = {}
for _, text in string.split(process.args[2], ",") do
	local t = tonumber(text) :: number
	local pieces = {}
	for i, piece in light.pieces do
		local glow = LightMotion.glow(piece.motion, t)
		local tails, halos, shreds = {}, {}, {}
		for n, tail in piece.tails or {} do
			tails[n] = {}
			for k = 0, BEADS do
				local x, y, z = LightMotion.at(piece.motion, t - tail.life * k / BEADS)
				tails[n][k + 1] = { x, y, z }
			end
		end
		for n, h in piece.halos or {} do
			halos[n] = { LightMotion.halo(h.size, h.alpha, h.flare, h.flash, glow) }
		end
		local first = piece.tails and piece.tails[1]
		for k = 1, if first then LightMotion.SHREDS else 0 do
			shreds[k] = { LightMotion.shred(piece.motion, (first :: any).life, (first :: any).width, t, k) }
		end
		pieces[i] = {
			pose = { LightMotion.at(piece.motion, t) },
			glow = glow,
			tails = tails,
			halos = halos,
			shreds = shreds,
		}
	end
	table.insert(frames, { t = t, pieces = pieces })
end
local parts, tails, halos, textures = {}, {}, {}, {}
local function file(key: string)
	textures[key] = (VfxTextures.get(key) :: any).file
end
for i, piece in light.pieces do
	parts[i] = piece.parts or {}
	tails[i] = piece.tails or {}
	halos[i] = piece.halos or {}
	for _, list in { tails[i], halos[i] } do
		for _, item in list do
			file(item.texture)
		end
	end
end
stdio.write(serde.encode("json", {
	id = id,
	parts = parts,
	tails = tails,
	halos = halos,
	textures = textures,
	emission = CosmeticLights.TAIL_EMISSION,
	light = light.light or false,
	colors = { def.color, def.color2 },
	frames = frames,
}))
