--!strict
-- Ingredient lists with stand-ins (owner 2026-12-15, fishing finds): an entry `{ id, n, alt?, altMax? }` is met by
-- `id` plus up to `altMax` of `alt`. Taking spends the stand-in first (the finds are what the stand-in is for), then
-- `id`. Shared by the blacksmith's crafting (Data/Crafting), the alchemist (Data/Recipes) and their windows.

export type Entry = { id: string, n: number, alt: string?, altMax: number? }
export type Count = (id: string) -> number

local Ingredients = {}

-- How much of the entry the player covers (id + the stand-in up to its cap).
function Ingredients.have(entry: Entry, count: Count): number
	local have = count(entry.id)
	if entry.alt and (entry.altMax or 0) > 0 then
		have += math.min(count(entry.alt), entry.altMax :: number)
	end
	return have
end

function Ingredients.enough(list: { Entry }, count: Count): boolean
	for _, entry in list do
		if Ingredients.have(entry, count) < entry.n then
			return false
		end
	end
	return true
end

-- What to take ({ id, n } with no zero rows), or nil when something is missing.
function Ingredients.plan(list: { Entry }, count: Count): { { id: string, n: number } }?
	local out: { { id: string, n: number } } = {}
	for _, entry in list do
		local need = entry.n
		if entry.alt and (entry.altMax or 0) > 0 then
			local alt = math.min(count(entry.alt), entry.altMax :: number, need)
			if alt > 0 then
				table.insert(out, { id = entry.alt, n = alt })
				need -= alt
			end
		end
		if need > 0 then
			if count(entry.id) < need then
				return nil
			end
			table.insert(out, { id = entry.id, n = need })
		end
	end
	return out
end

return Ingredients
