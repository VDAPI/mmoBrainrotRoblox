--!strict
-- W09: the game's body (Data/BodyLooks) and the hair colour on Roblox hairstyles (Logic/HairTint); W10: the creator's
-- looks (old saves, random looks, the resolved face); hair fixes 2026-10-31: the new hairstyles, old ids and the colour
-- ranges of toned hairs.

local BodyLooks = require("../src/shared/Data/BodyLooks")
local CharacterLook = require("../src/shared/Logic/CharacterLook")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local FaceKitPieces = require("../src/shared/Data/FaceKitPieces")
local HairTint = require("../src/shared/Logic/HairTint")
local Rng = require("../src/shared/Logic/Rng")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Body (W09)", function()
	it("has every body part", function()
		for _, field in { "Head", "Torso", "LeftArm", "RightArm", "LeftLeg", "RightLeg" } do
			local id = BodyLooks.parts[field]
			expect(`{field} {type(id) == "number" and id > 0}`).toBe(`{field} true`)
		end
	end)

	it("keeps the old figure's height within 10% (hitboxes, camera)", function()
		local height = BodyLooks.bodyHeight * BodyLooks.scales.height
		local ratio = height / BodyLooks.STANDARD_HEIGHT
		expect(ratio >= 0.9 and ratio <= 1.1).toBe(true)
	end)

	it("has a Roblox hairstyle (its own or a stand-in) for every creator hairstyle but the bare head", function()
		for _, hair in ClassLooks.HAIRS do
			local id = BodyLooks.womanStandIn[hair.id] or hair.id
			local def = BodyLooks.hairs[id] or BodyLooks.hairs[BodyLooks.hairStandIn[id] or ""]
			local ok = (def ~= nil and def.id > 0) ~= (hair.id == "hair_shaved")
			expect(`{hair.id} {ok}`).toBe(`{hair.id} true`)
		end
	end)

	-- owner 2026-12-08 night: the hairstyles modelled only in the face kit
	it("stands a Roblox hair in only for a hairstyle without its own, one the face kit has", function()
		local inKit: { [string]: boolean } = {}
		for _, piece in FaceKitPieces :: { [string]: FaceKitPieces.Piece } do
			inKit[piece.group] = true
		end
		for hairId, standIn in BodyLooks.hairStandIn do
			local ok = ClassLooks.hairById[hairId] ~= nil
				and BodyLooks.hairs[hairId] == nil
				and BodyLooks.hairs[standIn] ~= nil
				and inKit[hairId] == true
			expect(`{hairId} {ok}`).toBe(`{hairId} true`)
		end
	end)

	-- hair fixes 2026-10-31 (tester: "all hairstyles except 7, 9 and 12 are poorly made")
	it("maps every Roblox hairstyle to a creator hairstyle, each Roblox hair once", function()
		local seen: { [number]: string } = {}
		for hairId, def in BodyLooks.hairs do
			expect(`{hairId} {ClassLooks.hairById[hairId] ~= nil}`).toBe(`{hairId} true`)
			expect(`{hairId} {seen[def.id] or "-"}`).toBe(`{hairId} -`)
			seen[def.id] = hairId
			-- a texture that is not light has its colour, a light one is tinted as it is
			local toned = def.tone ~= nil and string.match(def.tone, "^#%x%x%x%x%x%x$") ~= nil
			expect(`{hairId} {toned}`).toBe(`{hairId} {not def.light}`)
		end
		local count = 0
		for _ in BodyLooks.hairs do
			count += 1
		end
		for _ in BodyLooks.hairStandIn do
			count += 1
		end
		expect(count).toBe(#CharacterLook.choices("hair") - 1)
	end)
end)

describe("Creator looks (W10)", function()
	it("turns every S132 save into a valid look that keeps its meaning", function()
		for legacy, pair in ClassLooks.LEGACY_HAIRS do
			-- an old id is no hairstyle of today; the hairstyle it points at is, and offers the colour it gives
			expect(`{legacy} {ClassLooks.hairById[legacy] == nil} {ClassLooks.hairById[pair[1]] ~= nil}`).toBe(
				`{legacy} true true`
			)
			-- (block body 2026-11-01: every hairstyle is a rigid classic one with its own colour, a save's colour it does
			-- not reach becomes the nearest it offers)
			local color = CharacterLook.fitHairColor(pair[1], pair[2] or ClassLooks.DEFAULT_LOOK.hairColor :: string)
			expect(`{legacy} {table.find(CharacterLook.hairColors(pair[1]), color) ~= nil}`).toBe(`{legacy} true`)
			for _, face in ClassLooks.FACES do
				local look = CharacterLook.normalize({ face = face.id, skin = "skin_3", hair = legacy }) :: any
				expect(CharacterLook.isValid(look)).toBe(true)
				expect(`{legacy} {look.hair} {look.hairColor}`).toBe(`{legacy} {pair[1]} {color}`)
				expect(look.beard).toBe(face.legacyBeard or "beard_none")
				expect(look.paint).toBe(face.legacyPaint or "paint_none")
			end
		end
		-- a W10 save keeps its own beard even on the old bearded face
		local own = CharacterLook.normalize({
			face = "face_bearded",
			skin = "skin_1",
			hair = "hair_long",
			beard = "beard_none",
		})
		expect((own :: any).beard).toBe("beard_none")
	end)

	it(
		"hair fixes 2026-10-31: a removed or renamed hairstyle keeps the save's colour, or the nearest it offers",
		function()
			for old, now in { hair_curly = "hair_fringe", hair_bangs = "hair_bob", hair_swept = "hair_short" } do
				for _, c in ClassLooks.HAIR_COLORS do
					local look =
						CharacterLook.normalize({ face = "face_calm", skin = "skin_2", hair = old, hairColor = c.id })
					local kept = CharacterLook.fitHairColor(now, c.id)
					expect(`{old} {c.id} {look.hair} {look.hairColor}`).toBe(`{old} {c.id} {now} {kept}`)
					if table.find(CharacterLook.hairColors(now), c.id) then
						expect(kept).toBe(c.id)
					end
				end
			end
		end
	)

	it("hair fixes 2026-10-31: toned Roblox hairs reach only some colours, a save gets the nearest", function()
		-- a light texture takes every colour (block body 2026-11-01: every hairstyle is a toned classic one, the brown
		-- ones offer the browns and reds, the golden ones reach dark blond)
		for id, def in BodyLooks.hairs do
			if def.light then
				expect(`{id} {#CharacterLook.textureHairColors(id)}`).toBe(`{id} {#ClassLooks.HAIR_COLORS}`)
			end
		end
		for _, id in { "hair_short", "hair_fringe", "hair_bob", "hair_long", "hair_ponytail" } do
			expect(`{id} {table.find(CharacterLook.textureHairColors(id), "hc_chestnut") ~= nil}`).toBe(`{id} true`)
		end
		expect(table.find(CharacterLook.textureHairColors("hair_slicked"), "hc_darkblond") ~= nil).toBe(true)
		expect(#CharacterLook.textureHairColors("hair_shaved")).toBe(#ClassLooks.HAIR_COLORS)
		-- every range keeps black and is in the palette's order
		for _, hair in ClassLooks.HAIRS do
			local offered = CharacterLook.textureHairColors(hair.id)
			expect(`{hair.id} {offered[1]}`).toBe(`{hair.id} hc_black`)
			local last = 0
			for _, id in offered do
				local at = 0
				for i, c in ClassLooks.HAIR_COLORS do
					if c.id == id then
						at = i
					end
				end
				expect(`{hair.id} {id} {at > last}`).toBe(`{hair.id} {id} true`)
				last = at
			end
		end
		-- Belle Of Belfast (red): the reds and browns, no blond, grey or white
		local braid = CharacterLook.textureHairColors("hair_braid")
		for _, id in { "hc_black", "hc_brown", "hc_auburn", "hc_red" } do
			expect(`{id} {table.find(braid, id) ~= nil}`).toBe(`{id} true`)
		end
		for _, id in { "hc_blond", "hc_paleblond", "hc_grey", "hc_white" } do
			expect(`{id} {table.find(braid, id) ~= nil}`).toBe(`{id} false`)
		end
		-- the blue-black side ponytail stays black, the red-brown charmer stops before the blonds, the golden straight
		-- hair reaches dark blond but not the pale colours, the pastel bun takes the whole palette
		expect(table.find(CharacterLook.textureHairColors("hair_sidetail"), "hc_brown") ~= nil).toBe(false)
		expect(table.find(CharacterLook.textureHairColors("hair_charmer"), "hc_chestnut") ~= nil).toBe(true)
		expect(table.find(CharacterLook.textureHairColors("hair_charmer"), "hc_blond") ~= nil).toBe(false)
		expect(table.find(CharacterLook.textureHairColors("hair_straight"), "hc_darkblond") ~= nil).toBe(true)
		expect(table.find(CharacterLook.textureHairColors("hair_straight"), "hc_white") ~= nil).toBe(false)
		expect(#CharacterLook.textureHairColors("hair_bun")).toBe(#ClassLooks.HAIR_COLORS)
		-- a colour a hairstyle does not offer: the nearest one, never a different hairstyle; a client may not send it
		expect(CharacterLook.nearestHairColor(braid, "hc_red")).toBe("hc_red")
		expect(CharacterLook.nearestHairColor(braid, "hc_blond")).toBe("hc_chestnut")
		expect(CharacterLook.nearestHairColor(braid, "hc_grey")).toBe("hc_dark")
		expect(CharacterLook.nearestHairColor(CharacterLook.textureHairColors("hair_sidetail"), "hc_brown")).toBe(
			"hc_black"
		)
	end)

	it("owner 2026-12-08 night: the face kit's hairstyles take every hair colour", function()
		expect(BodyLooks.kitHair).toBe(true)
		for _, hair in ClassLooks.HAIRS do
			local offered = CharacterLook.hairColors(hair.id)
			expect(`{hair.id} {#offered}`).toBe(`{hair.id} {#ClassLooks.HAIR_COLORS}`)
			for i, c in ClassLooks.HAIR_COLORS do
				expect(`{hair.id} {offered[i]}`).toBe(`{hair.id} {c.id}`)
			end
		end
		-- a colour the old red braid did not reach stays, and a client may send it
		local look = CharacterLook.normalize({
			face = "face_calm",
			skin = "skin_2",
			hair = "hair_braid",
			hairColor = "hc_white",
		})
		expect(`{look.hair} {look.hairColor}`).toBe("hair_braid hc_white")
		expect(CharacterLook.isValid(look)).toBe(true)
		expect(CharacterLook.fitHairColor("hair_sidetail", "hc_paleblond")).toBe("hc_paleblond")
		-- an unknown colour falls back to the first of the palette
		expect(CharacterLook.fitHairColor("hair_bun", "hc_nope")).toBe("hc_black")
	end)

	it("random looks are always valid, with natural skin tones", function()
		local rng = Rng.new(7)
		for _ = 1, 500 do
			local look = CharacterLook.random(function()
				return rng:next()
			end)
			expect(CharacterLook.isValid(look)).toBe(true)
			local i = table.find(
				(function()
					local ids = {}
					for _, s in ClassLooks.SKINS do
						table.insert(ids, s.id)
					end
					return ids
				end)(),
				look.skin
			)
			expect(i ~= nil and i <= CharacterLook.NATURAL_SKINS).toBe(true)
		end
		-- the extremes of the roll stay in range
		expect(CharacterLook.isValid(CharacterLook.random(function()
			return 0
		end))).toBe(true)
		expect(CharacterLook.isValid(CharacterLook.random(function()
			return 0.999999
		end))).toBe(true)
	end)

	it("resolves the face, the brows, the build and the paint", function()
		local look = CharacterLook.normalize({
			face = "face_young",
			skin = "skin_ash",
			hair = "hair_braid",
			hairColor = "hc_white",
			brows = "brows_3",
			beard = "beard_goatee",
			build = "build_strong",
			paint = "paint_rune",
			paintColor = "pc_woad",
			eyes = "ec_blue",
		})
		local spec = CharacterLook.resolve({ classId = "Mage", look = look, robloxAvatar = false })
		local face = spec.face :: CharacterLook.FaceSpec
		expect(face.head).toBe(BodyLooks.heads.face_young.head)
		expect(face.browsId).toBe(BodyLooks.brows.brows_3)
		expect(face.beard).toBe("beard_goatee")
		expect(face.paintColor).toBe(ClassLooks.paintColorById.pc_woad.color)
		expect(face.eyes).toBe(ClassLooks.eyeColorById.ec_blue.color)
		local plain =
			CharacterLook.resolve({ classId = "Mage", look = CharacterLook.normalize(nil), robloxAvatar = false })
		expect((plain.face :: CharacterLook.FaceSpec).eyes).toBe(ClassLooks.eyeColorById.ec_brown.color)
		expect(spec.build.width).toBe(BodyLooks.builds.build_strong.width)
		local other =
			CharacterLook.resolve({ classId = "Mage", look = CharacterLook.normalize(nil), robloxAvatar = false })
		expect(spec.catalogKey ~= other.catalogKey).toBe(true)
		local avatar = CharacterLook.resolve({ classId = "Mage", look = look, robloxAvatar = true })
		expect(avatar.build.width).toBe(1)
	end)
end)

describe("Hair tint (W09)", function()
	it("tints a light texture, lifted toward white, less for dark colours (black reads black)", function()
		local mode, tint = HairTint.plan("#FFFFFF", true)
		expect(mode).toBe("texture")
		expect(math.abs(tint[1] - 1) < 1e-9).toBe(true)
		local _, blond = HairTint.plan("#C9A86A", true)
		local r = HairTint.channels("#C9A86A")
		expect(math.abs(blond[1] - (r + (1 - r) * HairTint.LIFT)) < 1e-9).toBe(true)
		local _, black = HairTint.plan("#000000", true)
		expect(black[1]).toBe(0)
		local _, raven = HairTint.plan("#141210", true)
		local rr = HairTint.channels("#141210")
		expect(raven[1] > rr and raven[1] < rr + (1 - rr) * HairTint.LIFT * 0.5).toBe(true)
	end)

	it("keeps a black texture for dark colours, the plain colour for light ones", function()
		local dark, keep = HairTint.plan("#1E1A18", false)
		expect(dark).toBe("texture")
		expect(keep[1]).toBe(1)
		local light, plain = HairTint.plan("#E8E4DA", false)
		expect(light).toBe("flat")
		expect(math.abs(plain[1] - 0xE8 / 255) < 1e-9).toBe(true)
	end)

	it("every creator hair colour gets a plan", function()
		for _, hair in ClassLooks.HAIRS do
			local def = BodyLooks.hairs[hair.id]
			for _, c in ClassLooks.HAIR_COLORS do
				local mode = HairTint.plan(c.color, if def then def.light else false, def and def.tone)
				expect(mode == "texture" or mode == "flat").toBe(true)
			end
		end
	end)

	it("hair fixes 2026-10-31: nudges a toned texture to the colour's hue and never goes flat", function()
		local function close(a: number, b: number): boolean
			return math.abs(a - b) < 1e-6
		end
		-- a colour darker than the texture: exactly the colour (texture times tint)
		local mode, t = HairTint.plan("#4A3020", false, "#9A4526")
		expect(mode).toBe("texture")
		local r, g, b = HairTint.channels("#4A3020")
		local tr, tg, tb = HairTint.channels("#9A4526")
		expect(close(t[1] * tr, r) and close(t[2] * tg, g) and close(t[3] * tb, b)).toBe(true)
		expect(HairTint.reach("#4A3020", "#9A4526") <= 1).toBe(true)
		-- a brighter one: the same hue, the brightest channel of the tint at 1
		for _, hex in { "#E8E4DA", "#C9A86A", "#9A9690" } do
			local n = HairTint.nudge(hex, "#2B2724")
			expect(close(math.max(n[1], n[2], n[3]), 1)).toBe(true)
			local cr, cg = HairTint.channels(hex)
			local kr, kg = HairTint.channels("#2B2724")
			expect(close((n[1] * kr) / (n[2] * kg), cr / cg)).toBe(true)
		end
		-- every colour a toned Roblox hair offers keeps at least 1 / REACH of its brightness
		for hairId, def in BodyLooks.hairs do
			for _, id in CharacterLook.textureHairColors(hairId) do
				local c = ClassLooks.hairColorById[id].color :: string
				local ok = def.tone == nil or HairTint.reach(c, def.tone) <= HairTint.REACH
				expect(`{hairId} {id} {ok}`).toBe(`{hairId} {id} true`)
			end
		end
	end)
end)

describe("Body editor (owner 2026-12-07; 2026-12-08: seven sliders, finer and wider)", function()
	local Localization = {
		pl = require("../src/shared/Data/Localization/pl"),
		en = require("../src/shared/Data/Localization/en"),
	}
	local steps = BodyLooks.BODY_STEPS
	local function code(...: number): string
		local parts = {}
		for i, n in { ... } do
			parts[i] = tostring(n)
		end
		return table.concat(parts, ",")
	end

	it("has seven sliders, one-sided shape scales last", function()
		expect(#BodyLooks.sliders).toBe(7)
		local keys = {}
		for i, slider in BodyLooks.sliders do
			keys[i] = slider.key
		end
		expect(table.concat(keys, ",")).toBe("height,width,depth,head,proportion,bodyType,slender")
		expect(CharacterLook.BODY_DEFAULT).toBe("0,0,0,0,0,0,0")
		expect(`{BodyLooks.sliders[6].min} {BodyLooks.sliders[7].min}`).toBe("0 0")
	end)

	it("gives an old look without a body the standard body", function()
		local look = CharacterLook.normalize({ face = "face_calm", skin = "skin_4", hair = "hair_short" }) :: any
		expect(look.body).toBe(CharacterLook.BODY_DEFAULT)
		local scales = CharacterLook.bodyScales(look.body)
		expect(`{scales.height} {scales.width} {scales.depth} {scales.head} {scales.bodyType} {scales.slender}`).toBe(
			"1 1 1 1 0 0"
		)
		expect(CharacterLook.normalize(ClassLooks.DEFAULT_LOOK).body).toBe(CharacterLook.BODY_DEFAULT)
		expect(CharacterLook.isValid(ClassLooks.DEFAULT_LOOK)).toBe(true)
	end)

	it("sanitizes a body code: malformed is standard, numbers rounded and clamped to each slider", function()
		expect(CharacterLook.bodyCode(CharacterLook.bodyNotches("1,2,3,4,5,6,7"))).toBe("1,2,3,4,5,6,7")
		expect(CharacterLook.bodyCode(CharacterLook.bodyNotches(`99,-99,2.6,-0.4,x,-5,50`))).toBe(
			code(steps, -steps, 3, 0, 0, 0, steps)
		)
		expect(CharacterLook.bodyCode(CharacterLook.bodyNotches("1,2,3"))).toBe(CharacterLook.BODY_DEFAULT)
		expect(CharacterLook.bodyCode(CharacterLook.bodyNotches("1,2,3,4,5,6"))).toBe(CharacterLook.BODY_DEFAULT)
		expect(CharacterLook.bodyCode(CharacterLook.bodyNotches(42))).toBe(CharacterLook.BODY_DEFAULT)
		expect(CharacterLook.bodyCode(CharacterLook.bodyNotches(string.rep("1,", 40) .. "1"))).toBe(
			CharacterLook.BODY_DEFAULT
		)
		expect(CharacterLook.bodyCode(CharacterLook.bodyNotches("nan,inf,-inf,0,0,0,0"))).toBe(
			CharacterLook.BODY_DEFAULT
		)
		local normalized = CharacterLook.normalize({ face = "face_calm", body = "50,0,0,0,0,0,0" }) :: any
		expect(normalized.body).toBe(code(steps, 0, 0, 0, 0, 0, 0))
	end)

	it("turns a five-notch code from before 2026-12-08 into the same scales, to the nearest notch", function()
		local legacy = BodyLooks.LEGACY_BODY
		local keys = { "height", "width", "depth", "head" }
		local cases = { "0,0,0,0,0", "10,-10,10,-10,10", "-10,10,-10,10,-10", "3,-7,2,5,-4", "1,2,3,4,5" }
		for _, old in cases do
			local new = CharacterLook.normalize({ face = "face_calm", body = old }) :: any
			expect(`{old} {#string.split(new.body, ",")}`).toBe(`{old} 7`)
			local scales = CharacterLook.bodyScales(new.body)
			local fields = string.split(old, ",")
			for i, key in keys do
				local was = 1 + tonumber(fields[i]) :: number * legacy.ranges[i] / legacy.steps
				local slack = BodyLooks.sliders[i].range / steps / 2 + 1e-9
				if key ~= "height" and key ~= "head" then
					-- width and depth carry the proportion too (and stay inside the limits)
					local proportion = 1 + tonumber(fields[5]) :: number * legacy.ranges[5] / legacy.steps
					was *= proportion
					slack = slack * 2 + BodyLooks.sliders[5].range / steps
				end
				local close = math.abs(((scales :: any)[key] :: number) - was) <= slack
				expect(`{old} {key} {close}`).toBe(`{old} {key} true`)
			end
			expect(`{old} {scales.bodyType} {scales.slender}`).toBe(`{old} 0 0`)
			-- normalizing again changes nothing
			expect(CharacterLook.normalize(new).body).toBe(new.body)
		end
		-- 1% width notches: an old width or depth notch is the same notch today
		expect(CharacterLook.normalize({ face = "face_calm", body = "0,-10,7,0,0" }).body).toBe("0,-10,7,0,0,0,0")
	end)

	it("lets a client send only a well-formed body inside each slider", function()
		local function valid(body: any): boolean
			local look = table.clone(ClassLooks.DEFAULT_LOOK) :: any
			look.body = body
			return (CharacterLook.isValid(look))
		end
		expect(valid(nil)).toBe(true)
		expect(valid("0,0,0,0,0,0,0")).toBe(true)
		expect(valid(code(steps, -3, 0, 1, -steps, 0, steps))).toBe(true)
		expect(valid(code(steps + 1, 0, 0, 0, 0, 0, 0))).toBe(false)
		expect(valid("0,0,0,0,0,-1,0")).toBe(false) -- the shape scales are one-sided
		expect(valid(code(0, 0, 0, 0, 0, 0, steps + 1))).toBe(false)
		expect(valid("1.5,0,0,0,0,0,0")).toBe(false)
		expect(valid("0,0,0,0,0")).toBe(false) -- an old code only comes from a save
		expect(valid("a,b,c,d,e,f,g")).toBe(false)
		expect(valid(5)).toBe(false)
	end)

	it("keeps the scales inside the fair ranges", function()
		local top = CharacterLook.bodyScales(code(steps, steps, steps, steps, steps, steps, steps))
		local bottom = CharacterLook.bodyScales(code(-steps, -steps, -steps, -steps, -steps, 0, 0))
		expect(top.height <= 1.15 + 1e-9 and bottom.height >= 0.85 - 1e-9).toBe(true)
		expect(top.head <= 1.15 + 1e-9 and bottom.head >= 0.85 - 1e-9).toBe(true)
		expect(top.width).toBe(BodyLooks.limits.width[2])
		expect(bottom.depth).toBe(BodyLooks.limits.depth[1])
		expect(`{top.bodyType} {top.slender} {bottom.bodyType} {bottom.slender}`).toBe("1 1 0 0")
		local tall = CharacterLook.bodyScales(code(steps, 0, 0, 0, 0, 0, 0))
		expect(tall.height).toBe(1 + BodyLooks.sliders[1].range)
		local half = CharacterLook.bodyScales(code(0, 0, 0, 0, 0, steps / 2, steps))
		expect(`{half.bodyType} {half.slender}`).toBe("0.5 1")
	end)

	it("moves the body with three sliders: the build is the width and the depth together", function()
		expect(CharacterLook.bodySlider(CharacterLook.BODY_DEFAULT, "height")).toBe(0)
		expect(CharacterLook.withBodySlider(CharacterLook.BODY_DEFAULT, "height", 7)).toBe("7,0,0,0,0,0,0")
		expect(CharacterLook.withBodySlider("3,0,0,0,0,0,0", "head", -4)).toBe("3,0,0,-4,0,0,0")
		expect(CharacterLook.withBodySlider("3,0,0,-4,0,0,0", "build", 9)).toBe("3,9,9,-4,0,0,0")
		expect(CharacterLook.bodySlider("3,9,9,-4,0,0,0", "build")).toBe(9)
		-- a silhouette keeps what no slider shows until the build is moved
		local slim = CharacterLook.bodyCode({ 3, -10, -8, 0, -8, 6, 12 })
		expect(CharacterLook.withBodySlider(slim, "height", 5)).toBe("5,-10,-8,0,-8,6,12")
		expect(CharacterLook.withBodySlider(slim, "build", 2)).toBe("3,2,2,0,0,0,0")
		-- its build shows as the middle of the width and the depth it really has
		local scales = CharacterLook.bodyScales(slim)
		local middle = ((scales.width + scales.depth) / 2 - 1) * steps / 0.2
		expect(math.abs(CharacterLook.bodySlider(slim, "build") - middle) <= 0.5).toBe(true)
		for _, key in CharacterLook.BODY_SLIDERS do
			for _, notch in { -steps, -3, 0, 11, steps } do
				local body = CharacterLook.withBodySlider(slim, key, notch)
				expect(`{key} {notch} {CharacterLook.bodySlider(body, key)}`).toBe(`{key} {notch} {notch}`)
				expect(CharacterLook.bodyValid(body)).toBe(true)
			end
		end
	end)

	it("folds an old build into the notches with the same scales", function()
		for id, build in BodyLooks.builds do
			local look = CharacterLook.normalize({ face = "face_calm", build = id }) :: any
			expect(look.build).toBe(ClassLooks.DEFAULT_LOOK.build)
			local scales = CharacterLook.bodyScales(look.body)
			expect(`{id} {scales.width} {scales.depth}`).toBe(`{id} {build.width} {build.depth}`)
			-- normalizing again changes nothing
			expect(CharacterLook.normalize(look).body).toBe(look.body)
		end
		local strong = CharacterLook.normalize({ face = "face_calm", build = "build_strong" })
		local same = CharacterLook.normalize({ face = "face_calm", body = strong.body })
		expect(CharacterLook.same(strong, same)).toBe(true)
	end)

	it("tells looks with another body apart and re-applies the description", function()
		local a = CharacterLook.normalize(nil) :: any
		local b = table.clone(a)
		b.body = "4,0,0,0,0,0,0"
		expect(CharacterLook.same(a, b)).toBe(false)
		local specA = CharacterLook.resolve({ classId = "Warrior", look = a, robloxAvatar = false })
		local specB = CharacterLook.resolve({ classId = "Warrior", look = b, robloxAvatar = false })
		expect(specB.build.height > 1).toBe(true)
		expect(specA.catalogKey ~= specB.catalogKey).toBe(true)
		-- the shape scales re-apply it too
		local c = table.clone(a)
		c.body = code(0, 0, 0, 0, 0, 10, 0)
		local specC = CharacterLook.resolve({ classId = "Warrior", look = c, robloxAvatar = false })
		expect(specC.build.bodyType).toBe(0.5)
		expect(specA.catalogKey ~= specC.catalogKey).toBe(true)
		local avatar = CharacterLook.resolve({ classId = "Warrior", look = c, robloxAvatar = true })
		expect(`{avatar.build.height} {avatar.build.head} {avatar.build.bodyType} {avatar.build.slender}`).toBe(
			"1 1 0 0"
		)
	end)

	it("has valid presets with names in both languages", function()
		local seen: { [string]: boolean } = {}
		for _, preset in BodyLooks.presets do
			expect(seen[preset.id] == nil).toBe(true)
			seen[preset.id] = true
			expect(#preset.notches).toBe(#BodyLooks.sliders)
			local presetCode = CharacterLook.bodyCode(preset.notches)
			expect(`{preset.id} {presetCode}`).toBe(`{preset.id} {table.concat(preset.notches, ",")}`)
			local look = table.clone(ClassLooks.DEFAULT_LOOK) :: any
			look.body = presetCode
			expect(CharacterLook.isValid(look)).toBe(true)
			for _, lang in { "pl", "en" } do
				expect(`{lang} {preset.id} {type((Localization :: any)[lang][`look.body.{preset.id}`])}`).toBe(
					`{lang} {preset.id} string`
				)
			end
		end
		for _, key in CharacterLook.BODY_SLIDERS do
			for _, lang in { "pl", "en" } do
				expect(`{lang} {key} {type((Localization :: any)[lang][`look.row.body.{key}`])}`).toBe(
					`{lang} {key} string`
				)
			end
		end
	end)

	it("keeps a random look's body inside the range", function()
		local rng = Rng.new(7)
		for _ = 1, 50 do
			local look = CharacterLook.random(function()
				return rng:next()
			end)
			expect(CharacterLook.isValid(look)).toBe(true)
		end
	end)
end)
