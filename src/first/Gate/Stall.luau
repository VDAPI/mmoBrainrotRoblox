--!strict
-- 2026-12-25: when the loading screen says that the start failed and offers to join again. The game's client tells it
-- with attributes on the player (client/init.client): how many pauses its start has made (Util/Pace), whether it is
-- done and whether a part of it failed. Pure (tests/pace.spec); ReplicatedFirst/Loading asks it until the game is ready.

local Stall = {}

Stall.STEP = "VaelLoadStep"
Stall.DONE = "VaelLoadDone"
Stall.FAILED = "VaelLoadFailed"

-- Seconds without a sign of life: before the first one (the game still arrives), while the client starts, after a
-- failed part (the rest may still open the game), and with the client up and the server silent.
Stall.LIMITS = { first = 120, start = 40, failed = 15, server = 180 }

-- One frozen frame of a weak device is not a dead client: a look counts for at most this much.
local MOST = 0.5

export type State = { idle: number, sign: string }

function Stall.new(): State
	return { idle = 0, sign = "" }
end

-- One look, `dt` seconds after the last one: true when the player should be offered to join again.
function Stall.step(s: State, dt: number, step: any, done: any, failed: any): boolean
	local sign = `{step} {done} {failed}`
	if sign ~= s.sign then
		s.sign = sign
		s.idle = 0
	else
		s.idle += math.min(dt, MOST)
	end
	local limits = Stall.LIMITS
	local limit = if failed == true
		then limits.failed
		elseif done == true then limits.server
		elseif step == nil then limits.first
		else limits.start
	return s.idle >= limit
end

return Stall
