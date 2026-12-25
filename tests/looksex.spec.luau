--!strict
-- The man / woman switch (owner 2026-12-25): Logic/CharacterLook's choices by sex, old saves untouched, the switch, what
-- the server refuses, the sex in the drawn look.

local BodyK = require("../src/shared/Data/BodyK")
local CharacterFactory = require("../src/shared/Logic/CharacterFactory")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local OutfitsB = require("../src/shared/Data/OutfitsB")
local OutfitsK = require("../src/shared/Data/OutfitsK")
local Rng = require("../src/shared/Logic/Rng")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function join(list: { any }): string
	local out: { string } = {}
	for _, entry in list do
		table.insert(out, entry.id)
	end
	return table.concat(out, " ")
end

local function with(base: any, changes: { [string]: any }): any
	local out = table.clone(base)
	for key, value in changes do
		out[key] = value
	end
	return out
end

local WOMAN = ClassLooks.DEFAULT_LOOK_F
local MAN = ClassLooks.DEFAULT_LOOK

describe("Man and woman: the choices", function()
	it("shares no face, hairstyle or brows, gives a woman no beard and keeps the rest common", function()
		expect(join(CharacterLook.choices("face", "f"))).toBe("face_k_mila face_k_vera face_k_runa face_k_sana")
		expect(join(CharacterLook.choices("brows", "f"))).toBe("brows_k1 brows_k2 brows_k3 brows_k4")
		expect(join(CharacterLook.choices("hair", "f"))).toBe(
			"hair_k_pixie hair_k_bob hair_k_curls hair_k_waves hair_k_fringe hair_k_halfup hair_k_highpony hair_k_lowpony"
				.. " hair_k_sidebraid hair_k_twinbraids hair_k_crown hair_k_chignon"
		)
		expect(join(CharacterLook.choices("beard", "f"))).toBe("beard_none")
		expect(`{#CharacterLook.choices("face")} {#CharacterLook.choices("hair")} {#CharacterLook.choices("brows")}`).toBe(
			"8 16 6"
		)
		for _, field in CharacterLook.FIELDS do
			local men, women = CharacterLook.choices(field.key), CharacterLook.choices(field.key, "f")
			if table.find(CharacterLook.SEX_FIELDS, field.key) then
				if field.key ~= "beard" then
					expect(#men + #women).toBe(#field.list)
				end
			else
				expect(`{field.key} {men == field.list and women == field.list}`).toBe(`{field.key} true`)
			end
		end
		expect(#CharacterLook.choices("nope")).toBe(0)
	end)

	it("has a valid default look of each", function()
		for _, look in { MAN, WOMAN } :: { any } do
			expect(CharacterLook.isValid(look)).toBe(true)
			expect(CharacterLook.same(look, CharacterLook.normalize(look))).toBe(true)
		end
		expect(`{WOMAN.sex} {WOMAN.face} {WOMAN.hair} {WOMAN.brows} {WOMAN.beard}`).toBe(
			"f face_k_mila hair_k_waves brows_k1 beard_none"
		)
		expect(CharacterLook.same(MAN, WOMAN)).toBe(false)
	end)

	it("random looks stay a man's or a woman's", function()
		local rng = Rng.new(11)
		for i = 1, 400 do
			local sex = if i % 2 == 0 then "f" else nil
			local look = CharacterLook.random(function()
				return rng:next()
			end, nil, sex)
			expect(look.sex).toBe(sex)
			expect(CharacterLook.isValid(look)).toBe(true)
		end
	end)
end)

describe("Man and woman: saves and the switch", function()
	it("leaves a save without a sex as it is", function()
		for _, face in CharacterLook.choices("face") do
			for _, hair in CharacterLook.choices("hair") do
				local save = with(
					MAN,
					{ face = face.id, hair = hair.id, brows = "brows_4", beard = "beard_goatee", hairColor = "hc_red" }
				)
				local look = CharacterLook.normalize(save) :: any
				for key, value in save do
					expect(`{face.id} {hair.id} {key} {look[key]}`).toBe(`{face.id} {hair.id} {key} {value}`)
				end
				expect(look.sex).toBe(nil)
			end
		end
	end)

	it("switches there and back, the common choices kept", function()
		local man = CharacterLook.normalize(with(MAN, {
			face = "face_stern",
			hair = "hair_warrior",
			brows = "brows_6",
			beard = "beard_full",
			skin = "skin_7",
			hairColor = "hc_red",
			eyes = "ec_ice",
			paint = "paint_band",
			detail = "detail_headband",
			body = "4,3,2,1,0,0,0",
		}))
		local woman = CharacterLook.withSex(man, "f") :: any
		expect(CharacterLook.isValid(woman)).toBe(true)
		expect(`{woman.sex} {woman.face} {woman.hair} {woman.brows} {woman.beard}`).toBe(
			"f face_k_mila hair_k_waves brows_k1 beard_none"
		)
		for _, key in { "skin", "hairColor", "eyes", "paint", "detail", "body" } do
			expect(`{key} {woman[key]}`).toBe(`{key} {(man :: any)[key]}`)
		end
		local back = CharacterLook.withSex(woman, nil, man)
		expect(CharacterLook.same(back, man)).toBe(true)
		local plain = CharacterLook.withSex(woman, nil) :: any
		expect(`{plain.sex} {plain.face} {plain.beard}`).toBe("nil face_calm beard_none")
	end)

	it("refuses a mixed set from a client, and a save with one gets the defaults of its sex", function()
		local mixes = {
			with(WOMAN, { face = "face_calm" }),
			with(WOMAN, { hair = "hair_long" }),
			with(WOMAN, { brows = "brows_1" }),
			with(WOMAN, { beard = "beard_full" }),
			with(MAN, { face = "face_k_mila" }),
			with(MAN, { hair = "hair_k_bob" }),
			with(MAN, { brows = "brows_k2" }),
			with(MAN, { sex = "x" }),
			with(MAN, { sex = "f" }),
		}
		for i, look in mixes do
			local ok, err = CharacterLook.isValid(look)
			expect(`{i} {ok} {err}`).toBe(`{i} false look.error.bad`)
			local fixed = CharacterLook.normalize(look)
			expect(CharacterLook.isValid(fixed)).toBe(true)
			expect(CharacterLook.same(fixed, if look.sex == "f" then WOMAN else MAN)).toBe(true)
		end
	end)

	it("costs what a look change costs, never the barber's free cut", function()
		local character = { look = MAN, lookFree = false, level = 10, gold = 1000000 }
		local woman = CharacterLook.withSex(MAN, "f")
		local cost, free, hairOnly = CharacterLook.changeCost(character, woman)
		expect(`{cost > 0} {free} {hairOnly}`).toBe("true false false")
		expect((CharacterLook.canChange(character, woman, true))).toBe(true)
		character.lookFree = true
		expect((CharacterLook.changeCost(character, woman))).toBe(0)
		expect(CharacterLook.hairOnly({ look = woman }, with(woman, { hair = "hair_k_bob" }))).toBe(true)
	end)

	it("goes over the wire last and into the new character and its slot card", function()
		local wire = CharacterLook.toWire(WOMAN) :: any
		expect(wire[#CharacterLook.WIRE]).toBe("f")
		expect(CharacterLook.fromWire(wire).sex).toBe("f")
		local n = 0
		local character = CharacterFactory.create("Mage", "Ilva", {
			now = 0,
			newId = function(): string
				n += 1
				return `id{n}`
			end,
		}, CharacterLook.fromWire(wire))
		expect(CharacterLook.same(character.look, WOMAN)).toBe(true)
		expect((CharacterFactory.summary(character).look :: any).sex).toBe("f")
	end)
end)

describe("Man and woman: the drawn look", function()
	it("says a woman to the drawing, a man and the Roblox avatar nothing", function()
		local woman = CharacterLook.resolve({ classId = "Warrior", look = WOMAN, robloxAvatar = false })
		expect(woman.sex).toBe("f")
		expect(`{(woman.face :: any).id} {(woman.hair :: any).id}`).toBe("face_k_mila hair_k_waves")
		expect(CharacterLook.resolve({ classId = "Warrior", look = MAN, robloxAvatar = false }).sex).toBe(nil)
		expect(CharacterLook.resolve({ classId = "Warrior", look = WOMAN, robloxAvatar = true }).sex).toBe(nil)
	end)

	it("has the same parts and attachments of the woman's body as of the man's", function()
		for name in OutfitsB.parts do
			expect(`{name} {BodyK.parts[name] ~= nil}`).toBe(`{name} true`)
			for attachment in OutfitsB.attachments[name] do
				expect(`{name}.{attachment} {(BodyK.attachments[name] :: any)[attachment] ~= nil}`).toBe(
					`{name}.{attachment} true`
				)
			end
		end
	end)

	it("has a woman's cut with the hinges and glows of the man's", function()
		for id, cut in OutfitsK.outfits do
			local def = OutfitsB.outfits[id]
			expect(`{id} {def ~= nil}`).toBe(`{id} true`)
			for name in def.swing or {} do
				expect(`{name} {cut.swing ~= nil and cut.swing[name] ~= nil}`).toBe(`{name} true`)
			end
			expect(`{id} {cut.glow ~= nil}`).toBe(`{id} {def.glow ~= nil}`)
			expect(`{id} {#(cut.glows or {})}`).toBe(`{id} {#(def.glows or {})}`)
		end
		expect(OutfitsK.of("baza_mag_skryba")).toBe(OutfitsK.outfits.baza_mag)
		expect(OutfitsK.of("no_such_outfit")).toBe(nil)
	end)
end)
