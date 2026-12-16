--!strict
-- W28: rarity frame geometry (Logic/RarityFrame): thicker with rarity, scaled to the slot, never over the icon.

local RarityFrame = require("../src/shared/Logic/RarityFrame")
local Rarities = require("../src/shared/Data/Rarities")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("RarityFrame W28", function()
	it("grows with the rarity and Unique is thicker than Common", function()
		for _, size in { 36, 40, 56, 64, 84 } do
			local before = 0
			for id = Rarities.COMMON, Rarities.MYTHIC do
				local band = RarityFrame.band(id, size)
				expect(band >= before).toBe(true)
				before = band
			end
			expect(RarityFrame.band(Rarities.UNIQUE, size) > RarityFrame.band(Rarities.COMMON, size)).toBe(true)
		end
		expect(RarityFrame.band(Rarities.UNIQUE, 64)).toBe(3)
		expect(RarityFrame.band(Rarities.MYTHIC, 64)).toBe(4.5)
	end)

	it("scales with the slot size and keeps a readable minimum on phone slots", function()
		expect(RarityFrame.band(Rarities.LEGENDARY, 40) < RarityFrame.band(Rarities.LEGENDARY, 84)).toBe(true)
		for id = Rarities.COMMON, Rarities.MYTHIC do
			expect(RarityFrame.band(id, 20) >= 1.5).toBe(true)
			expect(RarityFrame.band(id, 200) <= 6).toBe(true)
		end
	end)

	it("keeps band and glow inside the icon margin", function()
		for _, size in { 36, 40, 52, 64, 84 } do
			for id = Rarities.COMMON, Rarities.MYTHIC do
				local glow = RarityFrame.glow(id, size)
				expect(glow >= RarityFrame.band(id, size)).toBe(true)
				expect(glow <= math.max(RarityFrame.band(id, size), size * RarityFrame.ICON_MARGIN)).toBe(true)
			end
		end
	end)

	it("gives pips and a tint only from Unique", function()
		expect(RarityFrame.pip(Rarities.COMMON, 64)).toBe(0)
		expect(RarityFrame.pipRow(Rarities.COMMON, 64)).toBe(0)
		expect(RarityFrame.tint(Rarities.COMMON)).toBe(1)
		for id = Rarities.UNIQUE, Rarities.MYTHIC do
			expect(RarityFrame.pip(id, 40) >= 3.5).toBe(true)
			expect(RarityFrame.tint(id) < 1).toBe(true)
		end
	end)

	-- audyt-plecak2 (P1): the second sign besides the colour
	it("counts the rarity in pips (Unique 1 ... Mythic 4) and the row fits between the +N and lock marks", function()
		expect({
			RarityFrame.pips(Rarities.COMMON),
			RarityFrame.pips(Rarities.UNIQUE),
			RarityFrame.pips(Rarities.HEROIC),
			RarityFrame.pips(Rarities.LEGENDARY),
			RarityFrame.pips(Rarities.MYTHIC),
		}).toEqual({ 0, 1, 2, 3, 4 })
		for _, size in { 40, 52, 56, 64, 84 } do
			-- the middle half of the top edge stays free of the corner marks (+N left, padlock right)
			expect(RarityFrame.pipRow(Rarities.MYTHIC, size) <= size * 0.55).toBe(true)
			expect(RarityFrame.pipPitch(Rarities.MYTHIC, size) > RarityFrame.pip(Rarities.MYTHIC, size)).toBe(true)
		end
	end)

	it("draws Legendary corners and the Mythic double line inside the icon margin", function()
		expect(Rarities.get(Rarities.LEGENDARY).frame.shape).toBe("corners")
		expect(Rarities.get(Rarities.MYTHIC).frame.shape).toBe("double")
		for id = Rarities.COMMON, Rarities.HEROIC do
			expect(Rarities.get(id).frame.shape).toBe("plain")
		end
		for _, size in { 40, 52, 56, 64, 84 } do
			local inset, line = RarityFrame.double(Rarities.MYTHIC, size)
			expect(inset > RarityFrame.band(Rarities.MYTHIC, size)).toBe(true)
			expect(inset + line <= size * RarityFrame.ICON_MARGIN + 1).toBe(true)
			local arm, thick = RarityFrame.corner(size)
			expect(arm > thick * 3).toBe(true)
			expect(arm <= size * 0.3).toBe(true)
		end
	end)
end)

return nil
