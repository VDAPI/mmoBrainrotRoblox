--!strict
-- audyt-spolecznosc 2026-12-15 (druzyna P2, P4): a party member's state "here and now" (Logic/PartyView).

local PartyView = require("../src/shared/Logic/PartyView")
local T = require("./Test")

T.describe("PartyView", function()
	local me = { map = "meadows", x = 0, z = 0 }
	T.it("tells near, out of heal range, far, another map, dead and away apart", function()
		local heal = PartyView.HEAL_RANGE
		local range = PartyView.RANGE
		T.expect(heal < range).toBe(true)
		T.expect(PartyView.status(me, { id = 2, map = "meadows", x = heal, z = 0 })).toBe("near")
		T.expect(PartyView.status(me, { id = 2, map = "meadows", x = heal + 1, z = 0 })).toBe("outOfHeal")
		T.expect(PartyView.status(me, { id = 2, map = "meadows", x = 0, z = range + 1 })).toBe("far")
		T.expect(PartyView.status(me, { id = 2, map = "duskwood", x = 0, z = 0 })).toBe("far")
		T.expect(PartyView.status(me, { id = 2, map = "meadows", x = 0, z = 0, dead = true })).toBe("dead")
		T.expect(PartyView.status(me, { id = 2, map = "meadows", x = 0, z = 0 }, true)).toBe("away")
		T.expect(PartyView.status(nil, { id = 2, map = "meadows", x = 0, z = 0 })).toBe("far")
	end)
	T.it("counts the members sharing a kill now (the local player too) and the dropped ones in the total", function()
		local members = {
			{ id = 1, map = "meadows", x = 0, z = 0 },
			{ id = 2, map = "meadows", x = 50, z = 0 },
			{ id = 3, map = "meadows", x = 10, z = 0, dead = true },
			{ id = 4, map = "duskwood", x = 0, z = 0 },
		}
		local near, total = PartyView.nearCount(me, 1, members, 1)
		T.expect(near).toBe(2)
		T.expect(total).toBe(5)
	end)
	T.it("gives the seconds left of a kept place", function()
		T.expect(PartyView.awayLeft(1000, 880.5)).toBe(119)
		T.expect(PartyView.awayLeft(1000, 1200)).toBe(0)
		T.expect(PartyView.awayLeft(nil, 0)).toBe(0)
	end)
end)
