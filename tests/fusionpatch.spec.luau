--!strict
-- 2026-12-24 (lagi): Packages' Fusion carries one patch of ours: Memory/whichLivesLonger no longer searches whole scopes
-- on every use() (a debug warning that took 70% of the client's script time). A `wally install` brings the original back.
local FusionGraph = require("./FusionGraph")
local T = require("./Test")

T.describe("Fusion patch (lagi)", function()
	T.it("does not search the scopes for the possiblyOutlives warning", function()
		local graph = FusionGraph.new()
		local inner = graph.scope:innerScope()
		local value = inner:Value(1)
		-- the outer scope outlives the value: the original warns here
		local double = graph.scope:Computed(function(use): number
			return use(value) * 2
		end)
		T.expect(graph.Fusion.peek(double)).toBe(2)
		value:set(4)
		T.expect(graph.Fusion.peek(double)).toBe(8)
		T.expect(#graph.errors).toBe(0)
	end)

	T.it("still reports a destroyed object that is used", function()
		local graph = FusionGraph.new()
		local inner = graph.scope:innerScope()
		local value = inner:Value(1)
		inner:doCleanup()
		local reader = graph.scope:Computed(function(use): number
			return use(value)
		end)
		local ok = pcall(graph.Fusion.peek, reader)
		T.expect(not ok or #graph.errors > 0).toBe(true)
	end)
end)
