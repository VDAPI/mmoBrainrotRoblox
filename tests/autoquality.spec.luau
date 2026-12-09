--!strict
local AutoQuality = require("../src/shared/Logic/AutoQuality")
local Config = require("../src/shared/Config")
local T = require("./Test")

T.describe("Graphics level on the first entry (W29)", function()
	T.it("phones get low, tablets medium, keyboards keep their level", function()
		local edge = Config.Graphics.phoneShortSide
		T.expect(AutoQuality.pick(true, edge - 1)).toBe("low")
		T.expect(AutoQuality.pick(true, edge)).toBe("medium")
		T.expect(AutoQuality.pick(false, 300)).toBe(nil)
	end)
	T.it("follows the device until the player chooses (2026-12-09)", function()
		local edge = Config.Graphics.phoneShortSide
		-- a keyboard device brings a phone's pick back to the default, and keeps a level it did not pick
		T.expect(AutoQuality.pick(false, 1080, "low", true)).toBe(Config.Graphics.default)
		T.expect(AutoQuality.pick(false, 1080, "low", false)).toBe(nil)
		T.expect(AutoQuality.pick(false, 1080, Config.Graphics.default, true)).toBe(nil)
		-- a phone after the PC goes low again, and asks nothing when it already is
		T.expect(AutoQuality.pick(true, edge - 1, "high", false)).toBe("low")
		T.expect(AutoQuality.pick(true, edge - 1, "low", true)).toBe(nil)
		T.expect(AutoQuality.pick(true, edge, "low", true)).toBe("medium")
	end)
end)
