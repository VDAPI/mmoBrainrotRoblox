--!strict
-- start-R02 (audit "start_systemy" P1/P5, "start_wow" P6; owner 2026-12-15): what an account has already been shown
-- once, saved through SetSetting so a player who leaves never loses it and never sees it twice.
--   account.settings.unlockFresh: HUD views a level up unlocked whose window was not opened yet (their "!", UI/
--     MenuAttention); the keys are the `mark` views of Logic/Unlocks.
--   account.settings.seen: the one-sentence hint of a window's first opening (`win.<id>`, WINDOWS, the achHint
--     pattern of S151b), the fishing card (`unlock.fishing`) and the login reward window that opens by itself once,
--     on the first day after the tutorial (`loginAuto`).
-- Pure (Lune): tests/unlocks.spec.

local Unlocks = require("./Unlocks")

local FirstTime = {}

-- The windows whose first opening shows one sentence (Locale `hint.win.<id>`), in the HUD's order.
FirstTime.WINDOWS = table.freeze({
	"skills",
	"map",
	"quests",
	"premium",
	"party",
	"guild",
	"mail",
	"friends",
	"mounts",
	"arena",
	"rankings",
	"season",
	"login",
} :: { string })

-- The other one-time things of `seen`.
FirstTime.OTHER = table.freeze({ "loginAuto", "unlock.fishing" } :: { string })

-- At most this many keys in either map (every key known fits).
FirstTime.MAX = 48

local SEEN: { [string]: boolean } = {}
for _, id in FirstTime.WINDOWS do
	SEEN[`win.{id}`] = true
end
for _, key in FirstTime.OTHER do
	SEEN[key] = true
end

function FirstTime.hintKey(windowId: string): string
	return `win.{windowId}`
end

local function validMap(value: any, known: (key: string) -> boolean): boolean
	if type(value) ~= "table" then
		return false
	end
	local n = 0
	for key, on in value do
		n += 1
		if n > FirstTime.MAX or type(key) ~= "string" or on ~= true or not known(key) then
			return false
		end
	end
	return true
end

-- Server validator of account.settings.seen.
function FirstTime.validSeen(value: any): boolean
	return validMap(value, function(key: string): boolean
		return SEEN[key] == true
	end)
end

-- Server validator of account.settings.unlockFresh.
function FirstTime.validFresh(value: any): boolean
	return validMap(value, Unlocks.isMarkable)
end

-- `map` with `key` set (true) or taken out (false); a new table, `map` stays as it was.
function FirstTime.with(map: any, key: string, on: boolean): { [string]: boolean }
	local out: { [string]: boolean } = {}
	if type(map) == "table" then
		for k, v in map do
			if type(k) == "string" and v == true then
				out[k] = true
			end
		end
	end
	if on then
		out[key] = true
	else
		out[key] = nil
	end
	return out
end

-- Whether two maps hold the same keys.
function FirstTime.same(a: any, b: any): boolean
	local ta = if type(a) == "table" then a else {}
	local tb = if type(b) == "table" then b else {}
	for k, v in ta do
		if v == true and tb[k] ~= true then
			return false
		end
	end
	for k, v in tb do
		if v == true and ta[k] ~= true then
			return false
		end
	end
	return true
end

return FirstTime
