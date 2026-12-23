--!strict
-- Audit lochy 2026-12-15: Azgor's lava and Chains, Vaelgrath's storm, flight and finisher, the mastery feats
-- (Logic/AzgorFight, Logic/VaelgrathFight, Logic/BossFeats) and their wiring in the data and the scripts.

local fs = require("@lune/fs")

local Achievements = require("../src/shared/Data/Achievements")
local AchLogic = require("../src/shared/Logic/Achievements")
local AzgorFight = require("../src/shared/Logic/AzgorFight")
local BossConsts = require("../tools/WikiData/Bosses")
local BossFeats = require("../src/shared/Logic/BossFeats")
local BossTuning = require("../src/shared/Data/BossTuning")
local Bosses = require("../src/shared/Data/Bosses")
local Sfx = require("../src/shared/Data/Sfx")
local T = require("./Test")
local VaelgrathFight = require("../src/shared/Logic/VaelgrathFight")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local function consts(id: string): { [string]: number }
	return BossConsts.scriptConsts(fs.readFile(`src/server/Entities/BossScripts/{id}.luau`))
end

T.describe("Azgor: lava by health and the Chains (audit lochy 2026-12-15)", function()
	T.it("the safe circle shrinks with Azgor's HP from 35 % to 5 %, not with time", function()
		local c = consts("azgor")
		local function r(hp: number): number
			return AzgorFight.safeRadius(hp, c.SHRINK_FROM, c.SHRINK_TO, c.SAFE_START, c.SAFE_END)
		end
		T.expect(c.SHRINK_FROM).toBe(Bosses.byId.azgor.phases[2])
		T.expect(r(0.35)).toBe(50)
		T.expect(r(0.5)).toBe(50)
		T.expect(r(0.2)).toBeNear(35, 1e-9)
		T.expect(r(0.05)).toBe(20)
		T.expect(r(0)).toBe(20)
		-- 3 s of warning before the first burn
		T.expect(c.WARN).toBe(3)
	end)

	T.it("the lava burns everywhere past the safe circle up to over the moat (no ledge to wait on)", function()
		local c = consts("azgor")
		T.expect(c.LAVA_OUTER >= 96).toBe(true) -- the moat's outer bank (Data/CaveShapes dungeon_ashen)
		T.expect(AzgorFight.burns(30, 30, c.LAVA_OUTER)).toBe(false)
		T.expect(AzgorFight.burns(31, 30, c.LAVA_OUTER)).toBe(true)
		T.expect(AzgorFight.burns(78, 20, c.LAVA_OUTER)).toBe(true) -- the old unburnt band 74-82
		T.expect(AzgorFight.burns(95, 20, c.LAVA_OUTER)).toBe(true)
	end)

	T.it("three runes, all within the window bind; a late third starts a new try", function()
		local spots = AzgorFight.runeSpots(22, 0)
		T.expect(#spots).toBe(3)
		for _, p in spots do
			T.expect(math.sqrt(p.x * p.x + p.z * p.z)).toBeNear(22, 1e-6)
		end
		local w = BossTuning.chains.window
		T.expect(w).toBe(6)
		T.expect(BossTuning.chains.seconds).toBe(8)
		T.expect(BossTuning.chains.damageTaken).toBe(1.25)
		local ch = AzgorFight.newChains(0, BossTuning.chains.life)
		T.expect(AzgorFight.touch(ch, 1, 1, w)).toBe("lit")
		T.expect(AzgorFight.touch(ch, 1, 1.5, w)).toBeNil() -- already lit
		T.expect(AzgorFight.touch(ch, 2, 3, w)).toBe("lit")
		T.expect(AzgorFight.touch(ch, 3, 6.5, w)).toBe("bound")
		-- too slow: the window passes, the runes go dark and the next touch starts again
		local late = AzgorFight.newChains(0, 15)
		AzgorFight.touch(late, 1, 0, w)
		AzgorFight.touch(late, 2, 3, w)
		T.expect(AzgorFight.lapse(late, 7, w)).toBe(true)
		T.expect(late.lit).toEqual({ false, false, false })
		T.expect(AzgorFight.touch(late, 3, 8, w)).toBe("lit")
		-- the runes fade
		T.expect(AzgorFight.touch(late, 1, 15, w)).toBeNil()
	end)

	T.it("one fighter can run the three runes within the window, also at the start of phase 3", function()
		local c = consts("azgor")
		local chains = BossTuning.chains
		T.expect(AzgorFight.runeRing(c.SAFE_START, chains.ringMax)).toBe(30)
		T.expect(AzgorFight.runeRing(c.SAFE_END, chains.ringMax)).toBe(15)
		-- the way from the first rune to the third: two chords less the runes' own radius
		for _, ring in { chains.ring, chains.ringMax } do
			local spots = AzgorFight.runeSpots(ring, 0)
			local leg = math.sqrt((spots[1].x - spots[2].x) ^ 2 + (spots[1].z - spots[2].z) ^ 2)
			local way = 2 * (leg - 2 * c.RUNE_SIZE) + c.RUNE_SIZE
			T.expect({ ring, way <= 16 * chains.window }).toEqual({ ring, true })
		end
	end)

	T.it("4 helpers at the boss's level; the texts name the Furnace and the Volcanic Blow", function()
		for _, summon in Bosses.byId.azgor.summons do
			T.expect({ summon.count, summon.level }).toEqual({ 4, 70 })
		end
		T.expect(pl["boss.azgor.attack.volcanoHeart"]).toBe("Wulkaniczny Cios")
		T.expect(string.find(pl["quest.boss_azgor.progress"], "Palenisku", 1, true) ~= nil).toBe(true)
		T.expect(string.find(pl["boss.azgor.phase3"], "Lawa", 1, true) ~= nil).toBe(true)
		-- the boss's meteor and fireballs sound lower than the Mage's
		T.expect(Sfx.get("boss.azgor.meteor") ~= nil).toBe(true)
		T.expect((Sfx.get("boss.azgor.meteor") :: any).pitch[2] < (Sfx.get("skill.meteor") :: any).pitch[1]).toBe(true)
	end)
end)

T.describe("Vaelgrath: storm, flight, finisher (audit lochy 2026-12-15)", function()
	T.it("the storm chills twice before the freezing blow; warmth clears it", function()
		local c = consts("vaelgrath")
		T.expect(c.CHILL_PIPS).toBe(3)
		local marks, hit = VaelgrathFight.chill(0, false, 3)
		T.expect({ marks, hit }).toEqual({ 1, false })
		marks, hit = VaelgrathFight.chill(marks, false, 3)
		T.expect({ marks, hit }).toEqual({ 2, false })
		marks, hit = VaelgrathFight.chill(marks, false, 3)
		T.expect({ marks, hit }).toEqual({ 3, true })
		marks, hit = VaelgrathFight.chill(marks, false, 3)
		T.expect({ marks, hit }).toEqual({ 3, true }) -- still out there: every tick
		marks, hit = VaelgrathFight.chill(marks, true, 3)
		T.expect({ marks, hit }).toEqual({ 0, false })
		-- the warm circle of the lair's dressing is the storm's radius (Logic/CaveDress/DragonLair)
		local lair = fs.readFile("src/shared/Logic/CaveDress/DragonLair.luau")
		T.expect(string.find(lair, `local WARM_RADIUS = {c.WARM_RADIUS}`, 1, true) ~= nil).toBe(true)
		T.expect(pl["boss.vaelgrath.phase3"]).toBe("Burza mrozu! Stań przy ogniu")
	end)

	T.it("two neighbouring fires burn; the older one flickers and the turn moves on (B2)", function()
		local c = consts("vaelgrath")
		local rule = BossTuning.braziers
		for turn = 0, 7 do
			for slot = 0, 3 do
				local at = turn * rule.every + 0.5
				local lit, fading = VaelgrathFight.brazier(slot, 4, at, rule)
				T.expect(lit).toBe((slot - turn) % 4 < rule.lit)
				T.expect(fading).toBe(false)
				local _, dying = VaelgrathFight.brazier(slot, 4, at + rule.every - 1, rule)
				T.expect(dying).toBe(slot == turn % 4)
				-- a fire about to die always has a neighbour that burns on through the next turn
				if dying then
					T.expect((VaelgrathFight.brazier((slot + 1) % 4, 4, (turn + 1) * rule.every, rule))).toBe(true)
				end
			end
		end
		-- the run between two neighbours (64 studs, warm edge to warm edge) ends before the freezing third mark
		T.expect((64 - 2 * c.WARM_RADIUS) / 16 < (c.CHILL_PIPS - 1) * c.STORM_TICK).toBe(true)
	end)

	T.it("the flight: two passes and a landing within FLIGHT_SECONDS", function()
		local c = consts("vaelgrath")
		local plan = VaelgrathFight.flightPlan(c.FLIGHT_PASSES, c.PASS_GAP, c.LAND_WARN)
		T.expect(#plan.passes).toBe(2)
		T.expect(plan.passes[1] > plan.rise).toBe(true)
		T.expect(plan.land > plan.passes[2] + c.PASS_WARN).toBe(true)
		T.expect(plan.total <= c.FLIGHT_SECONDS).toBe(true)
		-- B3: the hail falls after each run (warning and flight over) and has landed before the next warning
		local hailWindup = 0
		for _, attack in Bosses.byId.vaelgrath.attacks do
			hailWindup = if attack.id == "blizzard" then attack.windup else hailWindup
		end
		T.expect(#plan.hails).toBe(2)
		for i, at in plan.hails do
			T.expect(at > plan.passes[i] + c.PASS_WARN + 1.15).toBe(true)
			T.expect(at + hailWindup < (plan.passes[i + 1] or plan.land)).toBe(true)
		end
		T.expect(c.FLIGHT_SECONDS - plan.total < 1).toBe(true)
		-- a pass crosses the arena through its aim
		local from, to = VaelgrathFight.passLine(40, 0, nil)
		T.expect(from.x).toBeNear(40, 1e-6)
		T.expect(to.x).toBeNear(-40, 1e-6)
		local a, b = VaelgrathFight.passLine(40, math.pi / 2, { x = 10, z = 0 })
		T.expect(math.sqrt((b.x - a.x) ^ 2 + (b.z - a.z) ^ 2)).toBeNear(80, 1e-6)
		-- bossy-R06: wherever the fighter stands, the breath passes over it and the dragon turns short of the hall's ribs
		-- (nothing of the hall comes under 45 studs within 80 of the middle)
		T.expect(c.FLIGHT_EDGE + 14 <= 80 and c.FLIGHT_HEIGHT + 19 < 45).toBe(true)
		local start = c.FLIGHT_RADIUS + 4
		for angle = 0, 350, 10 do
			for r = 0, c.BREATH_EDGE - 2, 6 do
				local aim = { x = r, z = 0 }
				local s, breath = VaelgrathFight.passLine(start, math.rad(angle), aim, c.BREATH_EDGE)
				local _, turn = VaelgrathFight.passLine(start, math.rad(angle), aim, c.FLIGHT_EDGE)
				T.expect(math.sqrt(turn.x ^ 2 + turn.z ^ 2) <= c.FLIGHT_EDGE + 1e-6).toBe(true)
				T.expect(math.sqrt(breath.x ^ 2 + breath.z ^ 2) <= c.BREATH_EDGE + 1e-6).toBe(true)
				local length = math.sqrt((breath.x - s.x) ^ 2 + (breath.z - s.z) ^ 2)
				local far = math.sqrt((aim.x - s.x) ^ 2 + (aim.z - s.z) ^ 2)
				T.expect(length >= math.min(far, start * 2) - 1e-6).toBe(true)
			end
		end
		-- the phase 2 spawn no longer shield the dragon (the flight is its window)
		for _, summon in Bosses.byId.vaelgrath.summons do
			T.expect(summon.shield == true).toBe(summon.phase == 3)
		end
		T.expect(BossTuning.hazards.vaelgrath.flightBreath > 0).toBe(true)
		T.expect(BossTuning.hazards.vaelgrath.landing > 0).toBe(true)
	end)

	T.it("one thought per phase; names: Hail of Ice vs the Ice Comet", function()
		local phasesOf: { [string]: { number } } = {}
		for _, attack in Bosses.byId.vaelgrath.attacks do
			phasesOf[attack.id] = attack.phases
		end
		T.expect(phasesOf.blizzard).toEqual({ 2 })
		T.expect(phasesOf.iceComet).toEqual({ 2 })
		T.expect(phasesOf.glacialRing).toEqual({ 3 })
		T.expect(phasesOf.absoluteZero).toEqual({ 3 })
		for _, entry in BossTuning.patterns.vaelgrath.ambient do
			T.expect(table.find(entry.phases, 3)).toBeNil()
		end
		T.expect(pl["boss.vaelgrath.attack.blizzard"]).toBe("Grad Lodu")
		T.expect(pl["boss.vaelgrath.phase2"] ~= pl["boss.vaelgrath.attack.blizzard"]).toBe(true)
	end)

	T.it("the finisher comes once at 10 %", function()
		T.expect(consts("vaelgrath").FINISH_AT).toBe(0.1)
		T.expect(VaelgrathFight.finisherDue(0.11, 0.1, false)).toBe(false)
		T.expect(VaelgrathFight.finisherDue(0.1, 0.1, false)).toBe(true)
		T.expect(VaelgrathFight.finisherDue(0.05, 0.1, true)).toBe(false)
		T.expect(VaelgrathFight.finisherDue(0, 0.1, false)).toBe(false)
		for _, key in { "boss.vaelgrath.thorn", "boss.vaelgrath.thornObject", "boss.vaelgrath.falls" } do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
	end)
end)

T.describe("Morvane's sarcophagi (bossy.pomysly B5)", function()
	T.it("the reap from the sarcophagus nearest to the target reaches every spot and can be left in time", function()
		local rule = BossTuning.sarcophagi
		local morvane = Bosses.byId.morvane
		local anchors = morvane.summons[1].anchors :: { { number } }
		for deg = 0, 355, 5 do
			for _, r in { 0, 40, 74 } do
				local x, z = math.cos(math.rad(deg)) * r, math.sin(math.rad(deg)) * r
				local best = math.huge
				for _, a in anchors do
					best = math.min(best, math.sqrt((a[1] - x) ^ 2 + (a[2] - z) ^ 2))
				end
				T.expect(best <= rule.radius).toBe(true)
				-- half the cone's width there, at the walking pace, within the windup
				T.expect(best * math.tan(math.rad(rule.angle / 2)) / 16 < 1.8).toBe(true)
			end
		end
	end)
end)

T.describe("Boss messages (bossy.walka)", function()
	T.it("every message Entities/Boss announces has its text in both languages", function()
		for _, def in Bosses.all do
			local keys = { "enrage" }
			for phase = 1, #def.phases + 1 do
				table.insert(keys, `phase{phase}`)
			end
			for _, summon in def.summons do
				if summon.shield then
					table.insert(keys, "shieldDown")
				end
			end
			for _, attack in def.attacks do
				if attack.channel and attack.channel.finale then
					table.insert(keys, "falter")
				end
			end
			for _, short in keys do
				local key = `boss.{def.id}.{short}`
				T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
			end
		end
	end)
end)

T.describe("Boss mastery feats (audit lochy 2026-12-15)", function()
	T.it("the feats of a fight", function()
		local base = { seconds = 300, phase = 3, channels = 2, broken = 2, frozen = 0, burns = 0 }
		T.expect(BossFeats.of("vaelgrath", base)).toEqual({ "vg_warm", "vg_zero" })
		local fast = table.clone(base)
		fast.seconds = 200
		fast.frozen = 1
		fast.broken = 1
		T.expect(BossFeats.of("vaelgrath", fast)).toEqual({ "vg_swift" })
		T.expect(BossFeats.of("azgor", base)).toEqual({ "az_coolhead" })
		local burnt = table.clone(base)
		burnt.burns = 3
		T.expect(BossFeats.of("azgor", burnt)).toEqual({})
		T.expect(BossFeats.of("grimrok", base)).toEqual({})
	end)

	T.it("every feat has an achievement with a title (no power) and the boss event fills the set", function()
		for _, feat in BossFeats.ids do
			local found = nil
			for _, def in Achievements.list do
				if def.counter == "bossFeats" and def.key == feat then
					found = def
				end
			end
			T.expect({ feat, found ~= nil }).toEqual({ feat, true })
			if found then
				local reward = found.reward or {}
				T.expect({ feat, reward.title ~= nil, reward.shards, reward.gold }).toEqual({ feat, true, nil, nil })
				T.expect({ feat, pl[`ach.{found.id}.name`] ~= nil, en[`ach.{found.id}.desc`] ~= nil }).toEqual({
					feat,
					true,
					true,
				})
			end
		end
		local entries = AchLogic.entriesFor("boss", { bossId = "vaelgrath", party = 3, feats = { "vg_zero", "nope" } })
		local keys = {}
		for _, e in entries do
			if e.counter == "bossFeats" then
				table.insert(keys, e.key)
			end
		end
		T.expect(keys).toEqual({ "vg_zero" })
	end)
end)
