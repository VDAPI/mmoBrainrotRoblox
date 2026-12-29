--!strict
-- Owner 2026-12-29: a click on the ground brings the character there, a movement key ends that walk for good
-- (Logic/GroundWalk, Controllers/ClickMoveController and TargetController).

local fs = require("@lune/fs")

local GroundWalk = require("../src/shared/Logic/GroundWalk")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("GroundWalk", function()
	it("goes on while no key is held and no target is approached", function()
		expect(GroundWalk.ends({ moving = false, approaching = false })).toBe(nil)
	end)
	it("a movement key ends the walk", function()
		expect(GroundWalk.ends({ moving = true, approaching = false }) ~= nil).toBe(true)
	end)
	it("an attacker is not picked by itself during the walk", function()
		expect(GroundWalk.mayPick(true, false)).toBe(false)
		expect(GroundWalk.mayPick(false, false)).toBe(true)
	end)
	-- 2026-12-29: Roblox moved its PlayerModule; the two lookups in the controllers read zero for good and no key ended a
	-- walk. One module knows the layouts (Util/MoveControls).
	it("only MoveControls reads Roblox's default controls", function()
		local own = "src/client/Util/MoveControls.luau"
		local function walk(dir: string)
			for _, name in fs.readDir(dir) do
				local path = `{dir}/{name}`
				if fs.isDir(path) then
					walk(path)
				elseif path ~= own then
					expect(string.find(fs.readFile(path), "GetControls", 1, true)).toBeNil()
				end
			end
		end
		walk("src/client")
		local text = fs.readFile(own)
		expect(string.find(text, "MoveAction", 1, true) ~= nil).toBe(true)
		expect(string.find(text, "GetControls", 1, true) ~= nil).toBe(true)
	end)
end)
