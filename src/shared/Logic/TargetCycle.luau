--!strict
-- walka-A (audit walka-cel P2, SPOJNE pkt 2; owner 2026-12-15): the one list of targets that Tab, Shift+Tab and the
-- phone's "Target" button walk through. Pure (tests/targetcycle.spec); client/Controllers/TargetController measures.
--   TargetCycle.order(candidates) -> { ref }        those hitting us first, then the nearest; each group by distance
--   TargetCycle.step(list, current, backward) -> ref? the next (previous) entry after `current`, wrapping round
--   TargetCycle.keep(old, fresh) -> { ref }          the old order kept while the player keeps pressing (entries gone
--                                                    from `fresh` drop out, new ones join at the end in fresh's order)
-- Only visible enemies reach the list (the controller filters: a raycast each); players only where we may fight them.

local TargetCycle = {}

export type Candidate = {
	ref: any,
	distance: number,
	attacksMe: boolean,
}

function TargetCycle.order(candidates: { Candidate }): { any }
	local sorted = table.clone(candidates)
	table.sort(sorted, function(a: Candidate, b: Candidate): boolean
		if a.attacksMe ~= b.attacksMe then
			return a.attacksMe
		end
		return a.distance < b.distance
	end)
	local out = {}
	for _, c in sorted do
		table.insert(out, c.ref)
	end
	return out
end

-- The entry after `current` (before it with `backward`); the first (last) when `current` is not on the list; nil for
-- an empty list. A list of one gives that one.
function TargetCycle.step(list: { any }, current: any, backward: boolean?): any
	local n = #list
	if n == 0 then
		return nil
	end
	local at = if current ~= nil then table.find(list, current) else nil
	if not at then
		return if backward then list[n] else list[1]
	end
	local nextAt = if backward then at - 1 else at + 1
	if nextAt < 1 then
		nextAt = n
	elseif nextAt > n then
		nextAt = 1
	end
	return list[nextAt]
end

function TargetCycle.keep(old: { any }, fresh: { any }): { any }
	local inFresh: { [any]: boolean } = {}
	for _, ref in fresh do
		inFresh[ref] = true
	end
	local out = {}
	local seen: { [any]: boolean } = {}
	for _, ref in old do
		if inFresh[ref] and not seen[ref] then
			table.insert(out, ref)
			seen[ref] = true
		end
	end
	for _, ref in fresh do
		if not seen[ref] then
			table.insert(out, ref)
			seen[ref] = true
		end
	end
	return out
end

return TargetCycle
