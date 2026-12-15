--!strict
local EffectOrder = require("../src/shared/Logic/EffectOrder")
local EffectStack = require("../src/shared/Logic/EffectStack")
local SkillData = require("../src/shared/Data/Skills")
local T = require("./Test")

local function kinds(list: { any }): { string }
	local out = {}
	for _, item in list do
		table.insert(out, item.kind)
	end
	return out
end

T.describe("EffectOrder (walka-C)", function()
	T.it("control first, then protection, damage over time, other bad, good, counters", function()
		local sorted = EffectOrder.sort({
			{ kind = "arcaneCharge", left = 0 },
			{ kind = "statBuff", left = 4 },
			{ kind = "slow", left = 2 },
			{ kind = "poison", left = 6 },
			{ kind = "shield", left = 8 },
			{ kind = "stun", left = 1 },
		})
		T.expect(kinds(sorted)).toEqual({ "stun", "shield", "poison", "slow", "statBuff", "arcaneCharge" })
	end)

	T.it("bad and good go to separate rows; a cap never hides a control effect", function()
		local layout = EffectOrder.layout({
			{ kind = "statBuff", left = 4, skill = "battleCry" },
			{ kind = "statBuff", left = 3, skill = "haste" },
			{ kind = "shield", left = 8 },
			{ kind = "hot", left = 5 },
			{ kind = "poison", left = 6 },
			{ kind = "burn", left = 2 },
			{ kind = "root", left = 1.4 },
			{ kind = "freeze", left = 1 },
		}, 2)
		T.expect(kinds(layout.bad)).toEqual({ "freeze", "root" })
		T.expect(#layout.good).toBe(0)
		T.expect(#layout.rest).toBe(6)
		local roomy = EffectOrder.layout({ { kind = "poison", left = 6 }, { kind = "shield", left = 8 } }, 4)
		T.expect(kinds(roomy.bad)).toEqual({ "poison" })
		T.expect(kinds(roomy.good)).toEqual({ "shield" })
		T.expect(#EffectOrder.layout({ { kind = "x", left = 1 } }, nil).good).toBe(1)
	end)

	T.it("counters show their threshold, full in gold", function()
		local limit = SkillData.CHILL.threshold
		local text, full = EffectOrder.counter("chill", 2)
		T.expect(text).toBe(`2/{limit}`)
		T.expect(full).toBe(false)
		local stun = SkillData.BURN.stunAt
		local burnText, burnFull = EffectOrder.counter("burn", stun)
		T.expect(burnText).toBe(`{stun}/{stun}`)
		T.expect(burnFull).toBe(true)
		-- a single burn stack (no Kindling) says nothing; a poison shows its count above 1
		T.expect((EffectOrder.counter("burn", 1))).toBeNil()
		T.expect((EffectOrder.counter("poison", 3))).toBe("3")
		T.expect((EffectOrder.counter("poison", 1))).toBeNil()
		T.expect((EffectOrder.counter("arcaneCharge", 1, true))).toBe("1")
	end)
end)

T.describe("EffectStack split and owners (walka-C)", function()
	T.it("statBuffs of different skills stay apart; decode still merges them per kind", function()
		local raw = EffectStack.encode({
			{ kind = "statBuff", expiresAt = 14, skillId = "battleCry" },
			{ kind = "statBuff", expiresAt = 12, skillId = "haste" },
			{ kind = "statBuff", expiresAt = 13, skillId = "item" },
			{ kind = "slow", expiresAt = 12, value = 30, skillId = "frostNova" },
		}, 10)
		T.expect(raw).toBe("slow:12:30;statBuff:13;statBuff/battleCry:14;statBuff/haste:12")
		local split = EffectStack.decodeSplit(raw, 10)
		T.expect(#split).toBe(4)
		T.expect(split[3].skill).toBe("battleCry")
		local merged = EffectStack.decode(raw, 10)
		T.expect(#merged).toBe(2)
		T.expect(merged[2].kind).toBe("statBuff")
		T.expect(merged[2].left).toBe(4)
		T.expect(merged[2].skill).toBeNil()
	end)

	T.it("owners list the players behind each kind", function()
		local raw = EffectStack.encodeOwners({
			{ kind = "burn", expiresAt = 15, sourceKey = "p34" },
			{ kind = "burn", expiresAt = 15, sourceKey = "p12" },
			{ kind = "slow", expiresAt = 15, sourceKey = "env" },
			{ kind = "poison", expiresAt = 5, sourceKey = "p12" },
		}, 10)
		T.expect(raw).toBe("burn=12,34")
		local owners = EffectStack.decodeOwners(raw)
		T.expect(owners.burn[34]).toBe(true)
		T.expect(owners.slow).toBeNil()
		T.expect(EffectStack.encodeOwners({}, 0)).toBeNil()
		T.expect(next(EffectStack.decodeOwners("junk;=;x=y"))).toBeNil()
	end)
end)
