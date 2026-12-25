--!strict
-- Owner 2026-12-08: the Blender face kit (Data/FaceKit, Data/FaceKitPieces generated from tools/faces/face_kit.json):
-- every beard and head detail of the creator has pieces, every piece a known colour role and face anchor, the masks
-- are there, the generated list matches the export, and the face layout and brow images cover every choice; every
-- face is our own image with its iris image, in the eye colours of the creator (owner 2026-12-08).

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local BodyLooks = require("../src/shared/Data/BodyLooks")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local FaceKit = require("../src/shared/Data/FaceKit")
local FaceKitPieces = require("../src/shared/Data/FaceKitPieces")
local FaceParts = require("../src/shared/Data/FaceParts")
local NpcLooks = require("../src/shared/Data/NpcLooks")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local ANCHORS = { [""] = true, mouth = true, eyes = true, brows = true }

local function groups(): { [string]: number }
	local out: { [string]: number } = {}
	for _, piece in FaceKitPieces :: { [string]: FaceKitPieces.Piece } do
		out[piece.group] = (out[piece.group] or 0) + 1
	end
	return out
end

describe("Face kit (owner 2026-12-08)", function()
	it("has pieces for every beard and head detail, and the two masks", function()
		local have = groups()
		for _, b in ClassLooks.BEARDS do
			if b.id ~= "beard_none" then
				expect(`{b.id} {(have[b.id] or 0) > 0}`).toBe(`{b.id} true`)
			end
		end
		for _, d in ClassLooks.DETAILS do
			if d.id ~= "detail_none" then
				expect(`{d.id} {(have[d.id] or 0) > 0}`).toBe(`{d.id} true`)
			end
		end
		expect((have[FaceKit.MASK_FACE] or 0) > 0).toBe(true)
		expect((have[FaceKit.MASK_BROWS] or 0) > 0).toBe(true)
	end)

	it("names every piece <group>-<part>, with a known role and anchor, and no group the creator lacks", function()
		local known: { [string]: boolean } = { [FaceKit.MASK_FACE] = true, [FaceKit.MASK_BROWS] = true }
		for _, b in ClassLooks.BEARDS do
			known[b.id] = true
		end
		for _, d in ClassLooks.DETAILS do
			known[d.id] = true
		end
		for _, h in ClassLooks.HAIRS do
			known[h.id] = true
		end
		for name, piece in FaceKitPieces :: { [string]: FaceKitPieces.Piece } do
			local group = string.match(name, "^(.-)%-[%w_]+$")
			expect(`{name} {group}`).toBe(`{name} {piece.group}`)
			expect(`{name} {known[piece.group] == true}`).toBe(`{name} true`)
			expect(`{name} {FaceKit.ROLES[piece.role] ~= nil}`).toBe(`{name} true`)
			expect(`{name} {ANCHORS[piece.anchor] == true}`).toBe(`{name} true`)
		end
		for key in FaceKit.TRANSPARENCY do
			local known = groups()[key] ~= nil or (FaceKitPieces :: any)[key] ~= nil
			expect(`{key} {known}`).toBe(`{key} true`)
		end
	end)

	it("owner 2026-12-08 night: has every hairstyle but the bare head, in the hair colours", function()
		local have = groups()
		for _, h in CharacterLook.choices("hair") do
			local want = h.id ~= "hair_shaved"
			expect(`{h.id} {(have[h.id] or 0) > 0}`).toBe(`{h.id} {want}`)
		end
		local hairRoles = { hair = true, hairdark = true, hairlight = true, leather = true }
		for name, piece in FaceKitPieces :: { [string]: FaceKitPieces.Piece } do
			if ClassLooks.hairById[piece.group] then
				-- a hairstyle follows the head, not a feature of the face; its locks take the hair colour
				expect(`{name} {piece.anchor} {hairRoles[piece.role] == true}`).toBe(`{name}  true`)
			end
		end
	end)

	it("keeps the masks in the skin, the moustaches on the mouth", function()
		for _, piece in FaceKitPieces :: { [string]: FaceKitPieces.Piece } do
			if piece.group == FaceKit.MASK_FACE or piece.group == FaceKit.MASK_BROWS then
				expect(`{piece.group} {piece.role}`).toBe(`{piece.group} skin`)
			end
		end
		for name, piece in FaceKitPieces :: { [string]: FaceKitPieces.Piece } do
			if string.match(name, "%-moustache$") then
				expect(`{name} {piece.anchor}`).toBe(`{name} mouth`)
			end
		end
		expect(FaceKitPieces[`{FaceKit.MASK_BROWS}-skin`].anchor).toBe("brows")
	end)

	it(
		"matches the Blender export (tools/faces/face_kit.json; run tools/faces/gen_pieces.py after an export)",
		function()
			local json = serde.decode("json", fs.readFile("tools/faces/face_kit.json")) :: { [string]: any }
			local count = 0
			for name, entry in json do
				count += 1
				local piece = FaceKitPieces[name]
				expect(`{name} {piece ~= nil}`).toBe(`{name} true`)
				if piece then
					expect(`{name} {piece.group} {piece.role} {piece.anchor}`).toBe(
						`{name} {entry.group} {entry.role} {entry.anchor}`
					)
				end
			end
			local generated = 0
			for _ in FaceKitPieces :: { [string]: FaceKitPieces.Piece } do
				generated += 1
			end
			expect(generated).toBe(count)
		end
	)

	it("keeps the part-drawn fallback for every beard and detail until the kit is imported", function()
		for _, b in ClassLooks.BEARDS do
			local ok = b.id == "beard_none" or FaceParts.BEARDS[b.id] ~= nil
			expect(`{b.id} {ok}`).toBe(`{b.id} true`)
		end
		for _, d in ClassLooks.DETAILS do
			local ok = d.id == "detail_none" or FaceParts.DETAILS[d.id] ~= nil
			expect(`{d.id} {ok}`).toBe(`{d.id} true`)
		end
	end)

	it("lays out every face, and has a brow image slot for every brow choice", function()
		for _, f in ClassLooks.FACES do
			local layout = BodyLooks.faceLayout[f.id]
			expect(`{f.id} {layout ~= nil}`).toBe(`{f.id} true`)
			if layout then
				for _, key in { "eyes", "mouth" } do
					local v = (layout :: any)[key]
					local ok = v == nil or (type(v) == "number" and math.abs(v) <= 0.2)
					expect(`{f.id} {key} {ok}`).toBe(`{f.id} {key} true`)
				end
				local brows = layout.brows
				local ok = brows == nil or brows == false or (type(brows) == "number" and math.abs(brows) <= 0.2)
				expect(`{f.id} brows {ok}`).toBe(`{f.id} brows true`)
			end
		end
		for _, b in ClassLooks.BROWS do
			expect(`{b.id} {type(FaceKit.BROWS[b.id])}`).toBe(`{b.id} number`)
		end
		for id in FaceKit.BROWS do
			local found = false
			for _, b in ClassLooks.BROWS do
				found = found or b.id == id
			end
			expect(`{id} {found}`).toBe(`{id} true`)
		end
	end)

	it("draws every face from our own art with its iris image, the irises under the face (owner 2026-12-08)", function()
		local classic = { 144080495, 7074749, 7317606, 7131482, 8329438, 83017053, 7699086, 31117192 }
		local seen: { [number]: string } = {}
		-- (the women's, owner 2026-12-25, are sculpted only: the block head draws the nearest man's)
		for _, f in CharacterLook.choices("face", "f") do
			local near = BodyLooks.womanStandIn[f.id]
			expect(`{f.id} {BodyLooks.blockFaces[f.id]}`).toBe(`{f.id} {BodyLooks.blockFaces[near]}`)
		end
		for _, f in CharacterLook.choices("face") do
			local image, iris = BodyLooks.blockFaces[f.id], BodyLooks.irises[f.id]
			expect(`{f.id} {type(image) == "number" and image > 0} {type(iris) == "number" and iris > 0}`).toBe(
				`{f.id} true true`
			)
			expect(`{f.id} classic {table.find(classic, image) ~= nil}`).toBe(`{f.id} classic false`)
			for _, id in { image, iris } do
				expect(`{f.id} {id} shared with {seen[id]}`).toBe(`{f.id} {id} shared with nil`)
				seen[id] = f.id
			end
			-- the art the ids were uploaded from stays in the repo
			local name = string.gsub(f.id, "^face_", "")
			expect(`{f.id} {fs.isFile(`art/face/{f.id}.png`)} {fs.isFile(`art/face/iris_{name}.png`)}`).toBe(
				`{f.id} true true`
			)
		end
		for id in BodyLooks.irises do
			expect(`{id} {ClassLooks.faceById[id] ~= nil}`).toBe(`{id} true`)
		end
		expect(FaceKit.Z_PAINT < FaceKit.Z_IRIS and FaceKit.Z_IRIS < FaceKit.Z_FACE).toBe(true)
		expect(FaceKit.Z_FACE < FaceKit.Z_LIGHT).toBe(true)
		expect(fs.isFile("art/face/face_light.png")).toBe(true)
	end)

	it("lays the light accents over dark skins only, more the darker (owner 2026-12-08 review)", function()
		local function weight(hex: string): number
			local function channel(at: number): number
				return (tonumber(string.sub(hex, at, at + 1), 16) or 0) / 255
			end
			return FaceKit.lightWeight(channel(2), channel(4), channel(6))
		end
		-- the light natural tones wear none, the darkest all of it, the tones between some
		expect(weight("#F6DCC6")).toBe(0)
		expect(weight("#D6A57C")).toBe(0)
		expect(weight("#2C1A12")).toBe(1)
		expect(weight("#3E2519")).toBe(1)
		local mid = weight("#8C5A3B")
		expect(mid > 0 and mid < 1).toBe(true)
		expect(weight("#553323") > mid).toBe(true)
		for _, skin in ClassLooks.SKINS do
			local w = weight(skin.color)
			expect(`{skin.id} {w >= 0 and w <= 1}`).toBe(`{skin.id} true`)
		end
	end)

	it("offers natural eye colours, brown by default, and NPCs pick theirs from them", function()
		local seen: { [string]: boolean } = {}
		for _, c in ClassLooks.EYE_COLORS do
			expect(`{c.id} {string.match(c.color or "", "^#%x%x%x%x%x%x$") ~= nil} {c.cosmetic}`).toBe(
				`{c.id} true nil`
			)
			expect(seen[c.id]).toBe(nil)
			seen[c.id] = true
		end
		expect(#ClassLooks.EYE_COLORS >= 6).toBe(true)
		expect(ClassLooks.DEFAULT_LOOK.eyes).toBe("ec_brown")
		for _, list in { NpcLooks.EYES, NpcLooks.EYES_NORTH } do
			for _, id in list do
				expect(`{id} {seen[id] == true}`).toBe(`{id} true`)
			end
		end
	end)

	it("routes the imported model to its folder (tools/studio/sort_imports.luau)", function()
		local source = fs.readFile("tools/studio/sort_imports.luau")
		local routed = string.find(source, `prefix = "face_", folder = "{FaceKit.FOLDER}"`, 1, true) ~= nil
		expect(routed).toBe(true)
		local marker = string.match(FaceKit.MARKERS.ref, "^(.-)__ref$")
		expect(marker).toBe(FaceKit.MODEL)
	end)
end)
