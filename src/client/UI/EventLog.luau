--!strict
-- Audit R01 P4 (world events, owner 2026-12-15): the last announcements of the world's events (world events, the
-- world boss, the Blood Moon, the wandering merchant) kept for the session, so a banner missed is not lost: the
-- Timers panel shows them under its calendar's (i). NotificationController adds every such "Announce"; the newest
-- first, at most LIMIT.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)

local EventLog = {}

export type Line = { at: number, text: string }

EventLog.LIMIT = 10

-- The key prefixes of the world's events.
local PREFIXES = { "event.", "worldboss.", "bloodmoon.", "wanderer.announce." }

local scope = Fusion.scoped(Fusion)
EventLog.Lines = scope:Value({} :: { Line })

function EventLog.isEventKey(key: string): boolean
	for _, prefix in PREFIXES do
		if string.sub(key, 1, #prefix) == prefix then
			return true
		end
	end
	return false
end

-- Keeps `text` (at `at`, os.time seconds) when `key` belongs to a world event.
function EventLog.add(key: string, text: string, at: number)
	if not EventLog.isEventKey(key) then
		return
	end
	local list = table.clone(Fusion.peek(EventLog.Lines))
	table.insert(list, 1, { at = at, text = text })
	while #list > EventLog.LIMIT do
		table.remove(list)
	end
	EventLog.Lines:set(list)
end

return EventLog
