--!strict
-- Owner 2026-12-09: every pet gives two small bonuses (Data/PetBonuses); hairstyles are never sold and a hair-only
-- change at the barber is free (Logic/CharacterLook.hairOnly / changeCost).

local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local Config = require("../src/shared/Config")
local Cosmetics = require("../src/shared/Data/Cosmetics")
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
