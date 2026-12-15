--!strict
-- 2026-12-15 arena_bryla (audit arena_wyglad P5): Logic/ArenaSound, the horn, the cheer and the crowd of a match.
local ArenaSound = require("../src/shared/Logic/ArenaSound")
local T = require("./Test")

T.describe("ArenaSound (2026-12-15 arena_bryla)", function()
	T.it("blows the horn when a round's fight begins, once per round", function()
		local wait = { id = "m1", phase = "countdown", round = 1, side = 1 }
		local fight = { id = "m1", phase = "fight", round = 1, side = 1 }
		T.expect(ArenaSound.cues(wait, fight)).toEqual({ "horn" })
		T.expect(ArenaSound.cues(fight, fight)).toEqual({})
		T.expect(ArenaSound.cues(fight, { id = "m1", phase = "fight", round = 2, side = 1 })).toEqual({ "horn" })
		-- joining a match already in its fight (a new id) still sounds it
		T.expect(ArenaSound.cues({ id = "m0", phase = "fight", round = 3 }, fight)).toEqual({ "horn" })
		T.expect(ArenaSound.cues(fight, nil)).toEqual({})
	end)

	T.it("cheers the winners and the spectators of a decided match, not the losers or a draw", function()
		local fight = { id = "m1", phase = "fight", round = 2, side = 1 }
		T.expect(ArenaSound.cues(fight, { id = "m1", phase = "done", round = 2, side = 1, winner = 1 }))
			.toEqual({ "cheer" })
		T.expect(ArenaSound.cues(fight, { id = "m1", phase = "done", round = 2, side = 2, winner = 1 })).toEqual({})
		T.expect(ArenaSound.cues(fight, { id = "m1", phase = "done", round = 2, side = 0, winner = 2 }))
			.toEqual({ "cheer" })
		T.expect(ArenaSound.cues(fight, { id = "m1", phase = "done", round = 2, side = 1, winner = 0 })).toEqual({})
		local done = { id = "m1", phase = "done", round = 2, side = 1, winner = 1 }
		T.expect(ArenaSound.cues(done, done)).toEqual({})
	end)

	T.it("swells the crowd in the fight and keeps it silent without a match", function()
		T.expect(ArenaSound.crowd(nil)).toBe(0)
		T.expect(ArenaSound.crowd({ phase = "fight" })).toBe(1)
		T.expect(ArenaSound.crowd({ phase = "waiting" }) < ArenaSound.crowd({ phase = "countdown" })).toBe(true)
		T.expect(ArenaSound.crowd({ phase = "odd" })).toBe(0)
		T.expect(ArenaSound.key("horn")).toBe("ui.arena.horn")
	end)
end)
