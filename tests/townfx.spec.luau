--!strict
-- 2026-12-25 (lagi): a part of the world that streams out and back in still wears the emitters this client gave it, and
-- TownFxController has forgotten it (onRemoved). Every add* there must therefore note the part in its tables BEFORE it
-- leaves early at the emitters' sight; the water's shimmer and the lava's pulse stood still after a visit elsewhere.
-- Read from the source: the controller itself needs Roblox's instances.
local fs = require("@lune/fs")
local T = require("./Test")

local PATH = "src/client/Controllers/TownFxController.luau"

T.describe("TownFxController", function()
	local source = fs.readFile(PATH)

	T.it("notes a part before it leaves at its emitters' sight", function()
		local checked = 0
		local late: { string } = {}
		for name, body in string.gmatch(source, "\nlocal function (add%w+)(%b()[^\n]*\n.-)\nend\n") do
			local leaves = string.find(body, "if part:FindFirstChild%b()[^\n]*then\n%s*return")
			if not leaves then
				continue
			end
			local noted = string.find(body, "\n\t%l+%[part%] = ")
			if noted then
				checked += 1
				if noted > leaves then
					table.insert(late, name)
				end
			end
		end
		T.expect(table.concat(late, ", ")).toBe("")
		-- water, waterfall, foam, lavafall, ember, vent, forge
		T.expect(checked >= 7).toBe(true)
	end)
end)
