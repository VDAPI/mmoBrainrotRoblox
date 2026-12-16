--!strict
-- Audyt R01 postac-okno (owner 2026-12-15): the statistics say what they do (P2), only rows that mean something show
-- (P3), stat points are marked and their effect shown (P4), and the character has one power number against the norm
-- of his level (P1, P5). Logic/StatInsight, Logic/CharacterPower, Data/PowerNorm (tools/power_norm.luau).
local Balance = require("./Balance")
local CharacterPower = require("../src/shared/Logic/CharacterPower")
local Classes = require("../src/shared/Data/Classes")
local Damage = require("../src/shared/Logic/Damage")
local PowerData = require("../src/shared/Data/CharacterPower")
local PowerNorm = require("../src/shared/Data/PowerNorm")
local StatCalc = require("../src/shared/Logic/StatCalc")
local StatInsight = require("../src/shared/Logic/StatInsight")
local Stats = require("../src/shared/Data/Stats")
local T = require("./Test")

local pl = require("../src/shared/Data/Localization/pl") :: any
local en = require("../src/shared/Data/Localization/en") :: any

local function fresh(classId: string, level: number?): { [string]: number }
	local class = Classes.get(classId) :: any
	return StatCalc.compute({ level = level or 1, stats = class.startStats }).values
end

T.describe("Character power (P1, P5)", function()
	T.it("the norm covers every level and never falls", function()
		T.expect(#PowerNorm.norm).toBe(100)
		for level = 2, 100 do
			T.expect(PowerNorm.norm[level] >= PowerNorm.norm[level - 1]).toBe(true)
		end
	end)

	T.it("the norm follows the balance model (else: lune run tools/power_norm.luau)", function()
		for _, level in { 5, 20, 34, 60, 100 } do
			local sum, n = 0, 0
			for id in Classes.byId do
				sum += CharacterPower.raw(Balance.player(id, level) :: any)
				n += 1
			end
			-- 10 %: a balance session's small change does not break this spec, a stale table does
			T.expect(sum / n / PowerNorm.norm[level]).toBeBetween(0.9, 1.1)
		end
	end)

	T.it("is the /balance power times the scale, the convention player of a level reads fair", function()
		for id in Classes.byId do
			local p = Balance.player(id, 34) :: any
			local power = CharacterPower.of(34, p.values, p.hooks, p.magic)
			T.expect(power).toBeNear(Balance.power(p, 34) * PowerData.scale, 1)
			T.expect(CharacterPower.rating(power, 34)).toBe("fair")
		end
	end)

	T.it("grows with the level and with better gear", function()
		local low = Balance.player("Warrior", 20) :: any
		local high = Balance.player("Warrior", 60) :: any
		local epic = Balance.player("Warrior", 60, { rarity = 4 }) :: any
		local a = CharacterPower.of(20, low.values, low.hooks, low.magic)
		local b = CharacterPower.of(60, high.values, high.hooks, high.magic)
		local c = CharacterPower.of(60, epic.values, epic.hooks, epic.magic)
		T.expect(b > a).toBe(true)
		T.expect(c > b).toBe(true)
	end)

	T.it("labels by the share of the norm", function()
		local norm = CharacterPower.norm(50)
		T.expect(CharacterPower.rating(norm * 0.5, 50)).toBe("weak")
		T.expect(CharacterPower.rating(norm, 50)).toBe("fair")
		T.expect(CharacterPower.rating(norm * 1.2, 50)).toBe("strong")
		T.expect(CharacterPower.rating(norm * 2, 50)).toBe("top")
		-- out of range levels use the nearest row
		T.expect(CharacterPower.norm(0)).toBe(CharacterPower.norm(1))
		T.expect(CharacterPower.norm(250)).toBe(CharacterPower.norm(100))
	end)

	T.it("a fresh character without a weapon is weak, never zero", function()
		local power = CharacterPower.of(1, fresh("Warrior"), nil, false)
		T.expect(power > 0).toBe(true)
		T.expect(CharacterPower.rating(power, 1)).toBe("weak")
	end)

	T.it("defence in % is the game's reduction (armour as it counts against monsters)", function()
		T.expect(CharacterPower.reduction("armor", 420, 34))
			.toBeNear(Damage.reduction(Damage.playerArmor(420), 34) * 100, 1e-9)
		T.expect(CharacterPower.reduction("mres", 100, 34)).toBeNear(Damage.reduction(100, 34) * 100, 1e-9)
		T.expect(CharacterPower.reduction("armor", 0, 34)).toBe(0)
	end)

	T.it("auto stat points: on below the level, then one question; the player's choice wins", function()
		local until_ = PowerData.autoStatsUntil
		T.expect({ CharacterPower.autoStats(nil, until_ - 1) }).toEqual({ true, false })
		T.expect({ CharacterPower.autoStats(nil, until_) }).toEqual({ false, true })
		T.expect({ CharacterPower.autoStats(true, 50) }).toEqual({ true, false })
		T.expect({ CharacterPower.autoStats(false, 2) }).toEqual({ false, false })
	end)
end)

T.describe("Statistics say what they do (P2)", function()
	T.it("every derived stat has an effect line in both languages", function()
		for _, def in Stats.list do
			T.expect(type(pl[`stat.{def.id}.effect`])).toBe("string")
			T.expect(type(en[`stat.{def.id}.effect`])).toBe("string")
		end
	end)

	T.it("armour and magic resistance give the % of a monster's hit of the level", function()
		local values = { armor = 420, mres = 100, critChance = 5.2, critDmg = 150 }
		local armor = StatInsight.effect("armor", values, 34, ",")
		T.expect(armor.pct).toBe(StatInsight.short(CharacterPower.reduction("armor", 420, 34), ","))
		T.expect(armor.level).toBe(34)
		T.expect(StatInsight.effect("critChance", values, 34, ",").mul).toBe("150")
		T.expect(StatInsight.effect("critChance", values, 34, ",").v).toBe("5,2")
		T.expect(StatInsight.short(3, ".")).toBe("3")
	end)
end)

T.describe("Only what matters (P3)", function()
	T.it("hides zeros and the other class's resource", function()
		T.expect(StatInsight.hidden("maxMana", 200, "energy")).toBe(true)
		T.expect(StatInsight.hidden("maxEnergy", 104, "mana")).toBe(true)
		T.expect(StatInsight.hidden("maxMana", 200, "mana")).toBe(false)
		T.expect(StatInsight.hidden("resFire", 0, "mana")).toBe(true)
		T.expect(StatInsight.hidden("resFire", 5, "mana")).toBe(false)
	end)

	T.it("a fresh Warrior sees about half of the rows", function()
		local values = fresh("Warrior")
		local hidden = StatInsight.hiddenCount(values, "energy")
		T.expect(hidden).toBeBetween(15, #Stats.list - 10)
	end)

	T.it("a folded group names its two numbers", function()
		local values = fresh("Mage")
		T.expect(StatInsight.summaryIds("offense", "magic", "mana", values)).toEqual({ "magAtk", "critChance" })
		T.expect(StatInsight.summaryIds("defense", "magic", "mana", values)).toEqual({ "armor", "mres" })
		T.expect(StatInsight.summaryIds("resources", "phys", "energy", values)).toEqual({ "maxHp", "maxEnergy" })
		T.expect(#StatInsight.summaryIds("other", "phys", "energy", values)).toBe(0)
	end)
end)

T.describe("Smart stat points (P4)", function()
	T.it("stars the plan, warns about a stat the weapon ignores", function()
		local warrior = (Classes.get("Warrior") :: any).statPlan
		T.expect(StatInsight.pointMark("str", warrior, "phys", false)).toBe("main")
		T.expect(StatInsight.pointMark("vit", warrior, "phys", false)).toBe("main")
		T.expect(StatInsight.pointMark("dex", warrior, "phys", false)).toBe("weak")
		T.expect(StatInsight.pointMark("int", warrior, "phys", false)).toBe("weak")
		local hunter = (Classes.get("Hunter") :: any).statPlan
		T.expect(StatInsight.pointMark("str", hunter, "phys", true)).toBe("weak")
		T.expect(StatInsight.pointMark("dex", hunter, "phys", true)).toBe("main")
		-- VIT is never wasted
		T.expect(StatInsight.pointMark("vit", {}, "magic", false)).toBeNil()
	end)

	T.it("the reserved points' effect lists the attack in % and skips what does not move", function()
		local class = Classes.get("Warrior") :: any
		local weapon = { dmg = 40, mdmg = 0, speed = 1, ranged = false }
		local before = StatCalc.compute({ level = 34, stats = class.startStats, weapon = weapon }).values
		local stats = table.clone(class.startStats)
		stats.str += 4
		stats.vit += 1
		local after = StatCalc.compute({ level = 34, stats = stats, weapon = weapon }).values
		local changes = StatInsight.pendingEffects(before, after, "phys", "energy")
		T.expect(changes[1].id).toBe("physAtk")
		T.expect(changes[1].pct).toBeNear((after.physAtk - before.physAtk) / before.physAtk * 100, 1e-9)
		T.expect(changes[2].id).toBe("maxHp")
		for _, change in changes do
			T.expect(change.id ~= "maxEnergy" and change.id ~= "critChance").toBe(true)
		end
		T.expect(#StatInsight.pendingEffects(before, after, "phys", "energy", 2)).toBe(2)
		T.expect(#StatInsight.pendingEffects(before, before, "phys", "energy")).toBe(0)
	end)
end)

T.describe("Numbers of the card", function()
	T.it("a whole number keeps its thousands apart", function()
		T.expect(StatInsight.whole(2870)).toBe("2\u{00A0}870")
		T.expect(StatInsight.whole(1234567)).toBe("1\u{00A0}234\u{00A0}567")
		T.expect(StatInsight.whole(156)).toBe("156")
		T.expect(StatInsight.whole(0)).toBe("0")
	end)
end)

T.describe("Stat reset under the (i) (P4)", function()
	T.it("is the Scroll of Oblivion's gold price at the level", function()
		local shop = require("../src/shared/Data/Shops").get("teacher") :: any
		local per = 0
		for _, entry in shop.entries do
			if entry.item == "scroll_oblivion" then
				per = entry.pricePerLevel
			end
		end
		T.expect(per > 0).toBe(true)
		T.expect(StatInsight.resetPrice(34)).toBe(per * 34)
	end)
end)
