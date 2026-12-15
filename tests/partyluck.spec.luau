--!strict
-- Kaplan A (pakiet I2): Lucky Heal, Long Streak, Shared Chance, Eternal Wheel, Fortune Favours the Bold
-- (Logic/PartyLuck) with a fixed-seed Rng.
local PartyLuck = require("../src/shared/Logic/PartyLuck")
local Rng = require("../src/shared/Logic/Rng")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")

local N = 6000

T.describe("PartyLuck (Kaplan A I2)", function()
	T.it("Lucky Heal: a d6 hits on a 6 about 1 time in 6, deterministic", function()
		local rng = Rng.new(4242)
		local spec = { sides = 6, on = 6 }
		local hits = 0
		for _ = 1, N do
			local hit, face = PartyLuck.healDie(rng, spec)
			T.expect(face).toBeBetween(1, 6)
			T.expect(hit).toBe(face == 6)
			if hit then
				hits += 1
			end
		end
		T.expect(math.abs(hits / N - 1 / 6) < 0.02).toBe(true)
		-- same seed, same rolls
		local a, b = Rng.new(9), Rng.new(9)
		for _ = 1, 40 do
			local ha, fa = PartyLuck.healDie(a, spec)
			local hb, fb = PartyLuck.healDie(b, spec)
			T.expect(ha).toBe(hb)
			T.expect(fa).toBe(fb)
		end
		-- "on" 1 always hits, no node never rolls (the rng is not touched)
		T.expect((PartyLuck.healDie(rng, { sides = 6, on = 1 }))).toBe(true)
		local c, d = Rng.new(5), Rng.new(5)
		T.expect((PartyLuck.healDie(c, nil))).toBe(false)
		T.expect(c:int(1, 1000)).toBe(d:int(1, 1000))
	end)

	T.it("Long Streak: +2 s per roll, at most +6 s per face", function()
		local spec = { seconds = 2, max = 6 }
		local added = 0
		local steps = {}
		for _ = 1, 5 do
			local add = PartyLuck.extendBy(added, spec)
			added += add
			table.insert(steps, add)
		end
		T.expect(steps).toEqual({ 2, 2, 2, 0, 0 })
		T.expect(added).toBe(6)
		T.expect(PartyLuck.extendBy(5, spec)).toBe(1)
		T.expect(PartyLuck.extendBy(0, nil)).toBe(0)
	end)

	T.it("Fortune Favours the Bold: faces x2 below 30% HP", function()
		local spec = { hp = 30, mul = 2 }
		T.expect(PartyLuck.boldMul(29, 100, spec)).toBe(2)
		T.expect(PartyLuck.boldMul(30, 100, spec)).toBe(1)
		T.expect(PartyLuck.boldMul(100, 100, spec)).toBe(1)
		T.expect(PartyLuck.boldMul(10, 100, nil)).toBe(1)
		T.expect(PartyLuck.boldMul(0, 100, spec)).toBe(1) -- dead: no roll anyway
	end)

	T.it("Shared Chance: 0.5% of max mana, at most once per second", function()
		local spec = { pct = 0.5, every = 1 }
		T.expect(PartyLuck.sharedMana(2000, spec, nil, 10)).toBe(10)
		T.expect(PartyLuck.sharedMana(2000, spec, 10, 10.5)).toBe(0)
		T.expect(PartyLuck.sharedMana(2000, spec, 10, 11)).toBe(10)
		T.expect(PartyLuck.sharedMana(2000, nil, nil, 10)).toBe(0)
		-- a stream of crits every 0.25 s for 4 s pays 4 times
		local lastAt: number? = nil
		local paid = 0
		for i = 0, 15 do
			local t = i * 0.25
			local mana = PartyLuck.sharedMana(1000, spec, lastAt, t)
			if mana > 0 then
				lastAt = t
				paid += 1
			end
		end
		T.expect(paid).toBe(4)
	end)

	T.it("Eternal Wheel: a roll every 8 s, the first at once", function()
		local lastAt: number? = nil
		local rolls = {}
		for t = 0, 24, 0.5 do
			if PartyLuck.autoDue(lastAt, t, 8) then
				lastAt = t
				table.insert(rolls, t)
			end
		end
		T.expect(rolls).toEqual({ 0, 8, 16, 24 })
		T.expect(PartyLuck.autoDue(nil, 0, 0)).toBe(false)
	end)

	T.it("the fields ride on the breakpoints of Roll of the Dice and Heal", function()
		local dice = SkillData.get("fortuneDice") :: SkillData.SkillDef
		local mods: { any } = {
			{
				rollExtend = { seconds = 2, max = 6 },
				rollSharedCrit = { pct = 0.5, every = 1 },
				rollBold = { hp = 30, mul = 2 },
			},
		}
		local def, behaviour = Skills.effective(dice, 1, nil, mods, true)
		T.expect(behaviour.rollExtend).toEqual({ seconds = 2, max = 6 })
		T.expect(behaviour.rollSharedCrit).toEqual({ pct = 0.5, every = 1 })
		T.expect(behaviour.rollBold).toEqual({ hp = 30, mul = 2 })
		T.expect(Skills.cooldown(def, 1, 0, behaviour)).toBe(Skills.cooldown(dice, 1, 0))
		local heal = SkillData.get("heal") :: SkillData.SkillDef
		local _, healBp = Skills.effective(heal, 1, nil, { { healDie = { sides = 6, on = 6 } } } :: { any }, true)
		T.expect(healBp.healDie).toEqual({ sides = 6, on = 6 })
	end)
end)

return nil
