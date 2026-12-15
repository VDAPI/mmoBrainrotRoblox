--!strict
-- walka-C (owner 2026-12-15, audit walka-liczby P8, SPOJNE 10): the last blows a player took, kept in a small ring on
-- the server (FightLogService.LastHits). The fight log's "Last hits" tab and the death card ("Pokonał cię…", the
-- death lane) read the same list. Pure.
--   who: the attacker's name key (a monster) or name (a player), nil for damage over time
--   dot: the kind of damage over time ("burn", "poison", "bleed") or nil
--   amount: health lost; hp: health left right after; at: os.clock() of the blow

local LastHits = {}

LastHits.CAP = 12 -- blows kept per player

export type Hit = { at: number, who: string?, dot: string?, amount: number, hp: number }
export type Ring = { hits: { Hit }, cap: number }

-- One blow as the client gets it: seconds before the end (`ago`), short keys.
export type View = { w: string?, d: string?, a: number, h: number, ago: number }

function LastHits.new(cap: number?): Ring
	return { hits = {}, cap = math.max(1, math.floor(cap or LastHits.CAP)) }
end

-- Adds a blow; the oldest falls out past the cap. Blows of nothing (amount <= 0) are not kept.
function LastHits.push(ring: Ring, hit: Hit)
	if not (hit.amount > 0) then
		return
	end
	table.insert(ring.hits, hit)
	while #ring.hits > ring.cap do
		table.remove(ring.hits, 1)
	end
end

-- The last `n` blows at or after `since` (nil: all kept), oldest first.
function LastHits.last(ring: Ring, n: number, since: number?): { Hit }
	local out: { Hit } = {}
	for i = #ring.hits, 1, -1 do
		local hit = ring.hits[i]
		if #out >= n or (since ~= nil and hit.at < since) then
			break
		end
		table.insert(out, 1, hit)
	end
	return out
end

-- The blows for the client, seconds before `now` rounded to 0.1, whole amounts.
function LastHits.view(hits: { Hit }, now: number): { View }
	local out: { View } = {}
	for _, hit in hits do
		table.insert(out, {
			w = hit.who,
			d = hit.dot,
			a = math.floor(hit.amount + 0.5),
			h = math.max(0, math.floor(hit.hp + 0.5)),
			ago = math.max(0, math.floor((now - hit.at) * 10 + 0.5) / 10),
		})
	end
	return out
end

return LastHits
