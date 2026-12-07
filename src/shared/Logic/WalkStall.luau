--!strict
-- Owner 2026-12-07 ("blocking on trees and objects"): the stall watch of an automatic walk (the guide's "Walk",
-- NavController, and the run to a clicked enemy, TargetController). Every tick the walker reports what it walks to
-- (`key`, a new waypoint or a new path counts as progress), the flat distance to it and the distance to the final goal.
-- When the distance to the waypoint has not shrunk by `gain` studs for `window` seconds the walk is stuck and the next
-- remedy is returned: jump once, then a new path, then a step aside (and a new path), then a new path again; one more
-- stall gives up. The remedies count down again only once the walker got `recover` studs nearer the goal since the
-- last stall, so a tree that stops the walk again and again ends it instead of looping. Plain numbers (runs in Lune).

local WalkStall = {}

export type Action = "jump" | "repath" | "sidestep" | "giveup"

export type Params = {
	window: number, -- seconds without progress that count as a stall
	gain: number, -- studs nearer the waypoint that count as progress
	recover: number, -- studs nearer the goal since the last stall that forget the earlier stalls
}

export type State = {
	key: any,
	best: number, -- the nearest the walker got to the current waypoint
	since: number, -- when `best` last improved (or the waypoint changed)
	tries: number, -- stalls since the walk last recovered
	goalAt: number, -- distance to the goal at the last stall
}

-- The remedies in order; one more stall than listed gives up.
WalkStall.LADDER = { "jump", "repath", "sidestep", "repath" } :: { Action }

function WalkStall.new(): State
	return { key = nil, best = math.huge, since = 0, tries = 0, goalAt = math.huge }
end

-- Forgets everything (a new goal, a new walk).
function WalkStall.reset(state: State)
	state.key = nil
	state.best = math.huge
	state.since = 0
	state.tries = 0
	state.goalAt = math.huge
end

-- One tick at time `now`; returns the remedy to apply, or nil while the walk moves on.
function WalkStall.step(
	state: State,
	now: number,
	key: any,
	toWaypoint: number,
	toGoal: number,
	params: Params
): Action?
	if key ~= state.key then
		state.key = key
		state.best = toWaypoint
		state.since = now
		return nil
	end
	if toWaypoint <= state.best - params.gain then
		state.best = toWaypoint
		state.since = now
		return nil
	end
	if now - state.since < params.window then
		return nil
	end
	-- stuck: a fresh window for the remedy, and the ladder starts over after real progress towards the goal
	state.since = now
	state.best = toWaypoint
	if toGoal <= state.goalAt - params.recover then
		state.tries = 0
	end
	state.goalAt = math.min(state.goalAt, toGoal)
	state.tries += 1
	return WalkStall.LADDER[state.tries] or "giveup"
end

return WalkStall
