--!strict
-- The test mode of a Studio Play session (/testmode, src/server/TestMode.luau): from the moment it is on nothing the
-- session does reaches the players' saves. Pure: the one switch (Studio only, never off again) and the split of a
-- profile into the copy ProfileStore keeps saving and the table the game goes on writing to.

local TableUtil = require("../Util/TableUtil")

export type Switch = {
	active: () -> boolean,
	-- (ok, errorKey?): refused outside Studio; a second call changes nothing
	enable: () -> (boolean, string?),
	-- `fn` runs once when the mode goes on (at once when it is on already)
	onEnabled: (fn: () -> ()) -> (),
}

local TestMode = {}

-- Hook ids (Data/Bonuses, passives) that strike back without the player doing anything: a tester standing in a boss's
-- blows would kill it. They read COUNTER_OFF lower, so never above 0.
TestMode.COUNTERS = { thorns = true, riposte = true, blockThorns = true, interceptThorns = true, ccReflect = true }
TestMode.COUNTER_OFF = -1e9

function TestMode.new(isStudio: () -> boolean): Switch
	local on = false
	local waiting: { () -> () } = {}
	return {
		active = function()
			return on
		end,
		enable = function()
			if not isStudio() then
				return false, "admin.testmode.studio"
			end
			if not on then
				on = true
				for _, fn in waiting do
					fn()
				end
				table.clear(waiting)
			end
			return true, nil
		end,
		onEnabled = function(fn)
			if on then
				fn()
			else
				table.insert(waiting, fn)
			end
		end,
	}
end

-- Leaves in `profile.Data` (what ProfileStore saves) a copy of the data as it is now; returns the table every service
-- already holds, which the game goes on using.
function TestMode.detach(profile: { Data: any }): any
	local live = profile.Data
	profile.Data = TableUtil.deepCopy(live)
	return live
end

return TestMode
