--!strict
-- The Star Sphere's motion by the game's own Logic/LightMotion, to compare with dane.py (the renders' copy):
-- lune run ruch.luau POMIARY.json 0,0.6,3.2 [VX VZ] > OUT.json
local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")
local stdio = require("@lune/stdio")

local LightMotion = require("../../../../src/shared/Logic/LightMotion")

local vx, vz = (tonumber(process.args[3] or "0") :: number) * 20, (tonumber(process.args[4] or "0") :: number) * 20
local out = {}
for _, motion in serde.decode("json", fs.readFile(process.args[1])).ruch do
	for _, text in string.split(process.args[2], ",") do
		local t = tonumber(text) :: number
		table.insert(out, { LightMotion.glow(motion, t), LightMotion.at(motion, t, vx, vz) })
	end
end
stdio.write(serde.encode("json", out))
