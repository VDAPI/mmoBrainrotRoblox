--!strict
-- Owner 2026-12-29: a click on the ground brings the character there, a movement key ends that walk for good
-- (Logic/GroundWalk, Controllers/ClickMoveController and TargetController).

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
end)
