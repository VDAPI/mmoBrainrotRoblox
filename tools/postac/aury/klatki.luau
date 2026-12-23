--!strict
-- An aura at given moments as JSON for render.py: the layers of Data/CosmeticStyles and the ribbons moved by the game's
-- own Logic/RibbonMotion. Run from the repo root:
--   lune run tools/postac/aury/klatki.luau aura_shadow 0,0.5,1 [VX,VZ] [SPEC.json] > OUT.json
-- VX,VZ = the run in the character's frame (right, back; 0,-16 = forwards). SPEC.json = other ribbons to try.

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")
local stdio = require("@lune/stdio")

local CosmeticStyles = require("../../../src/shared/Data/CosmeticStyles")
local Cosmetics = require("../../../src/shared/Data/Cosmetics")
local RibbonMotion = require("../../../src/shared/Logic/RibbonMotion")
local VfxTextures = require("../../../src/shared/Data/VfxTextures")

local id = process.args[1]
local def = Cosmetics.get(id) :: any
local style = CosmeticStyles.get(id, "aura") :: any
local run = string.split(process.args[3] or "0,0", ",")
local vx, vz = tonumber(run[1]) :: number, tonumber(run[2]) :: number
local spec = if process.args[4] then serde.decode("json", fs.readFile(process.args[4])) else style.ribbons
local frames = {}
for _, text in string.split(process.args[2], ",") do
	local t = tonumber(text) :: number
	local ribbons, strokes = {}, {}
	if spec then
		for i in spec.list do
			ribbons[i] = RibbonMotion.halves(RibbonMotion.nodes(spec, i, t, vx, vz))
			table.move(RibbonMotion.strokes(spec, i, t), 1, 1000, #strokes + 1, strokes)
		end
	end
	local rim = if spec then RibbonMotion.rim(spec, RibbonMotion.clench(spec, t)) else 0
	table.insert(frames, { t = t, ribbons = ribbons, strokes = strokes, rim = rim })
end
local textures = {}
for _, l in style.layers do
	textures[l.texture] = (VfxTextures.get(CosmeticStyles.STILL[l.texture] or l.texture) :: any).file
end
stdio.write(serde.encode("json", {
	id = id,
	colors = { def.color, def.color2 or def.color },
	layers = style.layers,
	textures = textures,
	run = { vx, vz },
	core = if spec then spec.core else 1,
	edge = if spec then spec.edge else 1,
	frames = frames,
}))
