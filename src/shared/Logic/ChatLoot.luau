--!strict
-- Party loot in the chat (audit czat R01 P2, owner 2026-12-15: "only from Unique up, the rest in one line"). An item of
-- Config.Chat.lootLineFrom or better gets its own line in its rarity colour; lesser items of one member are counted
-- and told as one line per member after Config.Chat.lootSummarySeconds (LootService keeps one batch per party).

local ChatLoot = {}

-- Whether an item of `rarity` gets its own line (`from` = Config.Chat.lootLineFrom).
function ChatLoot.ownLine(rarity: number?, from: number): boolean
	return (rarity or 1) >= from
end

-- A batch: member key -> count of lesser items, in the order the members first appeared.
export type Batch = { order: { string }, counts: { [string]: number } }

function ChatLoot.newBatch(): Batch
	return { order = {}, counts = {} }
end

-- Counts one lesser item of `member`; true when the batch was empty (the caller starts its timer then).
function ChatLoot.add(batch: Batch, member: string): boolean
	local first = #batch.order == 0
	local n = batch.counts[member]
	if n == nil then
		table.insert(batch.order, member)
	end
	batch.counts[member] = (n or 0) + 1
	return first
end

-- The summary lines (member, count) in order; empties the batch.
function ChatLoot.flush(batch: Batch): { { member: string, count: number } }
	local out = {}
	for _, member in batch.order do
		table.insert(out, { member = member, count = batch.counts[member] })
	end
	batch.order = {}
	batch.counts = {}
	return out
end

return ChatLoot
