--!strict
-- How far each action turns a bone from the guard (degrees, root axes): an action cut short fades back in root axes,
-- so a bone near 180 degrees may flip the long way round for a frame. Prints those over 150.
local BipedMotion: any = require("../../../../src/shared/Logic/BipedMotion")
local BipedPose: any = require("../../../../src/shared/Logic/BipedPose")
local BipedStyles: any = require("../../../../src/shared/Data/BipedStyles")
local Rigs: any = require("../../../../tools/anim/bossfilm/rigs")
local skel = Rigs.load("grimrok").skel
local style = BipedStyles.get("grimrok")
local function clean(c: any): any
	local o = table.clone(c)
	o.spin, o.tremble, o.air = nil, nil, nil
	return o
end
local base = BipedPose.world(skel, clean(style.guard))
for name, action in style.actions do
	if action.clip then
		continue
	end
	local hit = (
		{ leap = 1.8, splitter = 1.8, whirlwind = 2, boulder = 3, sweep = 1.2, axeFan = 1.4, axeThrow = 1.2 } :: any
	)[name] or 0.7
	if name == "stagger" then
		hit = 0.2
	elseif name == "spawn" then
		hit = 0.5
	end
	local most: { [string]: { number } } = {}
	for i = 0, 100 do
		local t = (hit + action.follow + action.recover) * i / 100
		local w = BipedPose.world(skel, clean(BipedMotion.controlsAt(style, name, hit, t)))
		for key, m in w do
			local b = base[key]
			local tr = 0
			for k = 1, 9 do
				tr += m[k] * b[k]
			end
			local a = math.deg(math.acos(math.clamp((tr - 1) / 2, -1, 1)))
			if a > (most[key] or { 0 })[1] then
				most[key] = { a, t }
			end
		end
	end
	for key, v in most do
		if v[1] > 150 then
			print(string.format("%-10s %-13s %3.0f at %.2f", name, key, v[1], v[2]))
		end
	end
end
