--!strict
-- The shore crab posed by the game's own motion (Data/RigidStyles `crab`, Logic/RigidMotion, Logic/OctoMotion over
-- Data/OctoRigs shoreCrab), for render.py: `lune run art/zespol/potwory/shoreCrab/pozy.luau OUT.json` from the
-- repository's root. Each state: the body's motor `m` and every bone's turns { axis x, y, z, angle } in the model's axes,
-- the first applied last (client/Anim/RigidRig: a leg's first bone yaws after it bends, its last one rolls).
local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local OctoSim = require("../../../../tests/OctoSim")
local RigidMotion = require("../../../../src/shared/Logic/RigidMotion")
local RigidStyles = require("../../../../src/shared/Data/RigidStyles")

local DT = 1 / 60
local dump = OctoSim.load("shoreCrab", 1)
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
	for _, fang in sim.skel.fangs do
		for j, name in fang.bones do
			local a = fang.axis[j]
			bones[name] = { { a[1], a[2], a[3], sim.octo.fang * fang.share[j] } }
		end
	end
	return { m = table.clone((sim.posed :: any).m), bones = bones, views = views }
end

-- walking and running
for _, case in { { "walk", 4.8, 95, "q" }, { "run", 12, 104, "s" } } :: { { any } } do
	local sim = OctoSim.of(dump, "shoreCrab", "crab")
	for k = 1, case[3] do
		OctoSim.step(sim, DT, { speed = case[2], gait = case[1], snap = k == 1 }, true)
	end
	out[case[1]] = capture(sim, { case[4], "f" })
end

-- the blows: the wind-up, the hit, and the death lying still
local style = RigidStyles.get("crab") :: RigidStyles.Style
for _, case in
	{
		{ "sweep", 0.81, "windup", 0.55, { "q", "f" } },
		{ "sweep", 0.81, "hit", 0.81, { "q", "f" } },
		{ "pincer", 0.55, "windup", 0.42, { "q" } },
		{ "pincer", 0.55, "hit", 0.55, { "q", "s" } },
		{ "alert", 0.5, "top", 0.6, { "q" } },
		{ "deathFlip", 0.5, "end", 3, { "q" } },
	} :: { { any } }
do
	local sim = OctoSim.of(dump, "shoreCrab", "crab")
	local run = { name = case[1], start = 0.3, hit = case[2], reach = { 0, 0, -2 } }
	assert(style.actions[case[1]], case[1])
	assert(RigidMotion.length(style.actions[case[1]], case[2]) > 0)
	for k = 1, math.round((0.3 + case[4]) / DT) do
		local on = sim.now + DT >= 0.3 - 1e-9
		OctoSim.step(sim, DT, {
			combat = true,
			look = { 0, 0, -1 },
			action = if on then run else nil,
			fold = 1,
			snap = k == 1,
		})
	end
	out[case[1] .. "_" .. case[3]] = capture(sim, case[5])
end

fs.writeFile(process.args[1], serde.encode("json", out))
