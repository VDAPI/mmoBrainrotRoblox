--!strict
-- The spectral stag (2026-12-25, art/zespol/potwory/spectralStag; Data/QuadStyles `stag`, Data/MonsterRigs/spectralStag)
-- on its own skeleton's dump through Logic/QuadMotion: every bone has a role, every blow of an Elite II's kit lands on
-- the server's hit with the tines before it and on their way up, the hooves keep their prints at the server's paces,
-- nothing goes through the ground, no bone pops, the dead one lies down.

local Combat = require("../src/shared/Data/Combat")
local MonsterAbilities = require("../src/shared/Data/MonsterAbilities")
local Monsters = require("../src/shared/Data/Monsters")
local MotionTimeline = require("../src/shared/Logic/MotionTimeline")
local QuadMotion = require("../src/shared/Logic/QuadMotion")
local QuadPose = require("../src/shared/Logic/QuadPose")
local QuadRigFk = require("./QuadRigFk")
local QuadStyles = require("../src/shared/Data/QuadStyles")
local T = require("./Test")

type Vec = { number }

local DT = 1 / 60
local LEGS = { "FL", "FR", "HL", "HR" }
local STYLE = assert(QuadStyles.get("stag"))
-- the chase's pace the entry asks for (WPISY.md), studs a second; the model is drawn at its own size
local MOVE = 14
-- the tine that points forward from the right antler's root, in the head's frame at rest (model axes)
local TINE = { 0.44, 1.16, -1.10 }

local function stag(): (QuadPose.Skeleton, QuadRigFk.Dump)
	local skel, dump = QuadRigFk.skeleton("spectralStag")
	return assert(skel, "the map fits the bones"), dump
end

local function tineAt(at: { [string]: Vec }, turns: { [string]: { number } }): Vec
	local h, m = at.Head, turns.Head
	return {
		h[1] + m[1] * TINE[1] + m[2] * TINE[2] + m[3] * TINE[3],
		h[2] + m[4] * TINE[1] + m[5] * TINE[2] + m[6] * TINE[3],
		h[3] + m[7] * TINE[1] + m[8] * TINE[2] + m[9] * TINE[3],
	}
end

-- One action from the stance; `see` gets the time, the joints, their turns and the hooves.
local function play(name: string, hit: number, see: (number, { [string]: Vec }, { [string]: { number } }) -> ())
	local skel = stag()
	local inst = assert(QuadMotion.new(skel, "stag", 6))
	local look = { 0, 0, -5 }
	local now = 0
	local function step(run: QuadMotion.ActionRun?): QuadPose.Posed
		now += DT
		return QuadMotion.step(
			inst,
			{ now = now, dt = DT, speed = 0, yawRate = 0, combat = true, look = look, action = run }
		)
	end
	for _ = 1, 90 do
		step(nil)
	end
	local run = { name = name, start = now, hit = hit }
	for _ = 1, math.ceil((MotionTimeline.length(STYLE.actions[name], hit) + 0.3) / DT) do
		local at, turns = QuadRigFk.posed(skel, step(run))
		see(now - run.start, at, turns)
	end
end

T.describe("Spectral stag", function()
	T.it("the kind is not in the game yet (art/zespol/potwory/spectralStag/WPISY.md lets it in)", function()
		T.expect(Monsters.byId.spectralStag == nil).toBe(true)
	end)

	T.it("29 bones, each with a role in the map, and no other model takes it", function()
		local skel, dump = stag()
		T.expect(#dump.names).toBe(29)
		for _, name in dump.names do
			T.expect(if table.find(skel.order, name) then name else `{name} is not in the map`).toBe(name)
		end
		T.expect((QuadRigFk.skeleton("lynx", nil, "spectralStag")) == nil).toBe(true)
	end)

	T.it("rests as it was modelled, and a positive fold lifts every hoof", function()
		local skel, dump = stag()
		local at = QuadRigFk.positions(skel, {})
		for name, bone in dump.bones do
			for i = 1, 3 do
				T.expect(at[name][i]).toBeNear(bone.pos[i], 1e-6)
			end
		end
		for _, leg in LEGS do
			T.expect(QuadRigFk.feetAt(skel, {})[leg][2]).toBeNear(0, 0.02)
			T.expect(QuadRigFk.feetAt(skel, { [leg .. "f"] = 0.6 })[leg][2] > 0.05 * skel.L).toBe(true)
		end
	end)

	local melee = Combat.basicWind.melee
	local blows: { { name: string, hit: number } } = {}
	for _, variant in { "normal", "elite", "elite2" } do
		for _, name in STYLE.basic do
			table.insert(blows, { name = name, hit = melee * Combat.basicWindVariant[variant] })
		end
	end
	for _, id in { "charge", "crush", "pounce", "heavyBlow" } do
		local ability = assert(MonsterAbilities.get(id), id)
		table.insert(blows, { name = assert(STYLE.abilities[id], id), hit = ability.windup })
	end
	table.insert(blows, {
		name = assert(STYLE.throw, "stag throw"),
		hit = Combat.basicWind.throw * Combat.basicWindVariant.elite2,
	})
	for _, blow in blows do
		T.it(`{blow.name} strikes exactly at W {blow.hit}`, function()
			local action = assert(STYLE.actions[blow.name], blow.name)
			local last: MotionTimeline.Key? = nil
			for _, key in action.keys do
				if key.seg == "S" then
					last = key
				end
			end
			local key = assert(last, "last key")
			T.expect(key.u).toBe(1)
			local at = assert(QuadMotion.controlsAt(STYLE, blow.name, blow.hit, blow.hit))
			for name, v in key.pose do
				T.expect(at[name]).toBeNear(v, 1e-9)
			end
		end)
	end

	T.it(
		"the hook rips upward: the tines low before the hit, at a player's chest or head on it, high after it",
		function()
			local low, high, at55 = math.huge, -math.huge, { 0, 0, 0 }
			play("hook", melee, function(t, at, turns)
				local p = tineAt(at, turns)
				if t < melee then
					low = math.min(low, p[2])
				end
				if math.abs(t - melee) < DT / 2 + 1e-6 then
					at55 = p
				elseif t > melee then
					high = math.max(high, p[2])
				end
			end)
			T.expect(low < 2).toBe(true)
			T.expect(at55[2]).toBeBetween(2, 5.4)
			T.expect(at55[3] < -4.2).toBe(true) -- (it stands 4.2 studs from its target, Combat.meleeApproach)
			T.expect(high > 7).toBe(true)
		end
	)

	for name in STYLE.actions do
		T.it(`{name}: nothing through the ground, no bone pops`, function()
			local hit = if string.sub(name, 1, 5) == "death" then STYLE.actions[name].strike else 0.55
			for _, blow in blows do
				if blow.name == name then
					hit = blow.hit
				end
			end
			local L = stag().L
			local low, turn = math.huge, 0
			local before: { [string]: { number } }? = nil
			play(name, hit, function(_, at, turns)
				for bone, p in at do
					if bone ~= "Root" then
						low = math.min(low, p[2] / L)
					end
				end
				-- (the most a bone turns in a frame, over its own turn in the model's axes)
				if before then
					for bone, m in turns do
						local q = before[bone]
						local trace = 0
						for i = 1, 9 do
							trace += m[i] * q[i]
						end
						turn = math.max(turn, math.acos(math.clamp((trace - 1) / 2, -1, 1)))
					end
				end
				before = turns
			end)
			T.expect(low > -0.02).toBe(true)
			T.expect(turn < math.rad(45)).toBe(true)
		end)
	end

	for _, name in { "deathL", "deathR" } do
		T.it(`{name}: it ends on its flank, on the ground, and stays there`, function()
			local last: { [string]: Vec } = {}
			local chest: { number } = {}
			play(name, STYLE.actions[name].strike, function(_, at, turns)
				last, chest = at, turns.Chest
			end)
			-- the chest's up axis lies along the ground, its joints a half of the trunk's width over it
			T.expect(math.abs(chest[5]) < 0.15).toBe(true)
			T.expect(last.Chest[2]).toBeBetween(0.5, 1.1)
			T.expect(last.Pelvis[2]).toBeBetween(0.5, 1.2)
			T.expect(last.Head[2]).toBeBetween(0.1, 1.6)
		end)
	end

	for _, pace in { { "walk", "walk", 0.4 }, { "trot", "trot", 0.7 }, { "run", "gallop", 1 } } :: { { any } } do
		T.it(`{pace[1]}: the hooves keep their prints and nothing goes through the ground`, function()
			-- (an Elite II is bigger: the same pace is slower for its legs, the gait stays the server's)
			for _, size in { 1, 1.45 } do
				local skel = stag()
				local L = skel.L
				local rest = QuadRigFk.feetAt(skel, {})
				local inst = assert(QuadMotion.new(skel, "stag", 9))
				local speed = MOVE * pace[3] / size
				local g = STYLE.gaits[pace[2]]
				local slide, hover, low, flight = 0, 0, math.huge, 0
				local runs: { [string]: { number } } = {}
				local now = 0
				for k = 1, 420 do
					now += DT
					local posed = QuadMotion.step(
						inst,
						{ now = now, dt = DT, speed = speed, yawRate = 0, combat = false, gait = pace[1] }
					)
					if k < 180 then
						continue
					end
					local at, turns = QuadRigFk.posed(skel, posed)
					local feet = QuadRigFk.feetOf(skel, at, turns)
					local up = math.huge
					for _, leg in LEGS do
						local y = (feet[leg][2] - rest[leg][2]) / L
						low, up = math.min(low, y), math.min(up, y)
						local duty = if string.sub(leg, 1, 1) == "F" then (g.dutyFront or g.duty) else g.duty
						local p = (inst.phase - g.foot[leg]) % 1
						local ground = (feet[leg][3] - speed * now) / L
						if p > 0.08 * duty and p < 0.75 * duty then
							local r = runs[leg] or { ground, ground }
							runs[leg] = r
							r[1], r[2] = math.min(r[1], ground), math.max(r[2], ground)
							slide, hover = math.max(slide, r[2] - r[1]), math.max(hover, math.abs(y))
						else
							runs[leg] = nil
						end
					end
					flight = math.max(flight, up)
				end
				T.expect((inst.weights[pace[2]] or 0) > 0.97).toBe(true)
				T.expect(low > -0.02).toBe(true)
				T.expect(slide < 0.02).toBe(true)
				T.expect(hover < 0.02).toBe(true)
				-- the chase bounds: a moment with every hoof well off the ground
				if pace[1] == "run" then
					T.expect(flight > 0.05).toBe(true)
				end
			end
		end)
	end
end)
