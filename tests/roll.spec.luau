--!strict
local PartyBuffRules = require("./PartyBuffRules")
local Rng = require("../src/shared/Logic/Rng")
local Roll = require("../src/shared/Logic/Roll")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")

local N = 3000

T.describe("Roll (S70)", function()
	T.it("one face, uniform", function()
		-- one Rng for every draw: the first draw of many small seeds is nearly always face 1 (Logic/Rng)
		local rng = Rng.new(12345)
		local counts = { 0, 0, 0 }
		for _ = 1, N do
			local face = Roll.face(rng, 3)
			T.expect(face >= 1 and face <= 3 and face == math.floor(face)).toBe(true)
			counts[face] += 1
		end
		for i = 1, 3 do
			T.expect(math.abs(counts[i] / N - 1 / 3) < 0.05).toBe(true)
		end
		local doubles = 0
		for _ = 1, N do
			T.expect(#Roll.pick(rng, 3, 0)).toBe(1)
			local two = Roll.pick(rng, 3, 100)
			T.expect(#two == 2 and two[1] ~= two[2]).toBe(true)
			if #Roll.pick(rng, 3, 30) == 2 then
				doubles += 1
			end
		end
		T.expect(math.abs(doubles / N - 0.3) < 0.05).toBe(true)
		T.expect(#Roll.pick(rng, 1, 100)).toBe(1)
		local a, b = Rng.new(7), Rng.new(7)
		for _ = 1, 50 do
			T.expect(Roll.face(a, 3)).toBe(Roll.face(b, 3))
		end
	end)

	T.it("multipliers", function()
		T.expect(Roll.strength(0)).toBe(1)
		T.expect(Roll.strength(50)).toBe(1.5)
		T.expect(Roll.strength(100)).toBe(2)
		T.expect(Roll.multipliers(3, { 2 }, false, 0)).toEqual({ 0, 1, 0 })
		T.expect(Roll.multipliers(3, { 2 }, true, 50)).toEqual({ 1, 1.5, 1 })
		T.expect(Roll.multipliers(3, { 1, 3 }, false, 0)).toEqual({ 1, 0, 1 })
	end)

	T.it("dice data: three faces, cooldown >= duration", function()
		local CATEGORY = { blade = "allyCrit", wind = "allyHaste" }
		for _, id in { "fortuneDice", "wheelOfFortune" } do
			local skill = SkillData.byId[id]
			local seen: { [string]: number } = {}
			local misfortune = false
			for _, effect in skill.effects or {} do
				if effect.face then
					seen[effect.face] = (seen[effect.face] or 0) + 1
					T.expect({ id, effect.face, effect.category, effect.target })
						.toEqual({ id, effect.face, CATEGORY[effect.face], "allies" })
				elseif effect.kind == "misfortune" then
					misfortune = effect.target == "enemy" and effect.category == "enemyMiss"
				end
			end
			T.expect({ id, seen }).toEqual({ id, { blade = 1, wind = 1, spring = 1 } })
			T.expect({ id, misfortune }).toEqual({ id, id == "wheelOfFortune" })
			for _, rank in { 1, 5, 10 } do
				for _, five in { "a", "b" } do
					for _, ten in { "a", "b" } do
						local choices = { [`{id}:5`] = five, [`{id}:10`] = ten }
						local def = Skills.effective(skill, rank, choices, nil, true)
						local cooldown = Skills.cooldown(def, rank, 0)
						for _, effect in def.effects or {} do
							if effect.face then
								local duration = Skills.scaled(def, effect.duration, rank)
								T.expect({ id, rank, five, ten, cooldown >= duration })
									.toEqual({ id, rank, five, ten, true })
							end
						end
					end
				end
			end
		end
		for _, id in { "fortuneDice", "wheelOfFortune", "sanctuary", "guardianAngel", "prayer" } do
			T.expect({ id, PartyBuffRules.check(SkillData.byId[id]) }).toEqual({ id, {} })
		end
	end)
end)

T.describe("Roll: Kaplan A I1", function()
	T.it("pickWith without options draws exactly as pick", function()
		local a, b = Rng.new(99), Rng.new(99)
		for _ = 1, 200 do
			local r = Roll.pickWith(a, 3, { double = 30 })
			T.expect(r.picked).toEqual(Roll.pick(b, 3, 30))
			T.expect(r.mul).toBe(1)
			T.expect(r.streak).toBe(false)
		end
		local c, d = Rng.new(5), Rng.new(5)
		for _ = 1, 50 do
			T.expect(Roll.weighted(c, 3, 2, 1)).toBe(Roll.face(d, 3)) -- weight 1 = uniform, same draw
		end
	end)

	T.it("Loaded Dice: the favourite face x weight", function()
		local rng = Rng.new(2024)
		local counts = { 0, 0, 0 }
		for _ = 1, N do
			local face = Roll.weighted(rng, 3, 2, 2)
			counts[face] += 1
		end
		T.expect(math.abs(counts[2] / N - 0.5) < 0.05).toBe(true)
		T.expect(math.abs(counts[1] / N - 0.25) < 0.05).toBe(true)
		T.expect(math.abs(counts[3] / N - 0.25) < 0.05).toBe(true)
	end)

	T.it("Sure Fate: the worst face drawn once more", function()
		local rng = Rng.new(31337)
		local worst, rerolls = 0, 0
		for _ = 1, N do
			local face, rerolled = Roll.draw(rng, 3, { worst = 3, sureFate = true })
			if face == 3 then
				worst += 1
			end
			if rerolled then
				rerolls += 1
			end
		end
		T.expect(math.abs(worst / N - 1 / 9) < 0.03).toBe(true)
		T.expect(math.abs(rerolls / N - 1 / 3) < 0.05).toBe(true)
		-- off: one plain draw
		local a, b = Rng.new(8), Rng.new(8)
		T.expect((Roll.draw(a, 3, { worst = 3 }))).toBe(Roll.face(b, 3))
	end)

	T.it("Streak: two equal faces make the third certain and stronger", function()
		local memory = Roll.newMemory()
		Roll.remember(memory, 2, false)
		T.expect(Roll.streakFace(memory, 2)).toBeNil()
		Roll.remember(memory, 2, false)
		T.expect(Roll.streakFace(memory, 2)).toBe(2)
		local rng = Rng.new(1)
		local r = Roll.pickWith(rng, 3, { memory = memory, streakAfter = 2, streakMul = 2 })
		T.expect(r.picked).toEqual({ 2 })
		T.expect(r.streak).toBe(true)
		T.expect(r.mul).toBe(2)
		T.expect(Roll.multipliersWith(3, r, 50)).toEqual({ 0, 3, 0 })
		T.expect(memory.run).toBe(0) -- the streak starts again
		T.expect(memory.face).toBeNil()
		-- a different face breaks the run
		Roll.remember(memory, 1, false)
		Roll.remember(memory, 3, false)
		T.expect(memory).toEqual({ face = 3, run = 1 })
		-- off (no streakAfter): memory only counts
		local m2: Roll.Memory = { face = 1, run = 5 }
		local plain = Roll.pickWith(Rng.new(3), 3, { memory = m2 })
		T.expect(plain.streak).toBe(false)
		-- a long run: every third roll of the same face is certain (deterministic over many seeds)
		local streaks = 0
		local m3 = Roll.newMemory()
		local seq = Rng.new(777)
		for _ = 1, 600 do
			local res = Roll.pickWith(seq, 3, { memory = m3, streakAfter = 2, streakMul = 2 })
			if res.streak then
				streaks += 1
			end
		end
		T.expect(streaks > 0).toBe(true)
	end)

	T.it("Coin: a face drawn ahead is the next one, without Sure Fate", function()
		local rng = Rng.new(42)
		for face = 1, 3 do
			local r = Roll.pickWith(rng, 3, { forced = face, draw = { worst = face, sureFate = true } })
			T.expect(r.picked[1]).toBe(face)
			T.expect(r.rerolled).toBe(false)
		end
		-- Streak wins over the Coin
		local memory: Roll.Memory = { face = 1, run = 2 }
		T.expect(Roll.pickWith(rng, 3, { forced = 3, memory = memory, streakAfter = 2, streakMul = 2 }).picked)
			.toEqual({ 1 })
		-- an unknown forced face is a normal draw
		local a, b = Rng.new(11), Rng.new(11)
		T.expect(Roll.pickWith(a, 3, { forced = 9 }).picked).toEqual(Roll.pick(b, 3, 0))
		T.expect(Roll.indexOf({ "blade", "wind", "spring" }, "spring")).toBe(3)
		T.expect(Roll.indexOf({ "blade", "wind", "spring" }, nil)).toBeNil()
	end)

	T.it("Die in Hand: a different face", function()
		local rng = Rng.new(17)
		for _ = 1, 300 do
			T.expect(Roll.reroll(rng, 3, { 1, 3 })).toBe(2)
			local face = Roll.reroll(rng, 3, { 2 })
			T.expect(face ~= 2 and face >= 1 and face <= 3).toBe(true)
			local all = Roll.reroll(rng, 2, { 1, 2 })
			T.expect(all).toBe(2)
		end
		T.expect(Roll.reroll(rng, 1, { 1 })).toBe(1)
	end)

	T.it("Roll after Roll: charges", function()
		local c = Roll.newCharges(2)
		T.expect(Roll.chargeCast(c, 0, 10, 2)).toBe(true)
		T.expect(c).toEqual({ stored = 1, readyAt = 10 })
		T.expect(Roll.nextReady(c, 0)).toBe(0)
		T.expect(Roll.chargeCast(c, 1, 10, 2)).toBe(true)
		T.expect(Roll.nextReady(c, 1)).toBe(10)
		T.expect(Roll.chargeCast(c, 5, 10, 2)).toBe(false)
		T.expect(Roll.chargesNow(c, 10, 10, 2)).toBe(1)
		T.expect(c.readyAt).toBe(20)
		T.expect(Roll.chargeCast(c, 10, 10, 2)).toBe(true)
		T.expect(c).toEqual({ stored = 0, readyAt = 20 })
		T.expect(Roll.chargesNow(c, 25, 10, 2)).toBe(1)
		T.expect(Roll.chargesNow(c, 30, 10, 2)).toBe(2)
		T.expect(c.readyAt).toBe(0)
		-- shortened timer, refund, a lost node
		Roll.chargeCast(c, 40, 10, 2)
		Roll.chargeReduce(c, 41, 4)
		T.expect(c.readyAt).toBe(46)
		Roll.chargeReduce(c, 45, 100)
		T.expect(c.readyAt).toBe(45)
		Roll.chargeRefund(c, 2)
		T.expect(c).toEqual({ stored = 2, readyAt = 0 })
		local lost: Roll.Charges = { stored = 3, readyAt = 7 }
		T.expect(Roll.chargesNow(lost, 0, 10, 2)).toBe(2)
		-- the client's count
		T.expect(Roll.chargesShown(0, 2, 10, 10, 5)).toBe(0)
		T.expect(Roll.chargesShown(0, 2, 10, 10, 10)).toBe(1)
		T.expect(Roll.chargesShown(0, 2, 10, 10, 20)).toBe(2)
		T.expect(Roll.chargesShown(1, 2, 0, 10, 99)).toBe(1)
	end)

	T.it("data: the behaviours merge from nodes, the worst face is a face", function()
		local dice = SkillData.byId.fortuneDice
		local names: { string } = {}
		for _, effect in dice.effects or {} do
			if effect.face then
				table.insert(names, effect.face :: string)
			end
		end
		T.expect(dice.roll ~= nil and Roll.indexOf(names, (dice.roll :: any).worst) ~= nil).toBe(true)
		local mods: { any } = {
			{ rollStreak = { after = 2, mul = 2 }, rollPreroll = true },
			{ rollFavorite = 2, rollReroll = true, rollSureFate = true, cdCharges = 2 },
		}
		local def, behaviour = Skills.effective(dice, 1, nil, mods, true)
		T.expect(behaviour.rollStreak).toEqual({ after = 2, mul = 2 })
		T.expect(behaviour.rollPreroll).toBe(true)
		T.expect(behaviour.rollFavorite).toBe(2)
		T.expect(behaviour.rollReroll).toBe(true)
		T.expect(behaviour.rollSureFate).toBe(true)
		T.expect(behaviour.cdCharges).toBe(2)
		T.expect(Skills.cooldown(def, 1, 0, behaviour)).toBe(Skills.cooldown(dice, 1, 0))
	end)
end)

return nil
