--!strict
-- The pieces of a worn light at given moments as JSON for render.py: the data of Data/CosmeticLights moved by the game's
-- own Logic/LightMotion. Run from the repo root: lune run tools/postac/swiatla/pozy.luau light_ogniki 0.475,5.475 [VX,VZ] [EX,EY,EZ] > OUT.json
-- VX,VZ = the run in the character's frame, studs per second (right, back; 0,-16 = forwards; standing without it).
-- EX,EY,EZ = the eye in that frame (render.py prints it with `--eye VIEW`): a flame seen end-on stands up.

local process = require("@lune/process")
local serde = require("@lune/serde")
local stdio = require("@lune/stdio")

local CosmeticLights = require("../../../src/shared/Data/CosmeticLights")
local Cosmetics = require("../../../src/shared/Data/Cosmetics")
local LightMotion = require("../../../src/shared/Logic/LightMotion")
local VfxTextures = require("../../../src/shared/Data/VfxTextures")

local BEADS = 48 -- samples of the ribbon

local id = process.args[1]
local run = string.split(process.args[3] or "0,0", ",")
local vx, vz = tonumber(run[1]) :: number, tonumber(run[2]) :: number
local light = CosmeticLights.get(id) :: CosmeticLights.Light
local def = Cosmetics.get(id) :: any
local eye = string.split(process.args[4] or "", ",")
local ex, ey, ez = tonumber(eye[1]), tonumber(eye[2]), tonumber(eye[3])
local frames = {}
for _, text in string.split(process.args[2], ",") do
	local t = tonumber(text) :: number
	local pieces = {}
	for i, piece in light.pieces do
		local glow = LightMotion.glow(piece.motion, t)
		local tails, halos, streaks = {}, {}, {}
		local straight: { number } = {} -- the share of each ribbon that LightMotion.straight leaves, and its newest way
		local ways = {}
		for n, tail in piece.tails or {} do
			tails[n] = {}
			for k = 0, BEADS do
				local ago = tail.life * k / BEADS
				local x, y, z, pitch, yaw, roll = LightMotion.at(piece.motion, t - ago, vx, vz, ex, ey, ez)
				tails[n][k + 1] = { x - vx * ago, y, z - vz * ago, pitch, yaw, roll } -- left behind in the world
			end
			local rx, ry, rz
			for k = 60, 0, -1 do
				local x, y, z = LightMotion.tip(piece.motion, t - k / 60, tail.up or 0, vx, vz, ex, ey, ez)
				x, z = x - vx * k / 60, z - vz * k / 60
				rx, ry, rz = LightMotion.rope(x, y, z, rx or x, ry or y, rz or z)
			end
			local x, y, z, ax, ay, az = LightMotion.tip(piece.motion, t, tail.up or 0, vx, vz, ex, ey, ez)
			ways[n] = { x - rx, y - ry, z - rz }
			straight[n] = LightMotion.straight(ax, ay, az, x - rx, y - ry, z - rz)
		end
		local pose = { LightMotion.at(piece.motion, t, vx, vz, ex, ey, ez) }
		local stands = LightMotion.upright((select(2, LightMotion.up(pose[4], pose[5], pose[6]))))
		for n, h in piece.halos or {} do
			halos[n] =
				{ LightMotion.halo(h.size, h.alpha, h.flare, h.flash, if h.upright then glow * stands else glow) }
		end
		for k, tail in piece.tails or {} do
			streaks[k] = { LightMotion.streak(piece.motion, tail.life, t, k, tail.up, ex, ey, ez) }
		end
		pieces[i] = {
			pose = pose,
			glow = glow,
			tails = tails,
			straight = straight,
			ways = ways,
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
