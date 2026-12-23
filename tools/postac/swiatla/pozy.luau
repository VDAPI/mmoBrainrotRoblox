--!strict
-- The pieces of a worn light at given moments as JSON for render.py: the data of Data/CosmeticLights moved by the game's
-- own Logic/LightMotion. Run from the repo root: lune run tools/postac/swiatla/pozy.luau light_ogniki 0.475,5.475 [SPEED] > OUT.json
-- SPEED = studs per second of a run forwards (0 without it: standing).

local process = require("@lune/process")
local serde = require("@lune/serde")
local stdio = require("@lune/stdio")

local CosmeticLights = require("../../../src/shared/Data/CosmeticLights")
local Cosmetics = require("../../../src/shared/Data/Cosmetics")
local LightMotion = require("../../../src/shared/Logic/LightMotion")
local VfxTextures = require("../../../src/shared/Data/VfxTextures")

local BEADS = 48 -- samples of the ribbon

local id = process.args[1]
local speed = tonumber(process.args[3] or "0") :: number
local light = CosmeticLights.get(id) :: CosmeticLights.Light
local def = Cosmetics.get(id) :: any
local frames = {}
for _, text in string.split(process.args[2], ",") do
	local t = tonumber(text) :: number
	local pieces = {}
	for i, piece in light.pieces do
		local glow = LightMotion.glow(piece.motion, t)
		local tails, halos, streaks = {}, {}, {}
		for n, tail in piece.tails or {} do
			tails[n] = {}
			for k = 0, BEADS do
				local ago = tail.life * k / BEADS
				local x, y, z, pitch, yaw, roll = LightMotion.at(piece.motion, t - ago, 0, -speed)
				tails[n][k + 1] = { x, y, z + speed * ago, pitch, yaw, roll } -- left behind in the world
			end
		end
		for n, h in piece.halos or {} do
			halos[n] = { LightMotion.halo(h.size, h.alpha, h.flare, h.flash, glow) }
		end
		for k, tail in piece.tails or {} do
			streaks[k] = { LightMotion.streak(piece.motion, tail.life, t, k) }
		end
		pieces[i] = {
			pose = { LightMotion.at(piece.motion, t, 0, -speed) },
			glow = glow,
			tails = tails,
			halos = halos,
			streaks = streaks,
		}
	end
	table.insert(frames, { t = t, pieces = pieces })
end
local parts, tails, halos, textures = {}, {}, {}, {}
local function file(key: string)
	textures[key] = (VfxTextures.get(key) :: any).file
end
file(CosmeticLights.PREVIEW_TAIL)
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
	previewTail = CosmeticLights.PREVIEW_TAIL,
	textures = textures,
	emission = CosmeticLights.TAIL_EMISSION,
	tailIn = CosmeticLights.TAIL_IN,
	light = light.light or false,
	colors = { def.color, def.color2 },
	frames = frames,
}))
