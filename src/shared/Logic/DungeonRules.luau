--!strict
-- Dungeon run rules (audit lochy-R01, owner 2026-12-15). Pure: DungeonService and the gate window call it.
--   * timeLimit: the fight's limit ends at the real wall (the fury, Data/Bosses.FURY) plus Config.Boss.furyGrace,
--     so the bar's clock no longer shows 15:00 while the fury kills at ~9:20 (P4).
--   * the gate queue (P5): leaders ask "Notify me" while a group is inside; when the dungeon is free the first one gets
--     Config.Boss.queueHold seconds to come in (others are refused meanwhile), then the next one.

local Bosses = require("../Data/Bosses")
local Config = require("../Config")

local DungeonRules = {}

-- Seconds a dungeon run may last after the countdown: the boss's own limit, at most the fury's start plus the grace.
function DungeonRules.timeLimit(def: { timeLimit: number, enrageAfter: number }): number
	local wall = def.enrageAfter + Bosses.FURY.after + Config.Boss.furyGrace
	return math.min(def.timeLimit, wall)
end

-- Gate queue --------------------------------------------------------------------------------------------------

export type Queue = {
	ids: { number }, -- waiting leaders (UserId), first in line first
	held: number?, -- the leader the free dungeon waits for
	heldUntil: number, -- os.clock() when the hold ends
}

function DungeonRules.newQueue(): Queue
	return { ids = {}, held = nil, heldUntil = 0 }
end

-- 1-based place in line (the held leader is 0), nil = not waiting.
function DungeonRules.position(queue: Queue, id: number): number?
	if queue.held == id then
		return 0
	end
	return table.find(queue.ids, id)
end

-- Adds `id` at the end (once). Returns the place.
function DungeonRules.join(queue: Queue, id: number): number
	local at = DungeonRules.position(queue, id)
	if at then
		return at
	end
	table.insert(queue.ids, id)
	return #queue.ids
end

function DungeonRules.leave(queue: Queue, id: number)
	local at = table.find(queue.ids, id)
	if at then
		table.remove(queue.ids, at)
	end
	if queue.held == id then
		queue.held = nil
		queue.heldUntil = 0
	end
end

-- The dungeon is free at `now`: an expired hold ends, then the next waiting leader for whom `online(id)` holds gets the
-- dungeon for `hold` seconds. Returns that leader's id when a new hold starts (to notify), else nil.
function DungeonRules.advance(queue: Queue, now: number, hold: number, online: (id: number) -> boolean): number?
	if queue.held and (now >= queue.heldUntil or not online(queue.held)) then
		queue.held = nil
		queue.heldUntil = 0
	end
	if queue.held then
		return nil
	end
	while #queue.ids > 0 do
		local id = table.remove(queue.ids, 1) :: number
		if online(id) then
			queue.held = id
			queue.heldUntil = now + hold
			return id
		end
	end
	return nil
end

-- Whether leader `id` may enter the free dungeon at `now` (no hold, its own hold, or an expired one).
function DungeonRules.mayEnter(queue: Queue, id: number, now: number): boolean
	return queue.held == nil or queue.held == id or now >= queue.heldUntil
end

-- The leader entered (or the dungeon was taken): its hold and place end.
function DungeonRules.entered(queue: Queue, id: number)
	DungeonRules.leave(queue, id)
end

return DungeonRules
