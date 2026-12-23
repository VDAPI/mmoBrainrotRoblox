--!strict
-- The Silver Crescent's motion by the game's own Logic/LightMotion, to compare with dane.py (the copy the renders use):
-- lune run ruch.luau 0.7,3.3 VX VZ   (VX, VZ = shares of a full run) prints both pieces' x y z pitch yaw roll.
local process = require("@lune/process")
local LightMotion = require("../../../../src/shared/Logic/LightMotion")
local at = { -1.62, 0.24, 2.56 }
local vx, vz = (tonumber(process.args[2]) :: number) * 20, (tonumber(process.args[3]) :: number) * 20
local moon = { kind = "hover", at = at, period = 7, sway = 4, bob = 0.1, bobPeriod = 4.6, follow = 0.25, tilt = 3, inward = 0.08, inwardTilt = 1 }
local bells = { kind = "swing", at = at, period = 2.3, angle = 9, bob = 0.1, bobPeriod = 4.6, follow = 0.25, tilt = 14, inward = 0.08, inwardTilt = 4 }
for _, text in string.split(process.args[1], ",") do
	for _, motion in { moon, bells } do
		print(text, LightMotion.at(motion :: any, tonumber(text) :: number, vx, vz))
	end
end
