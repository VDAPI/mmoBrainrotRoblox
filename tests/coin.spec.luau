--!strict
-- Kapłan A, package K: the Fortune coin (Logic/Coin), the Gold Rush Fever as timed luck (Logic/Luck.withTimed) under
-- the Data/Luck caps (monsterItem 100, gold 15), Golden Touch's coin heal and the selfOnlyDice drawback.

local Coin = require("../src/shared/Logic/Coin")
local Drawbacks = require("../src/shared/Logic/Drawbacks")
local Luck = require("../src/shared/Logic/Luck")
local LuckData = require("../src/shared/Data/Luck")
local T = require("./Test")

-- Fixture: the hook totals of the Golden Loot road (Gold Rush 10 s / +30 / +15, Purse 5, Magnet 15, Golden Touch 8).
local GOLD_RUSH = { coinDrop = 10, coinLuck = 30, coinMove = 15 }
local function with(extra: { [string]: number }): { [string]: number }
	local hooks = table.clone(GOLD_RUSH)
	for key, value in extra do
		hooks[key] = value
	end
	return hooks
end

T.describe("Fortune coin (Kapłan A, K)", function()
	T.it("only a coinDrop node drops coins; the hooks become the rules", function()
		T.expect(Coin.rules({})).toBe(nil)
		T.expect(Coin.rules({ coinLuck = 30, coinPurse = 5 })).toBe(nil)
		local rules = Coin.rules(with({ coinPurse = 5, coinMagnet = 15, coinHeal = 8 })) :: Coin.Rules
		T.expect(rules.fever).toBe(10)
		T.expect(rules.luck).toBe(30)
		T.expect(rules.move).toBe(15)
		T.expect(rules.purse).toBe(5)
		T.expect(rules.magnet).toBe(15)
		T.expect(rules.heal).toBe(8)
		-- negative or broken totals count as none
		local odd = Coin.rules(with({ coinPurse = -2, coinHeal = 0 / 0 })) :: Coin.Rules
		T.expect(odd.purse).toBe(0)
		T.expect(odd.heal).toBe(0)
	end)

	T.it("elites drop, normal monsters and bosses do not", function()
		T.expect(Coin.dropsFrom("elite")).toBe(true)
		T.expect(Coin.dropsFrom("elite2")).toBe(true)
		T.expect(Coin.dropsFrom("normal")).toBe(false)
		T.expect(Coin.dropsFrom("boss")).toBe(false)
		T.expect(Coin.dropsFrom(nil)).toBe(false)
	end)

	T.it("pickup within 3 studs; the magnet pulls from 15, never from farther", function()
		local plain = Coin.rules(GOLD_RUSH) :: Coin.Rules
		local magnet = Coin.rules(with({ coinMagnet = 15 })) :: Coin.Rules
		T.expect(LuckData.coin.pickup).toBe(3)
		T.expect(Coin.reach(3, plain)).toBe("pick")
		T.expect(Coin.reach(3.1, plain)).toBe(nil)
		T.expect(Coin.reach(10, magnet)).toBe("pull")
		T.expect(Coin.reach(15, magnet)).toBe("pull")
		T.expect(Coin.reach(15.5, magnet)).toBe(nil)
		T.expect(Coin.reach(2, magnet)).toBe("pick")
		-- a pulled coin closes in at pullSpeed and never overshoots
		T.expect(Coin.pullFraction(40, 0.5)).toBeNear(LuckData.coin.pullSpeed * 0.5 / 40, 1e-9)
		T.expect(Coin.pullFraction(1, 1)).toBe(1)
		T.expect(Coin.pullFraction(0, 0.1)).toBe(1)
	end)

	T.it("ground coins last 20 s", function()
		T.expect(LuckData.coin.life).toBe(20)
		T.expect(Coin.expired(100, 119.9)).toBe(false)
		T.expect(Coin.expired(100, 120)).toBe(true)
	end)

	T.it("Purse keeps up to 5 coins, then a coin is spent at once; without it every coin is spent", function()
		local plain = Coin.rules(GOLD_RUSH) :: Coin.Rules
		local purse = Coin.rules(with({ coinPurse = 5 })) :: Coin.Rules
		T.expect(Coin.onPick(plain, 0)).toBe("fever")
		for n = 0, 4 do
			T.expect(Coin.onPick(purse, n)).toBe("purse")
		end
		T.expect(Coin.onPick(purse, 5)).toBe("fever")
	end)

	T.it("Fever: 10 s per coin, added to a running one, at most feverMax s ahead", function()
		local rules = Coin.rules(GOLD_RUSH) :: Coin.Rules
		T.expect(Coin.feverEnd(100, nil, rules, 1)).toBe(110)
		T.expect(Coin.feverEnd(100, 105, rules, 1)).toBe(115)
		T.expect(Coin.feverEnd(100, 90, rules, 1)).toBe(110) -- an old end counts from now
		T.expect(Coin.feverEnd(100, nil, rules, 5)).toBe(150) -- a full purse
		T.expect(Coin.feverEnd(100, 150, rules, 5)).toBe(100 + LuckData.coin.feverMax)
		T.expect(Coin.feverEnd(100, nil, rules, 0)).toBe(100)
	end)

	T.it("timed luck adds while it runs, the strongest entry per field, never past the caps", function()
		local raw = { monsterItem = 20, gold = 10 }
		local timed: { Luck.Timed } = {
			{ field = "monsterItem", value = 30, endsAt = 110 },
			{ field = "monsterItem", value = 25, endsAt = 120 },
			{ field = "gold", value = 30, endsAt = 110 },
			{ field = "nonsense", value = 50, endsAt = 110 },
		}
		local during = Luck.withTimed(raw, timed, 105)
		T.expect(during.monsterItem).toBe(50)
		T.expect(during.gold).toBe(40)
		T.expect(during.nonsense).toBe(nil)
		T.expect(raw.monsterItem).toBe(20) -- the input stays
		local after = Luck.withTimed(raw, timed, 115)
		T.expect(after.monsterItem).toBe(45) -- only the later entry runs
		T.expect(after.gold).toBe(10)
		T.expect(Luck.withTimed(raw, timed, 120).monsterItem).toBe(20)
		T.expect(Luck.withTimed(raw, nil, 0).monsterItem).toBe(20)

		-- caps: monsterItem 100 (also with dropBonus: one cap), gold 15
		T.expect(LuckData.fields.monsterItem.cap).toBe(100)
		T.expect(LuckData.monsterItemCap).toBe(100)
		T.expect(LuckData.fields.gold.cap).toBe(15)
		local high = Luck.withTimed(
			{ monsterItem = 90, gold = 15 },
			{ { field = "monsterItem", value = 30, endsAt = 10 }, { field = "gold", value = 30, endsAt = 10 } },
			0
		)
		local solo = Luck.monster({ { name = "priest", luck = high, dropBonus = 40 } })
		T.expect(solo.fortune).toBe(100)
		T.expect(solo.itemBonus).toBe(100)
		T.expect(solo.gold).toBe(15)
		-- the Fever of one priest is the party's best luck, not added to another priest's
		local party = Luck.monster({
			{
				name = "a",
				luck = Luck.withTimed({ monsterItem = 20 }, { { field = "monsterItem", value = 30, endsAt = 10 } }, 0),
			},
			{ name = "b", luck = { monsterItem = 40 } },
		})
		T.expect(party.fortune).toBe(50)
		T.expect(party.from).toBe("a")
		-- PvP: no luck at all
		T.expect(Luck.monster({ { name = "a", luck = high } }, { pvp = true }).itemBonus).toBe(0)
	end)

	T.it("Golden Touch: 8% of max HP and of max mana per coin, whole points", function()
		local touch = Coin.rules(with({ coinHeal = 8 })) :: Coin.Rules
		local hp, mana = Coin.heal(touch, 1000, 455)
		T.expect(hp).toBe(80)
		T.expect(mana).toBe(36)
		local none, none2 = Coin.heal(Coin.rules(GOLD_RUSH) :: Coin.Rules, 1000, 500)
		T.expect(none).toBe(0)
		T.expect(none2).toBe(0)
	end)

	T.it("selfOnlyDice: the faces land on the caster only", function()
		local allies = { "ally1", "me", "ally2" }
		T.expect(Drawbacks.diceAllies(allies, "me", 0)).toBe(allies)
		T.expect(Drawbacks.diceAllies(allies, "me", nil)).toBe(allies)
		local own = Drawbacks.diceAllies(allies, "me", 1)
		T.expect(#own).toBe(1)
		T.expect(own[1]).toBe("me")
		T.expect(#Drawbacks.diceAllies({ "ally1" }, "me", 1)).toBe(0)
		T.expect(Drawbacks.HOOKS.selfOnlyDice).toBe("selfOnlyDice")
	end)
end)
