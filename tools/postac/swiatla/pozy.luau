--!strict
-- The pieces of a worn light at given moments as JSON for render.py: the data of Data/CosmeticLights moved by the game's
-- own Logic/LightMotion. Run from the repo root: lune run tools/postac/swiatla/pozy.luau light_ogniki 0.475,5.475 > OUT.json

local process = require("@lune/process")
local serde = require("@lune/serde")
local stdio = require("@lune/stdio")

local CosmeticLights = require("../../../src/shared/Data/CosmeticLights")
local Cosmetics = require("../../../src/shared/Data/Cosmetics")
local LightMotion = require("../../../src/shared/Logic/LightMotion")

local BEADS = 16 -- samples of the ribbon

local id = process.args[1]
local light = CosmeticLights.get(id) :: CosmeticLights.Light
local def = Cosmetics.get(id) :: any
local frames = {}
for _, text in string.split(process.args[2], ",") do
	local t = tonumber(text) :: number
	local pieces = {}
	for i, piece in light.pieces do
		local tail = {}
		for k = 0, if piece.tail then BEADS else -1 do
			local x, y, z = LightMotion.at(piece.motion, t - (piece.tail :: any).life * k / BEADS)
			tail[k + 1] = { x, y, z }
		end
		pieces[i] = { pose = { LightMotion.at(piece.motion, t) }, glow = LightMotion.glow(piece.motion, t), tail = tail }
	end
	table.insert(frames, { t = t, pieces = pieces })
end
local parts, tails = {}, {}
for i, piece in light.pieces do
	parts[i] = piece.parts or {}
	tails[i] = piece.tail or false
end
stdio.write(serde.encode("json", {
	id = id,
	parts = parts,
	tails = tails,
	flare = CosmeticLights.FLARE,
	light = light.light or false,
	colors = { def.color, def.color2 },
	frames = frames,
}))
