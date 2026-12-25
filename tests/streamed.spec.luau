--!strict
-- 2026-12-25 (lagi): client/Util/Streamed, the clean up of what a controller put into a streamed instance.
local FusionGraph = require("./FusionGraph")
local T = require("./Test")

-- a signal and an instance that streams out and in
local function signal(): any
	local list: { [any]: () -> () } = {}
	return {
		Connect = function(_, fn: () -> ()): any
			local link = {}
			link.Disconnect = function()
				list[link] = nil
			end
			list[link] = fn
			return link
		end,
		fire = function()
			for _, fn in table.clone(list) do
				fn()
			end
		end,
		count = function(): number
			local n = 0
			for _ in list do
				n += 1
			end
			return n
		end,
	}
end

local function instance(): any
	local self = { here = true, AncestryChanged = signal(), Destroying = signal(), Used = signal() }
	self.IsDescendantOf = function(): boolean
		return self.here
	end
	self.stream = function(here: boolean)
		self.here = here
		self.AncestryChanged.fire()
	end
	return self
end

T.describe("Streamed", function()
	local Streamed = FusionGraph.new().require("src/client/Util/Streamed")

	T.it("ten visits leave nothing behind", function()
		local part = instance()
		local pieces = 0
		for _ = 1, 10 do
			part.stream(true)
			pieces += 1
			Streamed.untilGone(part, { part.Used:Connect(function() end) }, function()
				pieces -= 1
			end)
			T.expect(pieces).toBe(1)
			T.expect(part.Used.count()).toBe(1)
			part.stream(false)
		end
		T.expect(pieces).toBe(0)
		T.expect(part.Used.count()).toBe(0)
		T.expect(part.AncestryChanged.count() + part.Destroying.count()).toBe(0)
	end)

	T.it("a move inside the game changes nothing", function()
		local part = instance()
		local gone = 0
		Streamed.untilGone(part, {}, function()
			gone += 1
		end)
		part.stream(true)
		T.expect(gone).toBe(0)
	end)

	T.it("cleans up once, also when asked to and when the instance has left already", function()
		local part = instance()
		local gone = 0
		local function count()
			gone += 1
		end
		local finish = Streamed.untilGone(part, {}, count)
		finish()
		finish()
		part.stream(false)
		T.expect(gone).toBe(1)
		Streamed.untilGone(part, {}, count)
		T.expect(gone).toBe(2)
		Streamed.untilGone(instance(), {}, count)
		T.expect(gone).toBe(2)
		T.expect(part.AncestryChanged.count()).toBe(0)
	end)
end)
