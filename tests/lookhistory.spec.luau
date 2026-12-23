--!strict
-- Logic/LookHistory: "Cofnij" of the look picker.

local LookHistory = require("../src/shared/Logic/LookHistory")
local T = require("./Test")

T.describe("LookHistory", function()
	T.it("gives the changes back one by one, then nothing", function()
		local h = LookHistory.new() :: LookHistory.History<number>
		T.expect(LookHistory.undo(h)).toBeNil()
		LookHistory.keep(h, 1)
		LookHistory.keep(h, 2)
		T.expect(LookHistory.undo(h)).toBe(2)
		T.expect(LookHistory.undo(h)).toBe(1)
		T.expect(LookHistory.undo(h)).toBeNil()
	end)

	T.it("keeps the last 20", function()
		local h = LookHistory.new() :: LookHistory.History<number>
		for i = 1, 25 do
			LookHistory.keep(h, i)
		end
		T.expect(#h.past).toBe(LookHistory.LIMIT)
		T.expect(h.past[1]).toBe(6)
		T.expect(LookHistory.undo(h)).toBe(25)
	end)

	T.it("a drag of a slider is one step", function()
		local h = LookHistory.new() :: LookHistory.History<number>
		for i = 1, 5 do
			LookHistory.keep(h, i, "height")
		end
		T.expect(h.past).toEqual({ 1 })
		-- another slider, then the first one again, is a new step each
		LookHistory.keep(h, 6, "head")
		LookHistory.keep(h, 7, "height")
		T.expect(h.past).toEqual({ 1, 6, 7 })
		-- the same slider after its release too
		LookHistory.release(h)
		LookHistory.keep(h, 8, "height")
		T.expect(h.past).toEqual({ 1, 6, 7, 8 })
		-- an undo ends the drag, a click between drags too
		LookHistory.undo(h)
		LookHistory.keep(h, 9, "height")
		LookHistory.keep(h, 10)
		LookHistory.keep(h, 11, "height")
		T.expect(h.past).toEqual({ 1, 6, 7, 9, 10, 11 })
	end)
end)
