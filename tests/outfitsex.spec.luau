--!strict
-- Outfits for a man and a woman (2026-12-25): Data/Cosmetics `body` and `pair`, what fits whom
-- (Logic/CharacterLook.fitOf, allowed), owning a pair, the outfit worn per class and sex, the saved sets and the shelf.
-- Both states of Config.SexSwitch: off (nothing is filtered) and on.

local AccountSchema = require("../src/shared/Logic/AccountSchema")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local Classes = require("../src/shared/Data/Classes")
local CosmeticRules = require("../src/shared/Logic/CosmeticRules")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local OutfitsB = require("../src/shared/Data/OutfitsB")
local Premium = require("../src/shared/Logic/Premium")
local T = require("./Test")
local WardrobeShelf = require("../src/shared/Logic/WardrobeShelf")

local COUNT, GOWN = "outfit_lc_tailcoat_count", "outfit_lc_rose_starry"
local WOMAN, MAN = { sex = "f" }, { face = "face_1" }

local function def(id: string): Cosmetics.Def
	return assert(Cosmetics.get(id), id)
end

T.describe("Outfits for a man and a woman", function()
	T.it("the marked outfits; pairs point at each other and are for sale", function()
		local bodies: { [string]: string } = {}
		for _, d in Cosmetics.list do
			if d.body then
				bodies[d.id] = d.body
			end
			if d.pair then
				local other = def(d.pair)
				T.expect({ d.id, other.pair, d.kind, d.class == other.class }).toEqual({ d.id, d.id, "outfit", true })
				T.expect({ d.id, d.body ~= nil, d.body ~= other.body }).toEqual({ d.id, true, true })
				T.expect({ d.id, d.price == other.price, d.price > 0, d.obtain == nil })
					.toEqual({ d.id, true, true, true })
			end
		end
		T.expect(bodies).toEqual({
			outfit_b_zelazny_lord = "m",
			outfit_b_najemnik_polnocy = "m",
			outfit_b_mieszczanin = "m",
			outfit_b_szlachcic = "m",
			outfit_lc_tailcoat_count = "m",
			outfit_lc_nightlord_black = "m",
			outfit_lc_rose_starry = "f",
			outfit_b_zelazna_pani = "f",
			outfit_b_tarczowniczka = "f",
			outfit_b_wiedzma_ksiezyca = "f",
			outfit_b_strazniczka_plomienia = "f",
			outfit_b_lowczyni_jelenia = "f",
			outfit_b_mieszczka = "f",
			outfit_b_dama_dworu = "f",
			outfit_b_pani_nocy = "f",
		})
		T.expect(def(COUNT).pair).toBe(GOWN)
	end)

	T.it("every outfit for sale has a body B model (the 64 old ones are gone)", function()
		local keepers = {
			"outfit_warrior_bannerlord",
			"outfit_cleric_inquisitor",
			"outfit_cleric_dawnguard",
			"outfit_hunter_wolfpelt",
			"outfit_mage_warlock",
			"outfit_mage_autumn",
			"outfit_lc_wizard_star",
			"outfit_lc_shade_night",
			"outfit_lc_nightlord_black",
			"outfit_lc_wanderer_indigo",
			COUNT,
			GOWN,
		}
		local sold = 0
		for _, d in Cosmetics.list do
			if d.kind == "outfit" and d.price > 0 and d.obtain == nil and d.free ~= true then
				sold += 1
				-- 2026-12-26: nothing of the old block body is sold any more
				T.expect({ d.id, d.outfit ~= nil and d.outfit.bodyB ~= nil }).toEqual({ d.id, true })
			end
			if string.sub(d.id, 1, 9) == "outfit_b_" then
				table.insert(keepers, d.id)
			end
		end
		T.expect(sold).toBe(#keepers)
		T.expect(#keepers).toBe(40)
		for _, id in keepers do
			local look = (def(id).outfit :: any).bodyB
			T.expect({ id, OutfitsB.outfits[look] ~= nil }).toEqual({ id, true })
		end
	end)

	T.it("the sex of a look; no sex to fit while the switch is off", function()
		T.expect(CharacterLook.sexOf(nil)).toBe("m")
		T.expect(CharacterLook.sexOf(MAN)).toBe("m")
		T.expect(CharacterLook.sexOf({ sex = "x" })).toBe("m")
		T.expect(CharacterLook.sexOf(WOMAN)).toBe("f")
		T.expect(CharacterLook.fitOf(WOMAN, false)).toBeNil()
		T.expect(CharacterLook.fitOf(MAN, true)).toBe("m")
		T.expect(CharacterLook.fitOf(WOMAN, true)).toBe("f")
	end)

	T.it("allowed: without a sex as before, with one only what is cut for it", function()
		for _, classId in Classes.order do
			T.expect(CharacterLook.allowed(def(GOWN), classId)).toBe(true)
			T.expect(CharacterLook.allowed(def(GOWN), classId, "m")).toBe(false)
			T.expect(CharacterLook.allowed(def(GOWN), classId, "f")).toBe(true)
			T.expect(CharacterLook.allowed(def(COUNT), classId, "f")).toBe(false)
			T.expect(CharacterLook.allowed(def("outfit_lc_wanderer_indigo"), classId, "f")).toBe(true)
		end
		T.expect(CharacterLook.allowed(def("outfit_b_zelazny_lord"), "Mage", "m")).toBe(false)
		local function wears(outfitId: string?, look: any, sex: Cosmetics.Sex?): string?
			return CharacterLook.resolve({
				classId = "Mage",
				look = look,
				outfitId = outfitId,
				sex = sex,
				robloxAvatar = false,
			}).bodyB
		end
		T.expect(wears(GOWN, nil, "f")).toBe("gwiezdna_suknia")
		T.expect(wears(GOWN, nil, "m")).toBe(wears(nil, nil))
	end)

	T.it("owning one of a pair is owning both; the second is not sold", function()
		for id, other in { [COUNT] = GOWN, [GOWN] = COUNT } do
			local owned = { [id] = true }
			T.expect(CosmeticRules.ownsIn(def(other), owned)).toBe(true)
			T.expect(CosmeticRules.owns(def(other), { cosmetics = { owned = owned } })).toBe(true)
			T.expect({ Premium.canBuyCosmetic(other, owned, 1e6) }).toEqual({ false, "premium.error.owned" })
			T.expect({ Premium.canEquip("outfit", other, owned, "Mage", def(other).body) }).toEqual({ true, nil })
			T.expect((Premium.canBuyCosmetic(other, {}, 1e6))).toBe(true)
		end
		T.expect(CosmeticRules.ownsIn(def(GOWN), nil)).toBe(false)
		T.expect(CosmeticRules.ownsIn(def("outfit_lc_nightlord_black"), { [COUNT] = true })).toBe(false)
	end)

	T.it("the server refuses an outfit of the other sex, only with the switch on", function()
		local owned = { [GOWN] = true, outfit_b_szlachcic = true }
		T.expect({ Premium.canEquip("outfit", GOWN, owned, "Mage", "m") })
			.toEqual({ false, "wardrobe.error.otherBody" })
		T.expect({ Premium.canEquip("outfit", "outfit_b_szlachcic", owned, "Mage", "f") })
			.toEqual({ false, "wardrobe.error.otherBody" })
		T.expect({ Premium.canEquip("outfit", GOWN, owned, "Mage", CharacterLook.fitOf(MAN, false)) })
			.toEqual({ true, nil })
	end)

	T.it("worn per class and sex: the man's branch is the old one", function()
		local account = {
			cosmetics = {
				owned = { [COUNT] = true, outfit_lc_wanderer_indigo = true },
				classOutfits = { Mage = COUNT, Hunter = "outfit_lc_wanderer_indigo" },
				classOutfitsF = { Mage = GOWN },
			},
		}
		T.expect(CharacterLook.outfitOf(account, "Mage")).toBe(COUNT)
		T.expect(CharacterLook.outfitOf(account, "Mage", "m")).toBe(COUNT)
		T.expect(CharacterLook.outfitOf(account, "Mage", "f")).toBe(GOWN)
		T.expect(CharacterLook.outfitOf(account, "Hunter", "f")).toBeNil()
		-- a gown worn before the switch is not worn by a man after it
		account.cosmetics.classOutfits.Mage = GOWN
		T.expect(CharacterLook.outfitOf(account, "Mage")).toBe(GOWN)
		T.expect(CharacterLook.outfitOf(account, "Mage", "m")).toBeNil()
	end)

	T.it("an old save loads unchanged and gets the empty branch of the woman", function()
		local data: any = {
			schema = AccountSchema.CURRENT,
			characters = {},
			cosmetics = {
				owned = { [COUNT] = true },
				equipped = { aura = "aura_gold" },
				classOutfits = { Mage = COUNT },
				mountSkins = {},
			},
		}
		T.expect(AccountSchema.migrate(data)).toEqual({})
		T.expect(data.cosmetics).toEqual({
			owned = { [COUNT] = true },
			equipped = { aura = "aura_gold" },
			classOutfits = { Mage = COUNT },
			classOutfitsF = {},
			mountSkins = {},
		})
	end)

	T.it("a saved set takes the worn outfit of the sex and never puts on the other one's", function()
		local cosmetics = { equipped = {}, classOutfits = { Mage = COUNT }, classOutfitsF = { Mage = GOWN } }
		local his = Premium.snapshotOutfit(cosmetics, {}, "Mage", "m")
		local hers = Premium.snapshotOutfit(cosmetics, {}, "Mage", "f")
		T.expect({ his.equipped.outfit, hers.equipped.outfit }).toEqual({ COUNT, GOWN })
		local owned = { [COUNT] = true }
		local function outfit(set: any, sex: Cosmetics.Sex?): string?
			local _, _, id = Premium.applySet(set, "Mage", owned, {}, sex)
			return id
		end
		T.expect(outfit(his, "m")).toBe(COUNT)
		T.expect(outfit(his, "f")).toBeNil()
		T.expect(outfit(hers, "f")).toBe(GOWN)
		T.expect(outfit(hers, "m")).toBeNil()
		T.expect(outfit(hers)).toBe(GOWN)
	end)

	T.it("the shelf: grey when owned without a pair, hidden otherwise, nothing with the switch off", function()
		T.expect(WardrobeShelf.body("f", nil, false, nil)).toBe("fits")
		T.expect(WardrobeShelf.body(nil, "f", false, nil)).toBe("fits")
		T.expect(WardrobeShelf.body("f", "f", false, COUNT)).toBe("fits")
		T.expect(WardrobeShelf.body("m", "f", true, nil)).toBe("other")
		T.expect(WardrobeShelf.body("m", "f", false, nil)).toBe("hidden")
		T.expect(WardrobeShelf.body("m", "f", true, GOWN)).toBe("hidden")
	end)
end)

return nil
