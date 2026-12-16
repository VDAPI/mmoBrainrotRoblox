--!strict
-- AUD-sklep (2026-12-15): gold bought in the Dragon Shop and Roblox IsPaidItemTradingAllowed (Logic/PaidGold).

local T = require("./Test")
local PaidGold = require("../src/shared/Logic/PaidGold")

T.describe("PaidGold (IsPaidItemTradingAllowed)", function()
	T.it("only the bought gold still in the purse is locked", function()
		T.expect(PaidGold.locked(1000, 300)).toBe(300)
		T.expect(PaidGold.locked(200, 300)).toBe(200)
		T.expect(PaidGold.locked(1000, nil)).toBe(0)
		T.expect(PaidGold.locked(nil, 50)).toBe(0)
	end)

	T.it("allowed players give everything, restricted ones the purse minus the bought gold", function()
		T.expect(PaidGold.transferable(1000, 300, true)).toBe(1000)
		T.expect(PaidGold.transferable(1000, 300, false)).toBe(700)
		T.expect(PaidGold.transferable(200, 300, false)).toBe(0)
		T.expect(PaidGold.transferable(500, nil, false)).toBe(500)
	end)

	T.it("canGive refuses more than the transferable gold with the caller's key", function()
		T.expect({ PaidGold.canGive(700, 1000, 300, false, "trade.error.paidGold") }).toEqual({ true })
		T.expect({ PaidGold.canGive(701, 1000, 300, false, "trade.error.paidGold") })
			.toEqual({ false, "trade.error.paidGold" })
		T.expect({ PaidGold.canGive(1000, 1000, 300, true, "x") }).toEqual({ true })
		T.expect({ PaidGold.canGive(0, 0, 300, false, "x") }).toEqual({ true })
	end)

	T.it("spending shrinks the lock with the purse and it never comes back", function()
		local paid = PaidGold.add(nil, 2000)
		T.expect(paid).toBe(2000)
		paid = PaidGold.afterPurse(500, paid) :: number -- spent at a vendor
		T.expect(paid).toBe(500)
		T.expect(PaidGold.afterPurse(0, paid)).toBeNil()
		T.expect(PaidGold.locked(5000, PaidGold.afterPurse(0, paid))).toBe(0) -- earned again later: free
	end)
end)
