--!strict
-- The place of a hanging light standing and at a full run in every direction (no bob, no swing: the extremes are added by
-- odstepy.py), from the game's own Logic/LightMotion. lune run tools/postac/swiatla/zwis.luau light_latarnia > HANG.json

local process = require("@lune/process")
local serde = require("@lune/serde")
local stdio = require("@lune/stdio")

local CosmeticLights = require("../../../src/shared/Data/CosmeticLights")
local LightMotion = require("../../../src/shared/Logic/LightMotion")

local motion = (CosmeticLights.get(process.args[1]) :: CosmeticLights.Light).pieces[1].motion
local still = table.clone(motion)
still.bob, still.angle = 0, 0
local D = math.sqrt(0.5)
local moves = {}
for name, run in
	{
		["stoi"] = { 0, 0 },
		["w przod"] = { 0, -1 },
		["w lewo"] = { -1, 0 },
		["w prawo"] = { 1, 0 },
		["tylem"] = { 0, 1 },
		["w lewo i w przod"] = { -D, -D },
		["w lewo i tylem"] = { -D, D },
	} :: { [string]: { number } }
do
	moves[name] = { run = run, pose = { LightMotion.at(still, 0, run[1] * LightMotion.RUN, run[2] * LightMotion.RUN) } }
end
stdio.write(serde.encode("json", { moves = moves, angle = motion.angle or 0, bob = motion.bob or 0 }))
