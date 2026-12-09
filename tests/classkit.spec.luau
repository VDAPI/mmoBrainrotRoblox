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
		for kit in ClassKitPieces do
			if string.sub(kit, 1, 4) == "npc_" then
				npc += 1
				expect({ kit, ClassKit.coversHair(kit) }).toEqual({ kit, true })
			elseif string.sub(kit, 1, 4) == "kit_" then
				expect({ kit, ClassKit.coversHair(kit) }).toEqual({ kit, false })
			end
		end
		expect(npc >= 8).toBe(true)
		expect(ClassKit.coversHair(nil)).toBe(false)
		expect(ClassKit.coversHair("kit_none")).toBe(false)
	end)
	it("owner's review 2026-12-08: lifts the hats of kits that wear one, never more than a brow's height", function()
		for kit, lift in ClassKits.HAT_LIFT do
			expect(`{kit} {ClassKit.coversHair(kit)}`).toBe(`{kit} true`)
			expect(`{kit} {lift > 0 and lift <= 0.4}`).toBe(`{kit} true`)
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
end)
