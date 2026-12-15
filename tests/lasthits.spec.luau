--!strict
local LastHits = require("../src/shared/Logic/LastHits")
local T = require("./Test")

T.describe("LastHits (walka-C)", function()
	T.it("keeps the newest blows up to the cap and skips empty ones", function()
		local ring = LastHits.new(3)
		for i = 1, 5 do
			LastHits.push(ring, { at = i, who = "monster.wolf", amount = i * 10, hp = 100 - i * 10 })
		end
		LastHits.push(ring, { at = 6, amount = 0, hp = 50 })
		T.expect(#ring.hits).toBe(3)
		local last = LastHits.last(ring, 2)
		T.expect(last[1].amount).toBe(40)
		T.expect(last[2].amount).toBe(50)
	end)

	T.it("only blows of the fight (since) and a view with seconds before the end", function()
		local ring = LastHits.new()
		LastHits.push(ring, { at = 1, who = "a", amount = 5, hp = 95 })
		LastHits.push(ring, { at = 10, dot = "burn", amount = 7.4, hp = 87.6 })
		LastHits.push(ring, { at = 12, who = "b", amount = 90, hp = -3 })
		local hits = LastHits.last(ring, 8, 5)
		T.expect(#hits).toBe(2)
		local view = LastHits.view(hits, 12.5)
		T.expect(view[1]).toEqual({ d = "burn", a = 7, h = 88, ago = 2.5 })
		T.expect(view[2]).toEqual({ w = "b", a = 90, h = 0, ago = 0.5 })
	end)
end)
