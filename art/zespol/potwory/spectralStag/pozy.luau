--!strict
-- The spectral stag posed by the game's own motion (Data/QuadStyles `stag`, Logic/QuadMotion over Data/MonsterRigs/
-- spectralStag), for render.py: `lune run art/zespol/potwory/spectralStag/pozy.luau OUT.json` from the repository's root.
-- With `all` after it: every action whole, 30 frames a second (to measure the mesh against the ground).
-- Each state: every bone's turn (3 x 3 by rows) and place in the model's axes.
local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local MotionTimeline = require("../../../../src/shared/Logic/MotionTimeline")
local QuadMotion = require("../../../../src/shared/Logic/QuadMotion")
local QuadRigFk = require("../../../../tests/QuadRigFk")
local QuadStyles = require("../../../../src/shared/Data/QuadStyles")

local DT = 1 / 60
local skel = assert((QuadRigFk.skeleton("spectralStag")), "the skeleton")
local style = assert(QuadStyles.get("stag"), "the style")
local out: { [string]: any } = {}

local function capture(posed: any, views: { string }?): any
	local at, turns = QuadRigFk.posed(skel, posed)
	local bones: { [string]: any } = {}
	for name, p in at do
		local t = turns[name]
		bones[name] = { t[1], t[2], t[3], t[4], t[5], t[6], t[7], t[8], t[9], p[1], p[2], p[3] }
	end
	return { bones = bones, views = views }
end

-- One action from the fighting stance (or at rest), its frames given to `see`.
local function play(name: string, hit: number, combat: boolean, reach: { number }?, see: (number, any) -> ())
	local inst = assert(QuadMotion.new(skel, "stag", 4))
	local look = if combat then { 0, -1, -5 } else nil
	local now = 0
	for k = 1, 90 do
		now += DT
		QuadMotion.step(
			inst,
			{ now = now, dt = DT, speed = 0, yawRate = 0, combat = combat, look = look, snap = k == 1 }
		)
	end
	local start = now
	local run = { name = name, start = start, hit = hit, reach = reach }
	for k = 1, math.ceil((MotionTimeline.length(style.actions[name], hit) + 0.1) / DT) do
		now = start + k * DT
		-- (the server runs the charge its last 0.4 s, some 15 studs)
		local dash = name == "charge" and now > start + hit - 0.4 and now <= start + hit
		local posed = QuadMotion.step(inst, {
			now = now,
			dt = DT,
			speed = if dash then 37 else 0,
			yawRate = 0,
			combat = combat,
			look = look,
			action = run,
		})
		see(now - start, posed)
	end
end

local HITS: { [string]: number } = {
	hook = 0.55,
	slash = 0.55,
	charge = 1.3,
	stomp = 2.2,
	rake = 1.8,
	leap = 1.4,
	fling = 0.81,
	bell = 0.45,
	deathL = 0.14,
	deathR = 0.14,
}

local function gait(name: string, speed: number, phases: { number }, see: (number, any) -> ())
	local inst = assert(QuadMotion.new(skel, "stag", 9))
	local now = 0
	local i = 1
	for k = 1, 600 do
		now += DT
		local before = inst.phase
		local posed = QuadMotion.step(inst, {
			now = now,
			dt = DT,
			speed = speed,
			yawRate = 0,
			combat = name == "run",
			gait = name,
			snap = k == 1,
		})
		if now > 2 and i <= #phases and (phases[i] - before) % 1 < (inst.phase - before) % 1 + 1e-9 then
			see(phases[i], posed)
			i += 1
		end
	end
end

local whole = process.args[2] == "all"
if whole then
	for name in style.actions do
		local k = 0
		play(
			name,
			HITS[name] or 0.5,
			HITS[name] ~= nil and name ~= "deathL" and name ~= "deathR",
			nil,
			function(t, posed)
				k += 1
				if k % 2 == 0 then
					out[string.format("%s %.3f", name, t)] = capture(posed)
				end
			end
		)
	end
	local ring: { number } = {}
	for i = 0, 15 do
		ring[i + 1] = i / 16
	end
	for name, speed in { walk = 5.6, trot = 9.8, run = 14 } do
		gait(name, speed, ring, function(p, posed)
			out[string.format("%s %.3f", name, p)] = capture(posed)
		end)
	end
else
	gait("walk", 5.6, { 0.1, 0.35 }, function(p, posed)
		out[string.format("walk_%02d", p * 100)] = capture(posed, { "s" })
	end)
	gait("trot", 9.8, { 0.2 }, function(p, posed)
		out[string.format("trot_%02d", p * 100)] = capture(posed, { "s" })
	end)
	gait("run", 14, { 0.12, 0.5, 0.86 }, function(p, posed)
		out[string.format("run_%02d", p * 100)] = capture(posed, { "s" })
	end)
	-- name, the hit, the times to picture and from where
	for _, case in
		{
			{ "hook", 0.55, { { 0.38, "windup" }, { 0.55, "hit" }, { 0.66, "after" } }, { "s", "q" } },
			{ "slash", 0.55, { { 0.37, "windup" }, { 0.55, "hit" } }, { "f" } },
			{ "charge", 1.3, { { 0.42, "paw" }, { 1.12, "run" }, { 1.3, "hit" } }, { "s" } },
			{ "stomp", 2.2, { { 1.9, "windup" }, { 2.2, "hit" } }, { "s" } },
			{ "rake", 1.8, { { 1.56, "windup" } }, { "f" } },
			{ "deathL", 0.14, { { 0.45, "kneel" }, { 0.75, "fall" }, { 1.59, "end" } }, { "q" } },
			{ "listen", 0.5, { { 1.2, "mid" } }, { "q" } },
			{ "graze", 0.9, { { 1.3, "low" } }, { "s" } },
		} :: { { any } }
	do
		local name, times = case[1], case[3]
		local i = 1
		play(name, case[2], HITS[name] ~= nil and name ~= "deathL", nil, function(t, posed)
			local want = times[i]
			if want and t >= want[1] - 1e-3 then
				out[`{name}_{want[2]}`] = capture(posed, case[4])
				i += 1
			end
		end)
	end
end

fs.writeFile(process.args[1], serde.encode("json", out))
