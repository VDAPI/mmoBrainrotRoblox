--!strict
-- Owner 2026-12-07 (look shop): premium creator choices (Data/ClassLooks `paid`) and their "look" cosmetics
-- (Data/Cosmetics), the lock of a choice (Logic/CharacterLook.locked / unlocked), old saves without the head detail, the
-- arguments of CreateCharacter / SetCharacterLook (CharacterLook.WIRE), the new beards, head details and paints drawn
-- from parts, random looks only from free choices, NPC looks.

local FaceParts = require("../src/shared/Data/FaceParts")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local CosmeticRules = require("../src/shared/Logic/CosmeticRules")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local Definitions = require("../src/shared/Net/Definitions")
local NpcLook = require("../src/shared/Logic/NpcLook")
local NpcLooks = require("../src/shared/Data/NpcLooks")
local Premium = require("../src/shared/Logic/Premium")
local Rng = require("../src/shared/Logic/Rng")
local Test = require("./Test")
local WeeklyOffer = require("../src/shared/Logic/WeeklyOffer")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function bothLanguages(key: string)
	expect(`{key} {type((pl :: any)[key])} {type((en :: any)[key])}`).toBe(`{key} string string`)
end

-- Every premium choice of every field.
local function premiumChoices(): { { field: string, entry: any } }
	local out = {}
	for _, field in CharacterLook.FIELDS do
		for _, entry in field.list do
			if entry.cosmetic ~= nil then
				table.insert(out, { field = field.key, entry = entry })
			end
		end
	end
	return out
end

describe("Look shop: premium choices and their cosmetics (owner 2026-12-07)", function()
	it("every premium choice has its look cosmetic, priced 150-400, pointing back at it", function()
		local list = premiumChoices()
		expect(#list >= 15).toBe(true)
		for _, p in list do
			local def = Cosmetics.get(p.entry.cosmetic)
			expect(`{p.entry.id} {def ~= nil}`).toBe(`{p.entry.id} true`)
			if def then
				local unlock = def.unlock :: any
				expect(`{def.id} {def.kind} {unlock.field} {unlock.choice}`).toBe(
					`{def.id} look {p.field} {p.entry.id}`
				)
				expect(`{def.id} {def.price >= 150 and def.price <= 400}`).toBe(`{def.id} true`)
				expect(def.price).toBe(p.entry.price)
				expect(def.obtain == nil and def.free ~= true).toBe(true)
				bothLanguages(def.nameKey)
			end
		end
		-- and every look cosmetic belongs to a premium choice
		local count = 0
		for _, def in Cosmetics.list do
			if def.kind == "look" then
				count += 1
				local unlock = def.unlock :: any
				local entry = CharacterLook.choiceCosmetic(unlock.field, unlock.choice)
				expect(`{def.id} {entry ~= nil and entry.id == def.id}`).toBe(`{def.id} true`)
			end
		end
		expect(count).toBe(#list)
	end)

	it("the kind is in a wardrobe group, named, sold for shards and some are in the offer of the week", function()
		expect(table.find(Cosmetics.kinds, "look") ~= nil).toBe(true)
		local grouped = false
		for _, group in Cosmetics.groups do
			if table.find(group.kinds, "look") then
				grouped = true
			end
		end
		expect(grouped).toBe(true)
		bothLanguages("wardrobe.kind.look")
		bothLanguages("look.error.locked")
		local def = Cosmetics.get("look_beard_forked") :: Cosmetics.Def
		expect(Premium.canBuyCosmetic(def.id, {}, def.price)).toBe(true)
		local ok, err = Premium.canBuyCosmetic(def.id, { [def.id] = true }, 9999)
		expect(`{ok} {err}`).toBe("false premium.error.owned")
		-- no slot: worn through the look
		expect(table.find(CosmeticRules.SLOT_KINDS, "look" :: any)).toBe(nil)
		local weekly = 0
		for _, id in WeeklyOffer.pool() do
			if (Cosmetics.get(id) :: Cosmetics.Def).kind == "look" then
				weekly += 1
			end
		end
		expect(weekly >= 4).toBe(true)
	end)

	it("every choice of every field has its name; the free ones stay free", function()
		for _, field in CharacterLook.FIELDS do
			bothLanguages(`look.row.{field.key}`)
			for i, entry in field.list do
				if not (field.key == "skin" and i <= CharacterLook.NATURAL_SKINS) then
					bothLanguages(`look.{field.key}.{entry.id}`)
				end
			end
		end
		-- the choices of W10 and the body editor stay free, but the rune and the tribal marks
		for _, id in { "face_calm", "face_sharp", "hair_short", "hair_shaved", "skin_ash", "skin_olive", "beard_long" } do
			for _, field in CharacterLook.FIELDS do
				expect(`{id} {CharacterLook.choiceCosmetic(field.key, id) == nil}`).toBe(`{id} true`)
			end
		end
		expect(#ClassLooks.BEARDS >= 12).toBe(true)
		expect(#ClassLooks.DETAILS >= 7).toBe(true)
		expect(#ClassLooks.SKINS).toBe(16)
		expect(ClassLooks.DEFAULT_LOOK.detail).toBe("detail_none")
		-- the natural skins come first and are free
		for i = 1, CharacterLook.NATURAL_SKINS do
			expect(ClassLooks.SKINS[i].cosmetic).toBe(nil)
		end
	end)
end)

describe("Look shop: locked choices (owner 2026-12-07)", function()
	local function lookWith(field: string, id: string): any
		local look = table.clone(ClassLooks.DEFAULT_LOOK) :: any
		look[field] = id
		return look
	end

	it("refuses a premium choice the account does not own and accepts an owned one", function()
		local look = lookWith("beard", "beard_forked")
		expect(CharacterLook.isValid(look)).toBe(true)
		local locked = CharacterLook.locked(look, {})
		expect(#locked).toBe(1)
		expect(`{locked[1].field} {locked[1].choice} {locked[1].cosmetic}`).toBe("beard beard_forked look_beard_forked")
		expect(#CharacterLook.locked(look, nil)).toBe(1)
		expect(#CharacterLook.locked(look, { look_beard_forked = true })).toBe(0)
		-- a free choice is never locked
		expect(#CharacterLook.locked(lookWith("beard", "beard_stubble"), {})).toBe(0)
		expect(#CharacterLook.locked(ClassLooks.DEFAULT_LOOK, {})).toBe(0)
		-- several at once, in field order
		local many = lookWith("skin", "skin_dusk")
		many.detail = "detail_circlet"
		many.paint = "paint_half"
		local three = CharacterLook.locked(many, { look_paint_half = true })
		expect(`{#three} {three[1].field} {three[2].field}`).toBe("2 skin detail")
	end)

	it("keeps a premium choice the character wears already (a save from before it was premium)", function()
		local worn = lookWith("paint", "paint_rune")
		expect(#CharacterLook.locked(worn, {}, worn)).toBe(0)
		local changed = table.clone(worn)
		changed.hair = "hair_long"
		expect(#CharacterLook.locked(changed, {}, worn)).toBe(0)
		-- another premium choice is still locked
		changed.beard = "beard_braided"
		expect(#CharacterLook.locked(changed, {}, worn)).toBe(1)
	end)

	it("falls back to the default choice for a locked one", function()
		local look = lookWith("detail", "detail_monocle")
		look.beard = "beard_twinbraids"
		local out = CharacterLook.unlocked(look, {}) :: any
		expect(`{out.detail} {out.beard}`).toBe("detail_none beard_none")
		local owned = CharacterLook.unlocked(look, { look_detail_monocle = true }) :: any
		expect(`{owned.detail} {owned.beard}`).toBe("detail_monocle beard_none")
		expect(CharacterLook.isValid(out)).toBe(true)
	end)

	it("keeps old saves valid: no detail, unknown detail, every old field", function()
		local old = {
			face = "face_bearded",
			skin = "skin_3",
			hair = "hair_long_red",
			brows = "brows_2",
			paint = "paint_rune",
			paintColor = "pc_woad",
		}
		local look = CharacterLook.normalize(old) :: any
		expect(look.detail).toBe("detail_none")
		expect(look.paint).toBe("paint_rune")
		expect(CharacterLook.isValid(look)).toBe(true)
		expect((CharacterLook.normalize({ detail = "detail_nope" }) :: any).detail).toBe("detail_none")
		expect(#CharacterLook.locked(look, {}, old)).toBe(0)
		-- a look without a detail is the same as one with "detail_none"
		local withNone = table.clone(look)
		withNone.detail = "detail_none"
		local without = table.clone(look)
		without.detail = nil
		expect(CharacterLook.same(withNone, without)).toBe(true)
		expect(CharacterLook.same(withNone, lookWith("detail", "detail_headband"))).toBe(false)
	end)

	it("random looks pick free choices only", function()
		local rng = Rng.new(11)
		for _ = 1, 200 do
			local look = CharacterLook.random(function()
				return rng:next()
			end)
			expect(#CharacterLook.locked(look, {})).toBe(0)
			expect(CharacterLook.isValid(look)).toBe(true)
		end
	end)
end)

describe("Look shop: the wire and the remotes (owner 2026-12-07)", function()
	it("sends every field in WIRE order and reads it back", function()
		local look = table.clone(ClassLooks.DEFAULT_LOOK) :: any
		look.detail = "detail_feather"
		look.body = "2,0,0,0,1"
		look.eyes = "ec_green"
		local wire = CharacterLook.toWire(look)
		expect(wire.n).toBe(#CharacterLook.WIRE)
		-- owner 2026-12-08: the eye colour went last, after the head detail
		expect(wire[#CharacterLook.WIRE - 2]).toBe("detail_feather")
		expect(wire[#CharacterLook.WIRE - 1]).toBe("ec_green")
		expect(CharacterLook.WIRE[#CharacterLook.WIRE]).toBe("sex") -- owner 2026-12-25; a man sends none
		expect(wire[#CharacterLook.WIRE]).toBe(nil)
		local back = CharacterLook.fromWire(wire :: any)
		for _, key in CharacterLook.WIRE do
			expect(`{key} {back[key]}`).toBe(`{key} {look[key]}`)
		end
		-- every look field is on the wire, and the remotes take them all
		for _, field in CharacterLook.FIELDS do
			expect(`{field.key} {table.find(CharacterLook.WIRE, field.key) ~= nil}`).toBe(`{field.key} true`)
		end
		expect(#(Definitions :: any).CreateCharacter.args).toBe(3 + #CharacterLook.WIRE + 1) -- the last: the starting outfit
		expect(#(Definitions :: any).SetCharacterLook.args).toBe(#CharacterLook.WIRE)
		-- an old client without the last fields: nil
		local short = CharacterLook.fromWire({ "face_calm", "skin_1", "hair_short" })
		expect(`{short.face} {short.detail} {short.eyes}`).toBe("face_calm nil nil")
		expect((CharacterLook.normalize(short) :: any).eyes).toBe("ec_brown")
	end)
end)

describe("Look shop: drawn from parts (owner 2026-12-07)", function()
	it("every beard, head detail and paint has a drawing", function()
		for _, b in ClassLooks.BEARDS do
			local ok = b.id == "beard_none" or FaceParts.BEARDS[b.id] ~= nil
			expect(`{b.id} {ok}`).toBe(`{b.id} true`)
		end
		for _, d in ClassLooks.DETAILS do
			local ok = d.id == "detail_none" or FaceParts.DETAILS[d.id] ~= nil
			expect(`{d.id} {ok}`).toBe(`{d.id} true`)
		end
		local BodyLooks = require("../src/shared/Data/BodyLooks")
		for _, p in ClassLooks.PAINTS do
			local ok = p.id == "paint_none" or BodyLooks.paints[p.id] ~= nil or FaceParts.PAINT_SHAPES[p.id] ~= nil
			expect(`{p.id} {ok}`).toBe(`{p.id} true`)
		end
	end)

	it("resolves the detail, and drops a crown detail under a hood", function()
		local look = table.clone(ClassLooks.DEFAULT_LOOK) :: any
		look.detail = "detail_circlet"
		local plain = CharacterLook.resolve({ classId = "Warrior", look = look, robloxAvatar = false })
		expect((plain.face :: any).detail).toBe("detail_circlet")
		-- the Hunter's default hood covers the hair
		local hooded = CharacterLook.resolve({ classId = "Hunter", look = look, robloxAvatar = false })
		if hooded.hair == nil then
			expect((hooded.face :: any).detail).toBe("detail_none")
		end
		look.detail = "detail_earrings"
		local ears = CharacterLook.resolve({ classId = "Hunter", look = look, robloxAvatar = false })
		expect((ears.face :: any).detail).toBe("detail_earrings")
	end)

	it("gives some NPCs the new beards and a head detail, all valid", function()
		local Npcs = require("../src/shared/Data/Npcs")
		local details, beards = 0, 0
		for id in NpcLooks.npcs do
			local def = (Npcs :: any).get(id)
			if def then
				local look = NpcLook.look(def) :: any
				expect(`{id} {CharacterLook.isValid(look)}`).toBe(`{id} true`)
				if look.detail ~= "detail_none" then
					details += 1
				end
				if look.beard ~= "beard_none" then
					beards += 1
				end
			end
		end
		expect(details > 0).toBe(true)
		expect(beards > 0).toBe(true)
	end)
end)
