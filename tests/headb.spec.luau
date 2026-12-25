--!strict
-- Head B (docs/zespol/kreator/KONTRAKT-GLOWA.md, 2026-12-23): the names of the imported meshes, the hair under an
-- outfit's headwear, the stand-ins while a piece is not modelled, and Data/HeadB against the creator's saved ids.

local fs = require("@lune/fs")

local BodyLooks = require("../src/shared/Data/BodyLooks")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local FaceKit = require("../src/shared/Data/FaceKit")
local HeadB = require("../src/shared/Data/HeadB")
local HeadPieces = require("../src/shared/Logic/HeadPieces")
local LookShots = require("../src/shared/Logic/LookShots")
local OutfitsB = require("../src/shared/Data/OutfitsB")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function parsed(name: string): string
	local piece = HeadPieces.parse(name)
	return if piece then `{piece.group} {piece.role} {piece.level}` else "nil"
end

local function ids(list: { any }): { string }
	local out = {}
	for _, entry in list do
		table.insert(out, entry.id)
	end
	return out
end

local function having(...: string): (string) -> boolean
	local set: { [string]: boolean } = {}
	for _, id in { ... } do
		set[id] = true
	end
	return function(id: string): boolean
		return set[id] == true
	end
end

describe("Head B: mesh names", function()
	it("reads the group, the role and the half of a cut hairstyle", function()
		expect(parsed("face_calm-skin")).toBe("face_calm skin nil")
		expect(parsed("face_calm-eye")).toBe("face_calm eye nil")
		expect(parsed("hair_long-hair_gora")).toBe("hair_long hair top")
		expect(parsed("hair_long-hairdark_dol")).toBe("hair_long hairdark low")
		expect(parsed("hair_warrior-silver_dol")).toBe("hair_warrior silver low")
		expect(parsed("brows_1-hair")).toBe("brows_1 hair nil")
		expect(parsed("detail_circlet-gold")).toBe("detail_circlet gold nil")
	end)

	it("leaves out what Blender and Import 3D add to a name", function()
		expect(parsed("hair_long-hair_dol.001")).toBe("hair_long hair low")
		expect(parsed("face_calm-skin_Node")).toBe("face_calm skin nil")
		expect(parsed("hair_long-hair_gora.002_Node")).toBe("hair_long hair top")
		expect(parsed("hair_long-hair_gora_Node.002")).toBe("hair_long hair top")
	end)

	it("refuses markers, helpers and halves it does not know", function()
		for _, name in
			{ "face_b_heads__ref", "face_b_hair__up", "RootPart", "Cube.001", "hair_long", "hair_long-", "-hair", "" }
		do
			expect(`{name} {parsed(name)}`).toBe(`{name} nil`)
		end
		for _, name in { "hair_long-hair_srodek", "hair_long-hair_", "hair-hair_dol", "hair_long-hair_dol_dol" } do
			expect(`{name} {parsed(name)}`).toBe(`{name} nil`)
		end
	end)

	it("reads every choice of the creator in every role", function()
		for _, list in
			{ ClassLooks.FACES, ClassLooks.HAIRS, ClassLooks.BROWS, ClassLooks.BEARDS, ClassLooks.DETAILS } :: { { any } }
		do
			for _, id in ids(list) do
				for role in HeadB.ROLES do
					expect(parsed(`{id}-{role}`)).toBe(`{id} {role} nil`)
					expect(parsed(`{id}-{role}_{HeadB.LOW}`)).toBe(`{id} {role} low`)
				end
			end
		end
	end)
end)

describe("Head B: hair under headwear", function()
	it("wears all of it, the part below the cut, or none", function()
		expect(HeadPieces.worn("top", "all") and HeadPieces.worn("low", "all") and HeadPieces.worn(nil, "all")).toBe(
			true
		)
		expect(HeadPieces.worn("low", "low")).toBe(true)
		expect(HeadPieces.worn("top", "low")).toBe(false)
		expect(HeadPieces.worn(nil, "low")).toBe(false) -- a hairstyle without a cut would stand through the hat
		expect(HeadPieces.worn("low", "none") or HeadPieces.worn("top", "none") or HeadPieces.worn(nil, "none")).toBe(
			false
		)
	end)

	it("hides an uncut hairstyle under exactly the outfits that hid it before (OutfitsB hood)", function()
		for id, def in OutfitsB.outfits do
			if def.hair == nil then
				expect(`{id} {HeadPieces.hairMode(id) ~= "all"}`).toBe(`{id} {def.hood == true}`)
			else
				expect(`{id} {HeadPieces.hairMode(id)}`).toBe(`{id} {def.hair}`)
			end
		end
		expect(HeadPieces.hairMode(nil)).toBe("all")
		expect(HeadPieces.hairMode("no_such_outfit")).toBe("all")
	end)

	it("lists only outfits that exist", function()
		for id in HeadB.OUTFIT_HAIR do
			expect(`{id} {OutfitsB.outfits[id] ~= nil}`).toBe(`{id} true`)
		end
		expect(HeadPieces.hairMode("zelazny_lord")).toBe("low")
		expect(HeadPieces.hairMode("wyrocznia")).toBe("none")
	end)

	it("draws another hairstyle, or none, where an outfit has no room for the chosen one (OUTFIT_STYLES)", function()
		-- outfits made in another branch (postac K02): off this list once they are in Data/OutfitsB
		local pending = {
			"zelazna_pani",
			"wiedzma_ksiezyca",
			"strazniczka_plomienia",
			"lowczyni_jelenia",
			"dama_dworu",
			"pani_nocy",
		}
		local known = ClassLooks.hairById
		for outfit, rule in HeadB.OUTFIT_STYLES do
			local there = OutfitsB.outfits[outfit] ~= nil or table.find(pending, outfit) ~= nil
			expect(`{outfit} {there}`).toBe(`{outfit} true`)
			for _, list in { rule.only or {}, rule.never or {} } do
				for _, id in list do
					expect(`{id} {known[id] ~= nil}`).toBe(`{id} true`)
				end
			end
			for id, other in rule.swap or {} do
				local from, to = known[id], known[other]
				local name = `{outfit} {id} {other}`
				expect(`{name} {from ~= nil and to ~= nil and id ~= other}`).toBe(`{name} true`)
				expect(`{name} {from.sex}`).toBe(`{name} {to.sex}`)
				-- the stand-in is worn as it is: neither swapped again nor hidden
				expect(HeadPieces.wornHair(outfit, id)).toBe(other)
				expect(HeadPieces.wornHair(outfit, other)).toBe(other)
			end
			-- nobody goes bald but the shaved head
			for _, id in ids(ClassLooks.HAIRS) do
				if id ~= HeadB.BARE then
					expect(`{outfit} {id} {HeadPieces.wornHair(outfit, id) ~= nil}`).toBe(`{outfit} {id} true`)
				end
			end
		end
		expect(HeadPieces.wornHair("wedrowiec_zmierzchu", "hair_short")).toBe("hair_short")
		expect(HeadPieces.wornHair("wedrowiec_zmierzchu", HeadB.BARE)).toBe(nil)
		expect(HeadPieces.wornHair("wladca_nocy", "hair_sidetail")).toBe("hair_ponytail")
		expect(HeadPieces.wornHair("wladca_nocy", "hair_long")).toBe("hair_long")
		expect(HeadPieces.wornHair("popielny_arcymag", "hair_k_crown")).toBe("hair_k_bob")
		expect(HeadPieces.hairMode("popielny_arcymag")).toBe("all")
		expect(HeadPieces.wornHair("hrabia", "hair_sidetail")).toBe("hair_sidetail")
		expect(HeadPieces.wornHair(nil, "hair_sidetail")).toBe("hair_sidetail")
	end)

	it("lists no women's hairstyle for an outfit only men wear", function()
		for _, def in Cosmetics.list do
			local rule = if def.body == "m" and def.outfit then HeadB.OUTFIT_STYLES[def.outfit.bodyB or ""] else nil
			for id in (if rule then rule.swap else nil) or {} do
				expect(`{def.id} {id} {ClassLooks.hairById[id].sex}`).toBe(`{def.id} {id} nil`)
			end
		end
	end)

	it("shows the chosen hairstyle where it is picked: the hair tab takes the headwear and the swap off", function()
		expect(LookShots.bareHead("hair")).toBe(true)
		expect(LookShots.bareHead("outfit")).toBe(false)
		expect(LookShots.bareHead("body")).toBe(false)
	end)
end)

describe("Head B: stand-ins", function()
	it("wears the choice's own model, else its nearest, else any of the list, else nothing", function()
		local hairs = ids(ClassLooks.HAIRS)
		expect(HeadPieces.pick("hair_long", having("hair_long", "hair_mane"), hairs)).toBe("hair_long")
		expect(HeadPieces.pick("hair_long", having("hair_bob", "hair_mane"), hairs)).toBe("hair_mane")
		expect(HeadPieces.pick("hair_long", having("hair_bun"), hairs)).toBe("hair_bun")
		expect(HeadPieces.pick("hair_long", having("hair_bun"))).toBe(nil)
		expect(HeadPieces.pick("hair_long", having(), hairs)).toBe(nil)
	end)

	it("knows a nearest choice of the same kind for every hairstyle and beard", function()
		for _, list in { ClassLooks.HAIRS, ClassLooks.BEARDS } :: { { any } } do
			local known = having(table.unpack(ids(list)))
			for _, id in ids(list) do
				if id == HeadB.BARE or id == "beard_none" then
					expect(HeadB.nearest[id]).toBe(nil)
					continue
				end
				local near = HeadB.nearest[id]
				expect(`{id} {near ~= nil and #near > 0}`).toBe(`{id} true`)
				for _, other in near or {} do
					expect(`{id} {other} {known(other) and other ~= id and other ~= HeadB.BARE}`).toBe(
						`{id} {other} true`
					)
				end
			end
		end
		for id in HeadB.nearest do
			local own = ClassLooks.hairById[id] ~= nil
				or table.find(ids(ClassLooks.BEARDS), id) ~= nil
				or BodyLooks.womanStandIn[id] ~= nil
			expect(`{id} {own}`).toBe(`{id} true`)
		end
	end)
end)

describe("Head B: the women's set without its meshes (owner 2026-12-25)", function()
	it("wears the closest man's of the same kind, the one the block head stands in with first", function()
		local men: { [string]: { string } } = {
			face = ids(CharacterLook.choices("face")),
			hair = ids(CharacterLook.choices("hair")),
			brows = ids(CharacterLook.choices("brows")),
		}
		for field, list in men do
			for _, entry in CharacterLook.choices(field, "f") do
				local stand = BodyLooks.womanStandIn[entry.id]
				expect(`{entry.id} {table.find(list, stand) ~= nil}`).toBe(`{entry.id} true`)
				-- as in a place with the men's meshes only
				expect(`{entry.id} {HeadPieces.pick(entry.id, having(table.unpack(list)))}`).toBe(`{entry.id} {stand}`)
				expect(HeadPieces.pick(entry.id, having(entry.id, table.unpack(list)))).toBe(entry.id)
			end
		end
	end)
end)

describe("Head B: data", function()
	it("has the features' place of every face, a small shift", function()
		for _, face in ClassLooks.FACES do
			local shifts = HeadB.faces[face.id]
			expect(`{face.id} {shifts ~= nil}`).toBe(`{face.id} true`)
			for _, feature in { "brow", "mouth", "chin" } do
				local shift = (shifts :: any)[feature]
				local ok = #shift == 3
					and math.abs(shift[1]) <= 0.1
					and math.abs(shift[2]) <= 0.1
					and math.abs(shift[3] - 1) <= 0.15
				expect(`{face.id} {feature} {ok}`).toBe(`{face.id} {feature} true`)
			end
		end
		for id in HeadB.faces do
			expect(`{id} {ClassLooks.faceById[id] ~= nil}`).toBe(`{id} true`)
		end
	end)

	it("moves brows, beards and what sits on the eyes with the face, the hair with the skull", function()
		expect(HeadPieces.follow("brows_3")).toBe("brow")
		expect(HeadPieces.follow("beard_full")).toBe("chin")
		expect(HeadPieces.follow("beard_moustache")).toBe("mouth")
		expect(HeadPieces.follow("detail_monocle")).toBe("brow")
		expect(HeadPieces.follow("detail_circlet")).toBe(nil)
		expect(HeadPieces.follow("hair_long")).toBe(nil)
		expect(HeadPieces.follow("face_calm")).toBe(nil)
		local face = HeadB.faces.face_calm
		local forward, up, wide = HeadPieces.shift("face_calm", "beard_full")
		expect(forward).toBe(face.chin[1])
		expect(up).toBe(face.chin[2])
		expect(wide).toBe(face.chin[3])
		local still = { HeadPieces.shift("no_such_face", "brows_1") }
		expect(still[1] == 0 and still[2] == 0 and still[3] == 1).toBe(true)
		for group, feature in HeadB.FOLLOWS do
			expect(`{group} {(HeadB.faces.face_calm :: any)[feature] ~= nil}`).toBe(`{group} true`)
		end
	end)

	it("has a mesh of the stubble for every face, never moved", function()
		for _, face in ClassLooks.FACES do
			local group = HeadPieces.group("beard_stubble", face.id)
			expect(group).toBe(`beard_stubble_{face.id}`)
			expect(parsed(`{group}-hairdark`)).toBe(`{group} hairdark nil`)
			expect(HeadPieces.follow(group)).toBe(nil)
		end
		expect(HeadPieces.group("beard_full", "face_calm")).toBe("beard_full")
	end)

	it("keeps the face kit's roles, adds the eyes", function()
		for name, role in FaceKit.ROLES do
			expect(HeadB.ROLES[name] == (role :: any)).toBe(true)
		end
		expect(HeadB.ROLES.eye.eye).toBe(true)
		expect(HeadB.ROLES[HeadB.SKIN].skin).toBe(true)
	end)

	it("is sorted into its folder by the import helper, its textures over the colour", function()
		local source = fs.readFile("tools/studio/sort_imports.luau")
		expect(string.find(source, `prefix = "face_", folder = "{HeadB.FOLDER}"`, 1, true) ~= nil).toBe(true)
		-- a texture left in TextureID hides the skin's colour (Import 3D gives a SurfaceAppearance only with a normal map)
		expect(string.find(source, "look.ColorMap = d.TextureID", 1, true) ~= nil).toBe(true)
		expect(select(2, string.gsub(source, "headTextures%(", ""))).toBe(3)
		for _, model in HeadB.MODELS do
			expect(`{model} {string.sub(model, 1, 7)}`).toBe(`{model} face_b_`)
			local markers = HeadB.markers(model)
			expect(string.match(markers.ref, "^(.-)__ref$")).toBe(model)
			expect(HeadPieces.parse(markers.up)).toBe(nil)
		end
	end)
end)
