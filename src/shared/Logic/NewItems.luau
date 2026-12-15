--!strict
-- audyt-plecak2 (R01 sortowanie P2): which backpack items are "new" (got since the player last looked at them). Client
-- side only, never saved: a dot on the slot that goes out on hover / tap. The first look at a character (log-in,
-- character switch) marks nothing; items coming back from the equipment or the deposit are not new. Pure.

local NewItems = {}

export type Tracker = {
	owner: string?, -- the character the sets belong to
	known: { [string]: boolean }, -- uids seen in the backpack, equipment or deposit at the last update
	fresh: { [string]: boolean }, -- uids marked new
}

function NewItems.new(): Tracker
	return { owner = nil, known = {}, fresh = {} }
end

-- Takes the current uids of the backpack and of everywhere else the character keeps items (equipment, deposit).
-- Returns true when the set of new items changed.
function NewItems.update(tracker: Tracker, owner: string, backpack: { string }, elsewhere: { string }): boolean
	local known: { [string]: boolean } = {}
	for _, uid in elsewhere do
		known[uid] = true
	end
	if tracker.owner ~= owner then
		for _, uid in backpack do
			known[uid] = true
		end
		local had = next(tracker.fresh) ~= nil
		tracker.owner, tracker.known, tracker.fresh = owner, known, {}
		return had
	end
	local fresh: { [string]: boolean } = {}
	local changed = false
	for _, uid in backpack do
		if tracker.fresh[uid] then
			fresh[uid] = true
		elseif not tracker.known[uid] and not known[uid] then
			fresh[uid] = true
			changed = true
		end
		known[uid] = true
	end
	for uid in tracker.fresh do
		if not fresh[uid] then
			changed = true
		end
	end
	tracker.known, tracker.fresh = known, fresh
	return changed
end

-- The player looked at the item (hover / tap). Returns true when it was new.
function NewItems.seen(tracker: Tracker, uid: string): boolean
	if not tracker.fresh[uid] then
		return false
	end
	tracker.fresh = table.clone(tracker.fresh)
	tracker.fresh[uid] = nil
	return true
end

return table.freeze(NewItems)
