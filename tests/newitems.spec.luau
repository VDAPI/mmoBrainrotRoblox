--!strict
-- audyt-plecak2 (R01 sortowanie P2): the "new" dot on backpack slots (Logic/NewItems).

local NewItems = require("../src/shared/Logic/NewItems")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function keys(set: { [string]: boolean }): { string }
	local out = {}
	for k in set do
		table.insert(out, k)
	end
	table.sort(out)
	return out
end

describe("NewItems", function()
	it("marks nothing on the first look and marks items that arrive later", function()
		local t = NewItems.new()
		NewItems.update(t, "c1", { "a", "b" }, { "w" })
		expect(keys(t.fresh)).toEqual({})
		expect(NewItems.update(t, "c1", { "a", "b", "c" }, { "w" })).toBe(true)
		expect(keys(t.fresh)).toEqual({ "c" })
		-- moving it inside the backpack keeps it new, nothing changes
		expect(NewItems.update(t, "c1", { "c", "a", "b" }, { "w" })).toBe(false)
		expect(keys(t.fresh)).toEqual({ "c" })
	end)

	it("goes out when seen, sold or equipped; equipment and deposit coming back are not new", function()
		local t = NewItems.new()
		NewItems.update(t, "c1", { "a" }, { "w", "d" })
		NewItems.update(t, "c1", { "a", "b", "c" }, { "w", "d" })
		expect(NewItems.seen(t, "b")).toBe(true)
		expect(NewItems.seen(t, "b")).toBe(false)
		expect(keys(t.fresh)).toEqual({ "c" })
		-- c equipped, w unequipped, d taken from the deposit
		expect(NewItems.update(t, "c1", { "a", "b", "w", "d" }, { "c" })).toBe(true)
		expect(keys(t.fresh)).toEqual({})
	end)

	it("starts over for another character", function()
		local t = NewItems.new()
		NewItems.update(t, "c1", {}, {})
		NewItems.update(t, "c1", { "x" }, {})
		expect(keys(t.fresh)).toEqual({ "x" })
		expect(NewItems.update(t, "c2", { "y", "z" }, {})).toBe(true)
		expect(keys(t.fresh)).toEqual({})
	end)
end)

return nil
