--!strict
-- walka-wk: the shared effects of client/Vfx/WkFx: the loops that last with a buff (Data/StatusAuras styles with `wk`),
-- the crit, the chips and the Cleric's tap. The skills' own pieces: tests/sgvfx.spec.

local fs = require("@lune/fs")

local StatusAuras = require("../src/shared/Data/StatusAuras")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local SOURCE = fs.readFile("src/client/Vfx/WkFx.luau")

describe("shared effects of Vfx/WkFx (walka-wk)", function()
	-- WkFx.loop returns at once for a style it does not know: an aura would silently show nothing
	it("the loop knows exactly the styles the status auras name", function()
		local known: { [string]: boolean } = {}
		local guard = string.match(SOURCE, "function WkFx%.loop%(.-\n\tif (.-) then") or ""
		for style in string.gmatch(guard, 'style ~= "(%w+)"') do
			known[style] = true
		end
		expect(next(known) ~= nil).toBe(true)
		local used: { [string]: boolean } = {}
		for id, style in StatusAuras.styles do
			if style.wk then
				used[style.wk] = true
				expect({ id, style.wk, known[style.wk] == true }).toEqual({ id, style.wk, true })
			end
		end
		for style in known do
			expect({ style, used[style] == true }).toEqual({ style, true })
		end
	end)

	it("every WkFx function a client module calls is there", function()
		local calls = 0
		for _, path in
			{
				"src/client/Controllers/CombatFxController.luau",
				"src/client/Vfx/StatusAura.luau",
			}
		do
			for name in string.gmatch(fs.readFile(path), "WkFx%.(%w+)%(") do
				calls += 1
				local found = string.find(SOURCE, `function WkFx.{name}(`, 1, true) ~= nil
				expect({ path, name, found }).toEqual({ path, name, true })
			end
		end
		expect(calls >= 4).toBe(true)
	end)
end)
