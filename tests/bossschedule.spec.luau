--!strict
-- S87 (balance plan D3, target G11): Logic/BossSchedule picks the boss attack in Entities/Boss.Step and in the
-- balance model (Balance.bossCadence); Data/BossTuning holds the constants moved out of Boss.luau and the scripts.
local fs = require("@lune/fs")

local B = require("./Balance")
local BossSchedule = require("../src/shared/Logic/BossSchedule")
local BossTuning = require("../src/shared/Data/BossTuning")
local Bosses = require("../src/shared/Data/Bosses")
local T = require("./Test")

local function attack(id: string, cooldown: number, phases: { number }?): BossSchedule.Attack
	return { id = id, cooldown = cooldown, phases = phases or { 1 } }
end

T.describe("BossSchedule (S87)", function()
	T.it("pick takes the biggest overdue / cooldown ratio, not the oldest nextAttack", function()
		local a = attack("a", 20)
		local b = attack("b", 4)
		-- a waits 4 s of 20 (0.2), b waits 2 s of 4 (0.5): b wins although a became ready first
		local next = { a = 6, b = 8 }
		T.expect(BossSchedule.pick({ a, b }, 10, next)).toBe(b)
		-- a waits 12 s of 20 (0.6) > b 0.5
		T.expect(BossSchedule.pick({ a, b }, 10, { a = -2, b = 8 })).toBe(a)
	end)

	T.it("ties go to list order, an empty list gives nil, a missing nextAttack counts as 0", function()
		local a = attack("a", 5)
		local b = attack("b", 10)
		T.expect(BossSchedule.pick({ a, b }, 10, { a = 5, b = 0 })).toBe(a) -- 1.0 vs 1.0
		T.expect(BossSchedule.pick({ b, a }, 10, { a = 5, b = 0 })).toBe(b)
		T.expect(BossSchedule.pick({}, 10, {})).toBeNil()
		-- b has no entry: (10 - 0) / 10 = 1.0; a: (10 - 8) / 5 = 0.4
		T.expect(BossSchedule.pick({ a, b }, 10, { a = 8 })).toBe(b)
	end)

	T.it("ready keeps list order, the phase and the cooldown", function()
		local a = attack("a", 5, { 1, 2 })
		local b = attack("b", 5, { 3 })
		local c = attack("c", 5, { 1 })
		local ready = BossSchedule.ready({ a, b, c }, 1, 10, { a = 9, c = 11 })
		T.expect(#ready).toBe(1)
		T.expect(ready[1]).toBe(a)
		T.expect(#BossSchedule.ready({ a, b, c }, 1, 11, { a = 9, c = 11 })).toBe(2)
		T.expect(#BossSchedule.ready({ a, b, c }, 2, 0, {})).toBe(1)
		T.expect(#BossSchedule.ready({ b }, 1, 100, {})).toBe(0)
	end)

	T.it("G11: every attack of every phase of the four bosses gets at least half its rate; inferno flies", function()
		for _, id in { "grimrok", "morvane", "azgor", "vaelgrath" } do
			local def = Bosses.byId[id]
			for phase = 1, 3 do
				local cad = B.bossCadence(def, phase)
				for attackId, share in cad.rateShare do
					if share < 0.5 then
						error(`{id} phase {phase} {attackId}: {share} of its rate (G11 >= 0.5)`, 0)
					end
				end
			end
		end
		T.expect(B.bossCadence(Bosses.byId.azgor, 3).perMinute.inferno > 2).toBe(true)
	end)

	-- Control numbers of the default rule (S87; +-0.15 / min): 600 s in one phase, 0.05 s step, first use 5 s.
	T.it("the default rule reproduces the S87 control numbers (+-0.15 / min)", function()
		-- S134: the data of bosses 2.0 (new attacks, longer cooldowns, phases of the big blows)
		local CONTROL: { { string | number } } = {
			-- lochy-R01 (the school): phase 1 only the sweep and the leap, the splitter from phase 2
			{ "grimrok", 1, "sweep", 7.5 },
			{ "grimrok", 1, "leap", 3.7 },
			{ "grimrok", 2, "groundSplitter", 3.7 },
			{ "grimrok", 3, "sweep", 4.9 },
			{ "grimrok", 3, "leap", 2.5 },
			{ "grimrok", 3, "whirlwind", 2.5 },
			{ "grimrok", 3, "boulder", 2.4 },
			-- bossy.pomysly B5: the soul reap (out of a sarcophagus) stays in phase 3
			{ "morvane", 3, "shadowBoltFast", 5.0 },
			{ "morvane", 3, "curseField", 4.9 },
			{ "morvane", 3, "deathRing", 2.2 },
			{ "morvane", 3, "requiem", 1.1 },
			{ "morvane", 3, "soulReap", 1.7 },
			{ "azgor", 3, "fireWave", 4.4 },
			{ "azgor", 3, "flameCleave", 4.4 },
			{ "azgor", 3, "meteor", 2.4 },
			{ "azgor", 3, "inferno", 2.4 },
			{ "azgor", 3, "cinderBrand", 2.0 },
			-- audit lochy 2026-12-15 (P4): phase 3 "fire and ice" keeps only the breath, the ring and Absolute Zero;
			-- the hail, the avalanche and the comet moved to the sky (phase 2)
			{ "vaelgrath", 2, "blizzard", 3.2 },
			{ "vaelgrath", 2, "avalanche", 3.3 },
			{ "vaelgrath", 2, "iceComet", 1.7 },
			{ "vaelgrath", 3, "frostBreath", 4.9 },
			{ "vaelgrath", 3, "glacialRing", 3.3 },
			{ "vaelgrath", 3, "absoluteZero", 1.7 },
		}
		for _, c in CONTROL do
			local cad = B.bossCadence(Bosses.byId[c[1] :: string], c[2] :: number)
			local got = cad.perMinute[c[3] :: string]
			if got == nil or math.abs(got - (c[4] :: number)) > 0.15 then
				error(`{c[1]} phase {c[2]} {c[3]}: {got} per minute, control {c[4]}`, 0)
			end
		end
		-- the S83 list order stays reproducible through Balance.PICK_LIST_ORDER
		local old = B.bossCadence(Bosses.byId.grimrok, 3, { pick = B.PICK_LIST_ORDER })
		T.expect(old.perMinute.sweep).toBeNear(5.0, 0.15) -- S134 (6.4 before)
	end)

	-- S93: Azgor's lava 0.7 -> 2.2 (one tick ~20 % of a level 70 Mage after atkMul 0.36). S94: Vaelgrath's storm
	-- 1.4 -> 3.9 (one tick ~38 % of a level 100 Mage after atkMul 0.38)
	T.it("BossTuning keeps the values moved out of the server (2.2 / 2.2 / 3.9) and the model reads them", function()
		T.expect(BossTuning.globalGap).toBe(2.2)
		T.expect(BossTuning.hazards.azgor.lava).toBe(2.2)
		T.expect(BossTuning.hazards.vaelgrath.freezingStorm).toBe(3.9)
		T.expect(B.BOSS_GLOBAL_GAP).toBe(BossTuning.globalGap)
		T.expect(B.HAZARDS.azgor.damage).toBe(BossTuning.hazards.azgor.lava)
		T.expect(B.HAZARDS.vaelgrath.damage).toBe(BossTuning.hazards.vaelgrath.freezingStorm)
		-- S94 (B1b): the storm's tick and the flight come from the script's text, like the wiki's scriptConsts
		local consts = B.bossScriptConsts("vaelgrath")
		T.expect(B.HAZARDS.vaelgrath.every).toBe(consts.STORM_TICK)
		T.expect(consts.FLIGHT_SECONDS).toBe(22) -- audit lochy 2026-12-15: a real flight with two passes and a landing
	end)

	T.it("the server reads BossSchedule and BossTuning; the wiki's script constants stay as text", function()
		local function has(path: string, text: string)
			if not string.find(fs.readFile(path), text, 1, true) then
				error(`{path}: missing "{text}"`, 0)
			end
		end
		has("src/server/Entities/Boss.luau", "BossTuning.globalGap")
		has("src/server/Entities/Boss.luau", "BossSchedule.pick(")
		has("src/server/Entities/BossScripts/azgor.luau", "local TICK = 1")
		has("src/server/Entities/BossScripts/azgor.luau", "BossTuning.hazards.azgor.lava")
		has("src/server/Entities/BossScripts/vaelgrath.luau", "local STORM_TICK = 3")
		has("src/server/Entities/BossScripts/vaelgrath.luau", "BossTuning.hazards.vaelgrath.freezingStorm")
		-- S94 (C7): landing keeps a living wave's shield; audit lochy 2026-12-15: the flight's beats (Logic/VaelgrathFight)
		has("src/server/Entities/BossScripts/vaelgrath.luau", "#boss.shielded > 0")
		has(
			"src/server/Entities/BossScripts/vaelgrath.luau",
			"VaelgrathFight.flightPlan(FLIGHT_PASSES, PASS_GAP, LAND_WARN)"
		)
		T.expect(string.find(fs.readFile("src/server/Entities/Boss.luau"), "local GLOBAL_GAP", 1, true)).toBeNil()
	end)
end)
