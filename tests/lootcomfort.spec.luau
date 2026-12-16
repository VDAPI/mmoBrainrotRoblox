--!strict
local Dismantle = require("../src/shared/Logic/Dismantle")
local ItemRoll = require("../src/shared/Logic/ItemRoll")
local Bonuses = require("../src/shared/Data/Bonuses")
local ItemScore = require("../src/shared/Logic/ItemScore")
local ItemTraits = require("../src/shared/Data/ItemTraits")
local ItemWeights = require("../src/shared/Data/ItemWeights")
local Items = require("../src/shared/Data/Items")
local LootFilter = require("../src/shared/Logic/LootFilter")
local Rarities = require("../src/shared/Data/Rarities")
local Rng = require("../src/shared/Logic/Rng")
local Trade = require("../src/shared/Logic/Trade")
local T = require("./Test")

local function item(id: string, ilvl: number, rarity: number?): any
	return ItemRoll.rollItem(id, ilvl, rarity or 1, Rng.new(ilvl * 7 + (rarity or 1)), `u{id}{ilvl}`)
end

T.describe("ItemScore", function()
	T.it("a higher level weapon of the class is better for every class", function()
		for classId, weapon in { Warrior = "sword1h_1", Hunter = "bow_1", Mage = "wand_1", Cleric = "mace1h_1" } do
			local low, high = item(weapon, 2), item(weapon, 6)
			T.expect(ItemScore.score(high, classId) > ItemScore.score(low, classId)).toBe(true)
			T.expect(ItemScore.isUpgrade(high, low, classId, 10)).toBe(true)
			T.expect(ItemScore.isUpgrade(low, high, classId, 10)).toBe(false)
		end
	end)

	T.it("better armour beats worse armour, any class that can wear it", function()
		local low, high = item("armor_heavy_1", 1), item("armor_heavy_1", 5)
		T.expect(ItemScore.isUpgrade(high, low, "Warrior", 10)).toBe(true)
		T.expect(ItemScore.isUpgrade(high, low, "Cleric", 10)).toBe(true)
	end)

	T.it("never suggests items of another class or above the level", function()
		T.expect(ItemScore.isUpgrade(item("bow_1", 3), nil, "Warrior", 10)).toBe(false)
		T.expect(ItemScore.isUpgrade(item("sword1h_10", 12), nil, "Warrior", 10)).toBe(false)
		T.expect(ItemScore.isUpgrade(item("sword1h_10", 10), nil, "Warrior", 10)).toBe(true)
	end)

	local function made(defId: string, bonuses: { any }): any
		return {
			uid = "m" .. defId,
			id = defId,
			rarity = Rarities.HEROIC,
			ilvl = 30,
			bonuses = bonuses,
			up = 0,
			bound = false,
			n = 1,
			rv = Rarities.RV,
		}
	end

	T.it("S67: a family line is worth half an attack line for every class", function()
		local cases = {
			{ "Warrior", "sword1h_30", "physAtk" },
			{ "Hunter", "bow_30", "physAtk" },
			{ "Mage", "wand_30", "magAtk" },
			{ "Cleric", "mace1h_30", "magAtk" },
		}
		for _, case in cases do
			local classId, defId, attack = case[1], case[2], case[3]
			local bare = ItemScore.score(made(defId, {}), classId)
			local family = ItemScore.score(made(defId, { { stat = "vs_undead", v = 4 } }), classId)
			local atk = ItemScore.score(made(defId, { { stat = attack, v = 4 } }), classId)
			T.expect({ classId, bare < family, family < atk }).toEqual({ classId, true, true })
			T.expect(family - bare).toBeNear((atk - bare) / 2, 1e-9)
		end
	end)

	T.it("S67: path weights change the axes; an unknown path changes nothing", function()
		local hp = made("helmet_heavy_30", { { stat = "hpPct", v = 4 } })
		local crit = made("helmet_heavy_30", { { stat = "critChance", v = 4 } })
		T.expect(ItemScore.score(hp, "Warrior") < ItemScore.score(crit, "Warrior")).toBe(true)
		local tank = { classId = "Warrior", weights = { axes = { surv = 2 } } }
		T.expect(ItemScore.score(hp, tank) > ItemScore.score(crit, tank)).toBe(true)
		T.expect(ItemScore.score(hp, { classId = "Warrior", pathId = "nope" })).toBe(ItemScore.score(hp, "Warrior"))
		local b = ItemScore.breakdown(crit, "Warrior")
		T.expect(b.dmg + b.surv + b.support + b.util).toBeNear(b.total, 1e-9)
	end)

	T.it("S138: contextFor = the leading direction and the weapon's pool; another pool's effect counts half", function()
		local PathData = require("../src/shared/Data/Paths")
		local guardian = PathData.get("guardian") :: any
		local nodes: { [string]: number } = {}
		local have = 0
		for _, row in guardian.rows do
			for _, node in row.nodes do
				if have < PathData.MAIN_MIN_POINTS then
					nodes[node.id] = node.maxRank
					have += node.maxRank
				end
				if row.choice then
					break
				end
			end
		end
		local hero = {
			class = "Warrior",
			level = 50,
			path = { nodes = nodes, bp = {} },
			equipment = { weapon = made("sword1h_30", {}) },
		}
		local ctx = ItemScore.contextFor(hero)
		T.expect({ ctx.classId, ctx.level, ctx.pathId, ctx.poolId }).toEqual({ "Warrior", 50, "guardian", "onehand" })
		local thin = table.clone(hero)
		thin.path = { nodes = {}, bp = {} }
		T.expect(ItemScore.contextFor(thin).pathId).toBeNil()
		T.expect(ItemScore.contextFor(nil)).toEqual({ classId = "" })
		-- a Legendary with one effect of each Warrior pool: the other pool's counts OTHER_POOL
		local own = made("sword1h_30", {})
		own.fx = { "mightyStrike_bloodthirst" } -- onehand
		local other = made("sword1h_30", {})
		other.fx = { "cleave_wide" } -- twohand
		local bare = ItemScore.score(made("sword1h_30", {}), ctx)
		local ownGain = ItemScore.score(own, ctx) - bare
		local otherGain = ItemScore.score(other, ctx) - bare
		local function points(id: string): number
			return ItemScore.effectPoints(require("../src/shared/Logic/ItemEffects").resolve(id) :: any)
		end
		T.expect(ownGain > 0).toBe(true)
		T.expect(otherGain / points("cleave_wide"))
			.toBeNear(ItemWeights.OTHER_POOL * ownGain / points("mightyStrike_bloodthirst"), 1e-9)
		-- without a pool (the balance model) every effect counts in full
		local plain = { classId = "Warrior", level = 50, pathId = ctx.pathId }
		T.expect(ItemScore.score(other, plain) - ItemScore.score(made("sword1h_30", {}), plain))
			.toBeNear(otherGain / ItemWeights.OTHER_POOL, 1e-9)
	end)

	T.it("S67: every line and trait has a weight", function()
		local function classHas(key: string): boolean
			for _, byClass in ItemWeights.class do
				if byClass[key] then
					return true
				end
			end
			return false
		end
		for id, def in Bonuses.byId do
			if not def.replacedBy then
				local ok
				if def.hook then
					local prefixed = false
					for prefix in ItemWeights.prefixHooks do
						if string.sub(def.hook, 1, #prefix) == prefix then
							prefixed = true
						end
					end
					ok = ItemWeights.hooks[def.hook] ~= nil or classHas(def.hook) or prefixed
				else
					local stat = def.stat :: string
					ok = ItemWeights.common[stat] ~= nil or classHas(stat)
				end
				T.expect({ id, ok }).toEqual({ id, true })
			end
		end
		for _, def in ItemTraits.list do
			T.expect({ def.id, ItemWeights.traits[def.id] ~= nil }).toEqual({ def.id, true })
		end
		T.expect(#ItemScore.validateWeights({ axes = { foo = 1 } })).toBe(1)
	end)

	T.it("a mage values magic damage, a warrior physical", function()
		local wand, sword = item("wand_10", 10), item("sword1h_10", 10)
		T.expect(ItemScore.score(wand, "Mage") > ItemScore.score(sword, "Mage")).toBe(true)
		T.expect(ItemScore.score(sword, "Warrior") > ItemScore.score(wand, "Warrior")).toBe(true)
	end)
end)

T.describe("ItemScore percentDelta (S68)", function()
	local function bare(defId: string, rarity: number, up: number, bonuses: { any }?): any
		local item = ItemRoll.rollItem(defId, 30, rarity, Rng.new(1), `b{defId}{up}`)
		item.bonuses = bonuses or {}
		item.up = up
		return item
	end

	T.it("a weapon alone is its relative DPS", function()
		local new, old = bare("sword1h_35", Rarities.COMMON, 0), bare("sword1h_30", Rarities.COMMON, 0)
		new.ilvl, old.ilvl = 35, 30
		local delta = ItemScore.percentDelta(new, { old }, "Warrior") :: ItemScore.Delta
		local expected = (ItemScore.weaponDps(new, "Warrior") / ItemScore.weaponDps(old, "Warrior") - 1) * 100
		T.expect(math.abs(delta.dmg - expected) <= 0.1).toBe(true)
		T.expect(delta.surv).toBe(0)
	end)

	T.it("the trait counts once", function()
		local new, old = bare("sword1h_30", Rarities.COMMON, 5), bare("sword1h_30", Rarities.COMMON, 0)
		local delta = ItemScore.percentDelta(new, { old }, "Warrior") :: ItemScore.Delta
		local weaponPart = (ItemScore.weaponDps(new, "Warrior") / ItemScore.weaponDps(old, "Warrior") - 1) * 100
		local traitPart = ItemWeights.traits.swordplay.pct
			* (ItemRoll.traitPower(Rarities.COMMON, 5) - ItemRoll.traitPower(Rarities.COMMON, 0))
		T.expect(math.abs(delta.dmg - weaponPart - traitPart) <= 0.1).toBe(true)
	end)

	T.it("a % line counts its value on its axis", function()
		local new = bare("helmet_heavy_30", Rarities.COMMON, 0, { { stat = "hpPct", v = 4 } })
		local old = bare("helmet_heavy_30", Rarities.COMMON, 0)
		local delta = ItemScore.percentDelta(new, { old }, "Warrior") :: ItemScore.Delta
		T.expect(delta.surv).toBeNear(4, 0.1)
	end)

	T.it("a two-hander also replaces the shield; an empty slot has no delta", function()
		local great = bare("sword2h_30", Rarities.COMMON, 0)
		local pair = { bare("sword1h_30", Rarities.COMMON, 0), bare("shield_30", Rarities.COMMON, 0) }
		local delta = ItemScore.percentDelta(great, pair, "Warrior") :: ItemScore.Delta
		T.expect(delta.surv < 0).toBe(true)
		T.expect(ItemScore.percentDelta(great, {}, "Warrior")).toBeNil()
	end)

	T.it("replaced picks the weaker ring and waits for a free ring slot", function()
		local def = Items.get("ring_30") :: Items.ItemDef
		local weak = bare("ring_30", Rarities.COMMON, 0)
		local strong = bare("ring_30", Rarities.LEGENDARY, 9, { { stat = "critChance", v = 5 } })
		strong.uid = "strong"
		local ctx = { classId = "Warrior" }
		T.expect(ItemScore.score(weak, ctx) < ItemScore.score(strong, ctx)).toBe(true)
		T.expect(ItemScore.replaced(def, { ring1 = strong, ring2 = weak }, ctx)).toBe(weak)
		T.expect(ItemScore.replaced(def, { ring1 = strong }, ctx)).toBeNil()
	end)
end)

T.describe("LootFilter", function()
	T.it("hides weak equipment only, never materials or legendaries", function()
		T.expect(LootFilter.decide("equipment", Rarities.COMMON, Rarities.HEROIC, nil, false)).toBe("hide")
		T.expect(LootFilter.decide("equipment", Rarities.UNIQUE, Rarities.HEROIC, nil, false)).toBe("hide")
		T.expect(LootFilter.decide("equipment", Rarities.HEROIC, Rarities.HEROIC, nil, false)).toBe("show")
		T.expect(LootFilter.decide("material", Rarities.COMMON, Rarities.HEROIC, nil, false)).toBe("show")
		T.expect(LootFilter.decide("equipment", Rarities.LEGENDARY, 99, nil, false)).toBe("show")
		T.expect(LootFilter.decide("equipment", Rarities.MYTHIC, 99, nil, false)).toBe("show")
		T.expect(LootFilter.decide("equipment", Rarities.COMMON, 0, nil, false)).toBe("show")
	end)

	T.it("auto-loot picks up from the chosen rarity and everything else", function()
		T.expect(LootFilter.decide("equipment", Rarities.COMMON, nil, Rarities.HEROIC, true)).toBe("show")
		T.expect(LootFilter.decide("equipment", Rarities.LEGENDARY, nil, Rarities.HEROIC, true)).toBe("pickup")
		T.expect(LootFilter.decide("material", Rarities.COMMON, nil, Rarities.HEROIC, true)).toBe("pickup")
		T.expect(LootFilter.decide("equipment", Rarities.COMMON, nil, 0, true)).toBe("pickup")
	end)

	T.it("hiding wins over auto-loot (audit przedmioty-lup)", function()
		T.expect(LootFilter.decide("equipment", Rarities.COMMON, Rarities.HEROIC, 0, true)).toBe("hide")
		T.expect(LootFilter.decide("material", Rarities.COMMON, Rarities.HEROIC, 0, true)).toBe("pickup")
	end)
end)

T.describe("Item lock", function()
	T.it("a locked item cannot be dismantled or traded", function()
		local sword = item("sword1h_1", 3, 2)
		T.expect(Dismantle.canDismantle(sword)).toBe(true)
		T.expect((Trade.canOffer(sword))).toBe(true)
		sword.locked = true
		T.expect(Dismantle.canDismantle(sword)).toBe(false)
		local ok, why = Trade.canOffer(sword)
		T.expect(ok).toBe(false)
		T.expect(why).toBe("item.error.locked")
	end)
end)

return nil
