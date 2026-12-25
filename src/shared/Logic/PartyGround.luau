--!strict
-- What is cleared on a party hunting ground (2026-12-25, Data/Areas `party`): the server notes every courtyard group a
-- player killed; once all of them fell within the window the Elite is called, and it stays called until it dies or the
-- window runs out with nobody fighting it. A group that came back in the meantime stays noted; a group put to sleep
-- or removed is never noted, so an abandoned ground clears nothing. Pure: MonsterService holds the state.

local PartyGround = {}

export type State = {
	cleared: { [string]: number }, -- group id -> when it last fell
	calledAt: number?, -- since when the Elite is called
}

export type Heal = { pct: number, below: number, range: number }

function PartyGround.new(): State
	return { cleared = {}, calledAt = nil }
end

-- Forgets everything (the Elite died, or its call ran out).
function PartyGround.reset(state: State)
	table.clear(state.cleared)
	state.calledAt = nil
end

-- A player killed the last member of group `id`. While the Elite is called nothing counts for the next round.
function PartyGround.killed(state: State, id: string, now: number)
	if not state.calledAt then
		state.cleared[id] = now
	end
end

function PartyGround.called(state: State): boolean
	return state.calledAt ~= nil
end

-- One pass over the ground's groups `ids`: calls the Elite when every one fell within the last `window` seconds, ends a
-- call older than `window` unless the Elite is in a fight (`busy`). Returns whether the Elite is called.
function PartyGround.step(state: State, ids: { string }, now: number, window: number, busy: boolean): boolean
	local since = state.calledAt
	if since then
		if now - since > window and not busy then
			PartyGround.reset(state)
			return false
		end
		return true
	end
	for _, id in ids do
		local at = state.cleared[id]
		if not at or now - at > window then
			return false
		end
	end
	if #ids == 0 then
		return false
	end
	state.calledAt = now
	return true
end

type Member = { hp: number, stats: { maxHp: number }, root: { Position: Vector3 } }

-- The member of `group` the healer `own` heals: the lowest share of HP among the living others under heal.below within
-- heal.range studs of it; nil when none needs it.
function PartyGround.wounded(group: { Member }, own: Member, heal: Heal): Member?
	local best: Member?, share = nil, heal.below
	for _, member in group do
		local s = member.hp / math.max(1, member.stats.maxHp)
		if member ~= own and member.hp > 0 and s < share then
			local d = member.root.Position - own.root.Position
			if d.X * d.X + d.Y * d.Y + d.Z * d.Z <= heal.range * heal.range then
				best, share = member, s
			end
		end
	end
	return best
end

return PartyGround
