--!strict
-- Owner 2026-12-07: Blender class kits (Data/ClassKits, Data/ClassKitPieces, Logic/ClassKit).

local ClassKit = require("../src/shared/Logic/ClassKit")
local ClassKitPieces = require("../src/shared/Data/ClassKitPieces")
local ClassKits = require("../src/shared/Data/ClassKits")
local ClassLooks = require("../src/shared/Data/ClassLooks")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("class kits", function()
	it("every class outfit kit is listed", function()
		for class, look in ClassLooks.classes do
			local kit = look.outfit.kit
			if kit then
				expect(ClassKit.known(kit)).toBe(true)
			end
			expect(class ~= "").toBe(true)
		end
	end)

	it("every piece sits on a block part and has a colour role", function()
		for kit, pieces in ClassKitPieces do
			local count = 0
			for name, piece in pieces do
				count += 1
				expect(ClassKits.REST[piece.attach] ~= nil).toBe(true)
				expect(ClassKits.ROLES[piece.role] ~= nil).toBe(true)
				expect(string.find(name, "%.%d+$") == nil).toBe(true)
			end
			expect(count > 10).toBe(true)
			expect(kit ~= "").toBe(true)
		end
	end)

	it("left and right pieces come in pairs on mirrored parts", function()
		for _, pieces in ClassKitPieces do
			for name, piece in pieces do
				local base = string.match(name, "^(.*)_R$")
				if base then
					local left = pieces[base .. "_L"]
					expect(left ~= nil).toBe(true)
					if left then
						expect(left.attach).toBe((string.gsub(piece.attach, "^Right", "Left")))
					end
				end
			end
		end
	end)

	it("piece names survive the importer's numeric suffix", function()
		for kit, pieces in ClassKitPieces do
			for name in pieces do
				expect(ClassKit.piece(kit, name .. ".003")).toBe(pieces[name])
			end
		end
		expect(ClassKit.piece("kit_none", "x")).toBe(nil)
	end)

	it("colours every role from the outfit, shading towards black and white", function()
		local colors = ClassKit.colors({ main = "#806040", second = "#204060", trim = "#C0C0C0" })
		for role in ClassKits.ROLES do
			expect(colors[role] ~= nil).toBe(true)
		end
		expect(colors.cloth2).toBe("#806040")
		expect(ClassKit.shade("#808080", -1)).toBe("#000000")
		expect(ClassKit.shade("#808080", 1)).toBe("#FFFFFF")
		expect(ClassKit.shade("#808080", 0.5)).toBe("#C0C0C0")
	end)

	it("every wardrobe class outfit wears a known kit of its own class", function()
		local count = 0
		for _, def in Cosmetics.list do
			local e = def :: any
			if def.kind == "outfit" and e.outfit and e.class then
				local kit = e.outfit.kit
				expect(ClassKit.known(kit)).toBe(true)
				local prefix = ({ Warrior = "w", Cleric = "c", Hunter = "h", Mage = "m" })[e.class]
				local first = next(ClassKitPieces[kit]) :: string
				expect(string.sub(first, 1, 1)).toBe(prefix)
				count += 1
			end
		end
		expect(count >= 20).toBe(true)
	end)

	it("a kit with a piece on the head covers the hair: the NPC hats and hoods, no class kit", function()
		local npc = 0
		local headed = 0
		for kit in ClassKitPieces do
			if string.sub(kit, 1, 4) == "npc_" then
				npc += 1
				expect({ kit, ClassKit.coversHair(kit) }).toEqual({ kit, true })
			elseif string.sub(kit, 1, 7) == "kit_lc_" then
				-- owner 2026-12-12: the pattern sheet's outfits may wear a helm, a hat or a hood up (tools/layered)
				if ClassKit.coversHair(kit) then
					headed += 1
				end
			elseif string.sub(kit, 1, 4) == "kit_" then
				expect({ kit, ClassKit.coversHair(kit) }).toEqual({ kit, false })
			end
		end
		expect(npc >= 8).toBe(true)
		expect(headed >= 1).toBe(true)
		expect(ClassKit.coversHair(nil)).toBe(false)
		expect(ClassKit.coversHair("kit_none")).toBe(false)
	end)
	it("owner's review 2026-12-08: lifts the hats of kits that wear one, never more than a brow's height", function()
		for kit, lift in ClassKits.HAT_LIFT do
			expect(`{kit} {ClassKit.coversHair(kit)}`).toBe(`{kit} true`)
			expect(`{kit} {lift > 0 and lift <= 0.4}`).toBe(`{kit} true`)
		end
	end)

	it("2026-12-30: an open hat keeps the hair of a sculpted head, a hood and a mail coif hide it", function()
		for kit in ClassKits.HAIR_UNDER do
			expect(`{kit} {ClassKit.coversHair(kit)}`).toBe(`{kit} true`)
		end
		for from, to in ClassKits.HAIR_UNDER_SWAP do
			expect(`{from} {ClassLooks.hairById[from] ~= nil} {ClassLooks.hairById[to] ~= nil}`).toBe(
				`{from} true true`
			)
		end
		expect(ClassKit.hairUnder("npc_worker", "hair_short")).toBe("hair_short")
		expect(ClassKit.hairUnder("npc_dress", "hair_bun")).toBe("hair_bob")
		expect(ClassKit.hairUnder("npc_monk", "hair_short")).toBeNil()
		expect(ClassKit.hairUnder("npc_guard", "hair_short")).toBeNil()
		expect(ClassKit.hairUnder(nil, "hair_short")).toBeNil()
	end)

	it("2026-12-29: closes the open top of head pieces only", function()
		for name, cap in ClassKits.CAP do
			local attach = nil
			for _, pieces in ClassKitPieces do
				attach = attach or (pieces[name] and pieces[name].attach)
			end
			expect(`{name} {attach} {#cap.size}`).toBe(`{name} Head 3`)
		end
	end)

	it("Studio review 2026-12-09: recolours only kit pieces, into known roles", function()
		for name, role in ClassKits.RECOLOR do
			local found = false
			for _, pieces in ClassKitPieces do
				if pieces[name] then
					found = true
				end
			end
			expect(`{name} {found} {ClassKits.ROLES[role] ~= nil}`).toBe(`{name} true true`)
		end
	end)

	-- Figures of the block body: the UpperTorso 1.6 high (shoulders 0.8 over its centre), the head 1.2.
	it("Studio review 2026-12-09: a collar keeps the modelled height over the shoulders on a bigger torso", function()
		-- a fur collar round the neck, its top 0.3 over the shoulders as modelled
		local function collar(grow: number): ClassKit.Box
			return { x = 0, y = 0.85 * grow, z = 0, hx = 0.9 * grow, hy = 0.25 * grow, hz = 0.6 * grow }
		end
		expect(ClassKit.neckDrop(collar(1), 1.1, 0.8, 0.8, 1)).toBe(0)
		-- the torso 1.3 times as big, the head as modelled: the collar would stand 0.39 over the shoulders, comes to 0.3
		local drop = ClassKit.neckDrop(collar(1.3), 1.1, 0.8, 0.8 * 1.3, 1)
		expect(math.abs(drop - 0.09) < 1e-6).toBe(true)
		-- a head grown as much keeps the collar where it was grown
		expect(math.abs(ClassKit.neckDrop(collar(1.3), 1.1, 0.8, 0.8 * 1.3, 1.3)) < 1e-6).toBe(true)
		-- a smaller torso never lifts it
		expect(ClassKit.neckDrop(collar(0.8), 1.1, 0.8, 0.8 * 0.8, 1)).toBe(0)
	end)

	it("owner 2026-12-08: a patch hides pieces of its own kit and adds groups the parts kit has", function()
		local parts = ClassKitPieces[ClassKits.PARTS]
		expect(parts ~= nil).toBe(true)
		local count = 0
		for kit, patch in ClassKits.PATCH do
			count += 1
			expect(ClassKit.known(kit)).toBe(true)
			for _, name in patch.hide do
				expect(`{kit} {name} {ClassKitPieces[kit][name] ~= nil}`).toBe(`{kit} {name} true`)
			end
			for _, group in patch.add do
				local found = 0
				for name in parts do
					if string.sub(name, 1, #group + 1) == group .. "-" then
						found += 1
					end
				end
				expect(`{group} {found >= 3}`).toBe(`{group} true`)
			end
		end
		expect(count >= 2).toBe(true)
		-- the parts are worn only through a patch: never on the head (no hair goes under them)
		expect(ClassKit.coversHair(ClassKits.PARTS)).toBe(false)
	end)

	it("Studio review 2026-12-09: lowers or moves only kit pieces, by less than a hand's breadth", function()
		for name, fit in ClassKits.FIT do
			local found = false
			for _, pieces in ClassKitPieces do
				if pieces[name] then
					found = true
				end
			end
			local drop, squash, depth = fit.drop or 0, fit.squash or 1, fit.depth or 1
			local nudged = true
			for _, v in fit.nudge or {} do
				nudged = nudged and math.abs(v) <= 0.35
			end
			expect(`{name} {found} {drop >= 0 and drop <= 0.35} {squash >= 0.3 and squash <= 1} {nudged}`).toBe(
				`{name} true true true true`
			)
			expect(`{name} {depth >= 0.3 and depth <= 1}`).toBe(`{name} true`)
		end
	end)

	it("Studio review 2026-12-09: pauldrons, capes and pieces under the shoulders keep their seat", function()
		local pauldron = { x = 1.1, y = 1.04, z = 0, hx = 0.45, hy = 0.39, hz = 0.6 }
		expect(ClassKit.neckDrop(pauldron, 1.1, 0.8, 1.04, 1)).toBe(0)
		local cape = { x = 0, y = 0.9, z = 0.6, hx = 1.1, hy = 0.4, hz = 0.12 }
		expect(ClassKit.neckDrop(cape, 1.0, 0.8, 1.04, 1)).toBe(0)
		local chest = { x = 0, y = 0.4, z = -0.4, hx = 0.9, hy = 0.5, hz = 0.2 }
		expect(ClassKit.neckDrop(chest, 0.7, 0.8, 1.04, 1)).toBe(0)
	end)

	it(
		"Studio round 8 (2026-12-09): a robe's tube widens its leg for the hanging panels, narrower at the top",
		function()
			local function near(a: number, b: number): boolean
				return math.abs(a - b) < 0.02
			end
			-- the mage's thigh tube on the right thigh (kit y -0.61..-1.99, centre x 0.545, half size 0.785 at its bottom;
			-- the thigh 1.2 long, its centre at kit y -1.35): 0.70 round the hip, 0.785 at the knee
			local tube = { x = 0.045, y = 0.05, z = 0, hx = 0.785, hy = 0.69, hz = 0.785 }
			local top, bottom = ClassKit.legReach(tube, 0.6)
			assert(top and bottom, "the tube reaches both ends")
			expect(near(top.z, 0.69) and near(bottom.z, 0.785)).toBe(true)
			expect(near(bottom.x, 0.83)).toBe(true)
			-- a band at the bottom of the shin (the hem) widens only the bottom end
			local hem = { x = 0, y = -0.75, z = 0, hx = 0.93, hy = 0.05, hz = 0.91 }
			local hemTop, hemBottom = ClassKit.legReach(hem, 0.6)
			expect(hemTop == nil and hemBottom ~= nil).toBe(true)
			-- a knee pad in the middle counts whole at both ends
			local pad = { x = 0, y = 0, z = -0.1, hx = 0.4, hy = 0.15, hz = 0.5 }
			local padTop, padBottom = ClassKit.legReach(pad, 0.6)
			assert(padTop and padBottom, "the pad counts at both ends")
			expect(near(padTop.z, 0.6) and near(padBottom.z, 0.6)).toBe(true)
			-- 2026-12-12: the pad (0.6 in front of the axis, 0.4 behind) is as deep behind as it reaches there
			expect(near(padTop.back, 0.4) and near(padBottom.back, 0.4)).toBe(true)
			-- a tasset on the front of the thigh widens it only in front (a cape behind stays on the leg's back)
			local tasset = { x = 0.1, y = 0.1, z = -0.55, hx = 0.55, hy = 0.4, hz = 0.12 }
			local tTop = ClassKit.legReach(tasset, 0.6)
			assert(tTop, "the tasset reaches the hip")
			expect(near(tTop.z, 0.67 - 0.064) and tTop.back == 0).toBe(true) -- tapered 0.8 up from its bottom
			expect(near(top.back, top.z)).toBe(true) -- a tube round the leg: as deep behind as in front
			-- 2026-12-09: the tube on the shin reaching 0.3 past the ankle lengthens the shin for the panels
			local shinTube = { x = 0, y = -0.15, z = 0, hx = 0.9, hy = 0.75, hz = 0.9 }
			expect(near(ClassKit.legPast(shinTube, 0.6), 0.3)).toBe(true)
			expect(ClassKit.legPast(pad, 0.6)).toBe(0)
		end
	)

	it("2026-12-09: a fold segment's name gives its piece and segment, the kit's group", function()
		expect(ClassKit.foldGroup("kit_mage_warlock")).toBe("fold_mage_warlock")
		local piece, k = ClassKit.foldOf("fold_mage_warlock-mw_tabard_b_det_gold_1")
		expect(piece).toBe("mw_tabard_b_det_gold")
		expect(k).toBe(1)
		local top, k0 = ClassKit.foldOf("fold_npc_smith-ns_apron_0")
		expect(top == "ns_apron" and k0 == 0).toBe(true)
		local plain, none = ClassKit.foldOf("mw_cape")
		expect(plain == "mw_cape" and none == nil).toBe(true)
		-- a parts group that is no fold group
		local robe, n = ClassKit.foldOf("robe_mage-core")
		expect(robe == "robe_mage-core" and n == nil).toBe(true)
	end)
end)
