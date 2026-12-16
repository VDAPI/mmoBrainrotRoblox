--!strict
-- Logic/BarEdit (audit R01 okno-umiejetnosci P3): a tap on a slot of the skills window's bar.

local Test = require("./Test")
local BarEdit = require("../src/shared/Logic/BarEdit")
local SkillData = require("../src/shared/Data/Skills")
local fs = require("@lune/fs")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("BarEdit", function()
	local bar = { ["1"] = "slash", ["2"] = "charge", ["7"] = "warcry" }

	it("arms a filled slot, disarms it on a second tap", function()
		local r = BarEdit.tap(bar, 2, nil, nil)
		expect(r.kind).toBe("arm")
		expect(r.armed).toBe(2)
		expect(#r.steps).toBe(0)
		local again = BarEdit.tap(bar, 2, 2, nil)
		expect(again.kind).toBe("disarm")
		expect(again.armed).toBe(nil)
	end)

	it("swaps two filled slots: the armed skill first (the server clears its old slot)", function()
		local r = BarEdit.tap(bar, 7, 2, nil)
		expect(r.kind).toBe("swap")
		expect(r.steps).toEqual({ { slot = 7, skillId = "charge" }, { slot = 2, skillId = "warcry" } })
		expect(r.armed).toBe(nil)
	end)

	it("moves the armed skill into an empty slot", function()
		local r = BarEdit.tap(bar, 5, 1, "bash")
		expect(r.kind).toBe("move")
		expect(r.steps).toEqual({ { slot = 5, skillId = "slash" } })
	end)

	it("places the selected skill into an empty slot, never a skill already on the bar", function()
		local r = BarEdit.tap(bar, 4, nil, "bash")
		expect(r.kind).toBe("place")
		expect(r.steps).toEqual({ { slot = 4, skillId = "bash" } })
		expect(BarEdit.tap(bar, 4, nil, "charge").kind).toBe("none")
		expect(BarEdit.tap(bar, 4, nil, nil).kind).toBe("none")
	end)

	it("an armed slot emptied meanwhile starts over; a missing bar is empty", function()
		local r = BarEdit.tap(bar, 1, 9, nil)
		expect(r.kind).toBe("arm")
		expect(r.armed).toBe(1)
		expect(BarEdit.tap(nil, 3, nil, "bash").kind).toBe("place")
	end)

	it("the window's bar fits under the PC tree, its phone cells are touch targets", function()
		local strip = fs.readFile("src/client/UI/Screens/SkillsWindow/BarStrip.luau")
		local function number(source: string, pattern: string): number
			return assert(tonumber(string.match(source, pattern)), pattern)
		end
		local pc = number(strip, "BarStrip%.HEIGHT = (%d+)")
		local phone = number(strip, "BarStrip%.HEIGHT_TOUCH = (%d+)")
		local gap = number(strip, "local GAP = (%d+)")
		local padTop = number(strip, "PaddingTop = UDim%.new%(0, (%d+)%)")
		local padBottom = number(strip, "PaddingBottom = UDim%.new%(0, (%d+)%)")
		local list =
			number(fs.readFile("src/client/UI/Screens/SkillsWindow/PathTab.luau"), "PathTab%.LIST_WIDTH = (%d+)")
		local minTouch = number(fs.readFile("src/client/UI/Theme.luau"), "MinTouch = (%d+)")
		local n = SkillData.HOTBAR_SLOTS
		-- square cells as high as the strip less its padding, the gaps between them and on both sides
		local cellPc = pc - padTop - padBottom
		expect(n * cellPc + (n - 1) * gap + 2 * gap <= list).toBe(true)
		expect(phone - padTop - padBottom >= minTouch).toBe(true)
	end)
end)
