--!strict
-- Owner 2026-12-09: every pet gives two small bonuses (Data/PetBonuses); hairstyles are never sold and a hair-only
-- change at the barber is free (Logic/CharacterLook.hairOnly / changeCost).
-- Owner 2026-12-15 (pets variant A, docs/zespol/pety/R02/LICZBY.md): pet levels 1-30 (Data/PetLevels, Logic/PetProgress),
-- the bonuses grow by level from the pair, daily PD limits, treats, the fighting pet's share of the player's DPS.

local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local Config = require("../src/shared/Config")
local Balance = require("./Balance")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local Items = require("../src/shared/Data/Items")
local PetCombat = require("../src/shared/Data/PetCombat")
local PetLevels = require("../src/shared/Data/PetLevels")
local PetProgress = require("../src/shared/Logic/PetProgress")
local PetTreats = require("../src/shared/Data/PetTreats")
local Shops = require("../src/shared/Data/Shops")
local AchData = require("../src/shared/Data/Achievements")
local PetBonuses = require("../src/shared/Data/PetBonuses")
local Stats = require("../src/shared/Data/Stats")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

T.describe("Pet bonuses (owner 2026-12-09)", function()
	T.it("every pet has exactly two small bonuses of different stats, each pet its own pair", function()
		local pairs: { [string]: string } = {}
		for _, def in Cosmetics.list do
			if def.kind ~= "pet" then
				continue
			end
			local list = PetBonuses.get(def.id)
			T.expect({ def.id, #list }).toEqual({ def.id, 2 })
			T.expect(list[1].stat ~= list[2].stat).toBe(true)
			for _, b in list do
				local limit = PetBonuses.LIMITS[b.stat]
				T.expect({ def.id, b.stat, limit ~= nil }).toEqual({ def.id, b.stat, true })
				T.expect(b.value > 0 and b.value <= (limit or 0)).toBe(true)
				local known = false
				for _, stat in Stats.list do
					if stat.id == b.stat then
						known = true
					end
				end
				T.expect({ b.stat, known }).toEqual({ b.stat, true })
			end
			local a, b = list[1].stat, list[2].stat
			local key = if a < b then `{a}+{b}` else `{b}+{a}`
			T.expect({ key, pairs[key] }).toEqual({ key, nil })
			pairs[key] = def.id
		end
		for id in PetBonuses.byPet do
			local def = Cosmetics.get(id)
			T.expect({ id, def ~= nil and def.kind == "pet" }).toEqual({ id, true })
		end
	end)

	T.it("flat sums the pair and nothing for no pet", function()
		T.expect(PetBonuses.flat(nil)).toBe(nil)
		T.expect(PetBonuses.flat("pet_fox")).toEqual({ goldBonus = 3, dropBonus = 1 })
		T.expect(#PetBonuses.get("nope")).toBe(0)
	end)

	T.it("names its source in both languages", function()
		T.expect(pl["source.pet"] ~= nil and en["source.pet"] ~= nil).toBe(true)
	end)
end)

T.describe("Pet levels (owner 2026-12-15, variant A)", function()
	T.it("the PD curve: 30 + 6n, 3480 to level 30, skills at 10 (540) and 20 (1710)", function()
		T.expect(PetLevels.MAX_LEVEL).toBe(30)
		T.expect(PetProgress.totalTo(30)).toBe(3480)
		T.expect(PetProgress.totalTo(PetCombat.SKILL1.level)).toBe(540)
		T.expect(PetProgress.totalTo(PetCombat.SKILL2.level)).toBe(1710)
		T.expect(PetProgress.toNext(1)).toBe(36)
		T.expect(PetProgress.toNext(30)).toBe(0)
	end)

	T.it("PD carry over levels and stop at the top", function()
		local e, gained = PetProgress.addExp({ lv = 1, xp = 30 }, 50)
		T.expect({ e.lv, e.xp, gained }).toEqual({ 3, 2, 2 }) -- 80 PD: 36 to Lv 2, 42 to Lv 3
		local top, n = PetProgress.addExp({ lv = 1, xp = 0 }, 99999)
		T.expect({ top.lv, top.xp, n }).toEqual({ 30, 0, 29 })
		T.expect(PetProgress.entry(nil, "pet_fox")).toEqual({ lv = 1, xp = 0 })
		T.expect(PetProgress.entry({ pet_fox = { lv = 99, xp = 5 } }, "pet_fox")).toEqual({ lv = 30, xp = 0 })
	end)

	T.it("level 1 is the old pair, level 30 the category's top, never above the limits", function()
		for _, def in Cosmetics.list do
			if def.kind ~= "pet" then
				continue
			end
			T.expect({ def.id, PetLevels.categoryOf(def.id) ~= nil }).toEqual({ def.id, true })
			T.expect({ def.id, PetBonuses.flatAt(def.id, 1) }).toEqual({ def.id, PetBonuses.flat(def.id) })
			local before: { [string]: number } = {}
			for lv = 1, PetLevels.MAX_LEVEL do
				for _, b in PetBonuses.atLevel(def.id, lv) do
					-- nothing ever goes down with a level
					T.expect({ def.id, b.stat, lv, b.value >= (before[b.stat] or 0) })
						.toEqual({ def.id, b.stat, lv, true })
					T.expect({ def.id, b.stat, b.value <= (PetBonuses.LIMITS[b.stat] or 0) })
						.toEqual({ def.id, b.stat, true })
					before[b.stat] = b.value
				end
			end
			for stat, span in PetLevels.GROWTH[def.id] or {} do
				T.expect({ def.id, stat, before[stat] or 0 }).toEqual({ def.id, stat, span[2] })
			end
		end
		-- R02 example: the hound at 12 = speed 5.0, quest items 9.5, gold 2
		T.expect(PetBonuses.flatAt("pet_hound", 12)).toEqual({ moveSpeed = 5, questDrop = 9.5, goldBonus = 2 })
	end)

	T.it("the best of every category at level 30 is a pet you can get for free", function()
		local free: { [string]: boolean } = { pet_hound = true, pet_s1_snowfox = true }
		for petId in PetLevels.FREE do
			free[petId] = true
		end
		local MAIN: { [string]: string } =
			{ treasure = "goldBonus", hunt = "expBonus", travel = "moveSpeed", guard = "potionDiscount" }
		local best: { [string]: { id: string, v: number } } = {}
		for id, category in PetLevels.CATEGORY do
			local v = (PetBonuses.flatAt(id, 30) or {})[MAIN[category]] or 0
			local b = best[category]
			if not b or v > b.v then
				best[category] = { id = id, v = v }
			end
		end
		for category, b in best do
			T.expect({ category, b.id, free[b.id] == true }).toEqual({ category, b.id, true })
		end
		-- the free ways name real achievements, and those are no cosmetic rewards (the pets stay for sale)
		for petId, achId in PetLevels.FREE do
			local def = AchData.get(achId)
			T.expect({ petId, def ~= nil, def and def.reward and def.reward.cosmetic }).toEqual({ petId, true, nil })
		end
	end)

	T.it("daily limits: 400 PD from fights, 400 from feeding, 2 rusks, a new day starts at zero", function()
		local day = PetProgress.today(nil, 86400 * 100)
		T.expect(day.day).toBe(100)
		local got, after = PetProgress.takeFight(day, 350)
		T.expect(got).toBe(350)
		got, after = PetProgress.takeFight(after, 80)
		T.expect({ got, after.fight }).toEqual({ 50, 400 })
		T.expect((PetProgress.takeFight(after, 1))).toBe(0)
		local d = PetProgress.today(nil, 86400 * 100)
		local exp, d1, err = PetProgress.feed(d, "pet_treat_rusk", 5)
		T.expect({ exp, err }).toEqual({ 30, nil })
		local _, d2 = PetProgress.feed(d1, "pet_treat_rusk", 5)
		local _, _, err3 = PetProgress.feed(d2, "pet_treat_rusk", 5)
		T.expect(err3).toBe("pet.error.rusk")
		local _, d4, err4 = PetProgress.feed(d2, "pet_treat_honey", 5)
		T.expect({ err4, d4.feed }).toEqual({ nil, 180 })
		local _, _, err5 = PetProgress.feed(d4, "pet_treat_bone", 5)
		T.expect(err5).toBe("pet.error.fed")
		T.expect((select(3, PetProgress.feed(d, "pet_treat_bone", 30)))).toBe("pet.error.max")
		-- the next UTC day
		T.expect(PetProgress.today(d4, 86400 * 101).feed).toBe(0)
	end)

	T.it("PD per kill: 1 within 10 levels, Elites 5 / 10, bosses 30, Auto Hunt x0.5", function()
		T.expect(PetProgress.killExp("normal", 30, 20, false)).toBe(1)
		T.expect(PetProgress.killExp("normal", 31, 20, false)).toBe(0)
		T.expect(PetProgress.killExp("elite", 1, 50, false)).toBe(5)
		T.expect(PetProgress.killExp("elite2", 50, 50, false)).toBe(10)
		T.expect(PetProgress.killExp("boss", 50, 50, false)).toBe(30)
		T.expect(PetProgress.killExp("normal", 20, 20, true)).toBe(0.5)
	end)

	T.it("treats are items (only the rusk trades and sells), the Trainer sells the rusk 2 a day", function()
		for _, treat in PetTreats.list do
			local def = Items.get(treat.id)
			T.expect({ treat.id, def ~= nil and def.use ~= nil and def.use.kind }).toEqual({ treat.id, "petTreat" })
			local bound = def ~= nil and def.bind == "pickup"
			T.expect({ treat.id, bound }).toEqual({ treat.id, not treat.tradable })
		end
		local shop = Shops.get("trainer")
		T.expect(shop ~= nil and #shop.entries).toBe(1)
		local entry = (shop :: any).entries[1]
		T.expect({ entry.item, entry.perDay }).toEqual({ PetTreats.RUSK, PetLevels.DAILY.feedRusk })
	end)

	T.it("the fighting pet: R02 numbers and 8-12 % of the player's DPS at pet level 30", function()
		-- the HPref of the R02 table and the basic attack of a level 1 / 30 pet (Warrior)
		T.expect(math.floor(PetProgress.hpRef(20) + 0.5)).toBe(1458)
		T.expect({ PetProgress.basicDamage(20, 1, "Warrior"), PetProgress.basicDamage(20, 30, "Warrior") }).toEqual({
			20,
			29,
		})
		T.expect({ PetProgress.basicDamage(100, 1, "Warrior"), PetProgress.basicDamage(100, 30, "Warrior") }).toEqual({
			351,
			501,
		})
		T.expect(PetProgress.skillDamage(50, "Warrior")).toBe(216)
		T.expect({ PetProgress.hp(50, 1), PetProgress.hp(50, 30) }).toEqual({ 1798, 2877 })
		for _, classId in { "Warrior", "Hunter", "Mage", "Cleric" } do
			for _, level in { 20, 50, 100 } do
				local player = Balance.player(classId, level)
				local dps = Balance.dps(player, Balance.monster(Balance.GENERIC, level))
				local share = PetProgress.dps(level, 30, classId) / dps
				T.expect({ classId, level, share >= 0.075 and share <= 0.125 }).toEqual({ classId, level, true })
				local low = PetProgress.dps(level, 1, classId) / dps
				T.expect({ classId, level, low >= 0.04 and low <= 0.07 }).toEqual({ classId, level, true })
			end
		end
		T.expect(PetProgress.targetMul(true)).toBe(PetCombat.BOSS_MUL)
		T.expect(PetCombat.PVP).toBe(false)
	end)
end)

T.describe("Hair at the barber (owner 2026-12-09)", function()
	T.it("no hairstyle is sold", function()
		for _, field in ClassLooks.FIELDS do
			if field.key == "hair" then
				for _, choice in field.list do
					T.expect({ choice.id, (choice :: any).cosmetic }).toEqual({ choice.id, nil })
				end
			end
		end
		for _, def in Cosmetics.list do
			if def.kind == "look" and def.unlock then
				T.expect({ def.id, def.unlock.field ~= "hair" }).toEqual({ def.id, true })
			end
		end
	end)

	T.it("a hair-only change is free at the barber and keeps the free change", function()
		local look = CharacterLook.normalize({ face = "face_calm", skin = "skin_4", hair = "hair_short" }) :: any
		local hair = table.clone(look)
		hair.hair = "hair_bun"
		hair.hairColor = "hc_red"
		local face = table.clone(hair)
		face.face = "face_sharp"
		local paid = { look = look, lookFree = false, level = 80, gold = 0 }
		T.expect(CharacterLook.hairOnly(paid, hair)).toBe(true)
		T.expect(CharacterLook.hairOnly(paid, face)).toBe(false)
		T.expect(CharacterLook.hairOnly(paid, look)).toBe(false)
		T.expect({ CharacterLook.changeCost(paid, hair) }).toEqual({ 0, false, true })
		T.expect({ CharacterLook.canChange(paid, hair, true) }).toEqual({ true, nil, 0 })
		T.expect((select(2, CharacterLook.canChange(paid, hair, false)))).toBe("look.error.barber")
		local cost = math.max(Config.LookChange.goldMin, Config.LookChange.goldPerLevel * 80)
		T.expect({ CharacterLook.canChange(paid, face, true) }).toEqual({ false, "look.error.gold", cost })
		-- the free change still works anywhere, and a hair-only change does not use it up
		local fresh = { look = look, lookFree = true, level = 80, gold = 0 }
		T.expect({ CharacterLook.changeCost(fresh, hair) }).toEqual({ 0, false, true })
		T.expect({ CharacterLook.canChange(fresh, hair, false) }).toEqual({ true, nil, 0 })
		T.expect({ CharacterLook.canChange(fresh, face, false) }).toEqual({ true, nil, 0 })
		T.expect(pl["look.cost.barber"] ~= nil and en["look.cost.barber"] ~= nil).toBe(true)
	end)
end)
