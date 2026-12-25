--!strict
-- The tomb scarab posed by the game's own motion (Data/RigidStyles `scarab`, Logic/RigidMotion, Logic/OctoMotion over
-- Data/OctoRigs tombScarab), for render.py: `lune run art/zespol/potwory/tombScarab/pozy.luau OUT/poses.json` from the
-- repository's root. Each state: the body's motor `m` and every bone's turns { axis x, y, z, angle } in the model's axes,
-- the first applied last (client/Anim/RigidRig: a leg's first bone yaws after it bends, its last one rolls).
local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local OctoSim = require("../../../../tests/OctoSim")
local RigidStyles = require("../../../../src/shared/Data/RigidStyles")

local DT = 1 / 60
local dump = OctoSim.load("tombScarab", 1)
local out: { [string]: any } = {}

local function capture(sim: OctoSim.Sim, views: { string }): any
	local bones: { [string]: any } = {}
	local function chain(leg: any, f: any)
		for j, name in leg.bones do
			local list = {}
			local yaw = if j == 1 then f.psi elseif j == leg.n then f.c[leg.n + 1] or 0 else 0
			if j == 1 then
				table.insert(list, { 0, 1, 0, yaw })
			elseif j == leg.n then
				table.insert(list, { leg.rx, 0, leg.rz, yaw })
			end
			table.insert(list, { leg.ax, 0, leg.az, f.c[j] })
			bones[name] = list
		end
	end
	for i, leg in sim.skel.legs do
		chain(leg, sim.octo.feet[i])
	end
	for i, arm in sim.skel.arms do
		chain(arm, sim.octo.arms[i])
	end
	local function turn(t: any, angle: number)
		for j, name in t.bones do
			local a = t.axis[j]
			bones[name] = { { a[1], a[2], a[3], angle * t.share[j] } }
		end
	end
	for _, fang in sim.skel.fangs do
		turn(fang, sim.octo.fang)
	end
	turn(sim.skel.abdomen, sim.octo.pump)
	return { m = table.clone((sim.posed :: any).m), bones = bones, views = views }
end

-- walking and running, two moments of the cycle each
for _, case in
	{ { "walk", 3.6, 95, "q" }, { "walk2", 3.6, 112, "s" }, { "run", 9, 104, "q" }, { "run2", 9, 113, "s" } } :: { { any } }
do
	local sim = OctoSim.of(dump, "tombScarab", "scarab")
	local gait = string.gsub(case[1], "%d", "")
	for k = 1, case[3] do
		OctoSim.step(sim, DT, { speed = case[2], gait = gait, snap = k == 1 }, true)
	end
	out[case[1]] = capture(sim, { case[4] })
end

-- the blows (the wind-up, the hit, after it), the idle's gestures and the deaths lying still: the action, its hit, the
-- moment, the cameras
local style = RigidStyles.get("scarab") :: RigidStyles.Style
for _, case in
	{
		{ "horn", 0.55, "windup", 0.42, { "s" } },
		{ "horn", 0.55, "hit", 0.55, { "s", "q" } },
		{ "jaws", 0.55, "windup", 0.42, { "f" } },
		{ "jaws", 0.55, "hit", 0.55, { "q" } },
		{ "slam", 1.4, "windup", 1.25, { "s", "q" } },
		{ "slam", 1.4, "hit", 1.4, { "s" } },
		{ "slam", 1.4, "open", 1.5, { "b", "q" } },
		{ "groom", 0.5, "mid", 1.1, { "q" } },
		{ "covers", 0.5, "mid", 0.85, { "b" } },
		{ "deathFlip", 0.14, "roll", 0.42, { "q" } },
		{ "deathFlip", 0.14, "end", 3, { "q", "s" } },
		{ "deathDrop", 0.14, "end", 3, { "q", "s" } },
	} :: { { any } }
do
	local sim = OctoSim.of(dump, "tombScarab", "scarab")
	local run = { name = case[1], start = 0.3, hit = case[2], reach = { 0, 0, -4.5 } }
	local action = style.actions[case[1]]
	assert(action, `no action {case[1]}`)
	for k = 1, math.round((0.3 + case[4]) / DT) do
		local on = sim.now + DT >= 0.3 - 1e-9
		OctoSim.step(sim, DT, {
			combat = not action.additive,
			look = { 0, 0, -1 },
			action = if on then run else nil,
			fold = 1,
			snap = k == 1,
		})
	end
	out[case[1] .. "_" .. case[3]] = capture(sim, case[5])
end

fs.writeFile(process.args[1], serde.encode("json", out))
