--!strict
-- Owner 2026-12-07: which kit pieces the layered robes and capes cover (Data/LayeredLooks).

local LayeredLooks = require("../Data/LayeredLooks")

local LayeredLook = {}

-- The layered pieces `kit` wears, of those `has(id)` says are in the place; none in a preview, none while the robes
-- are off (Data/LayeredLooks.ENABLED).
function LayeredLook.worn(kit: string?, preview: boolean, has: (id: string) -> boolean): { string }
	local out: { string } = {}
	if kit == nil or preview or not LayeredLooks.ENABLED then
		return out
	end
	local ids: { string } = LayeredLooks.BY_KIT[kit] or {}
	for _, id in ids do
		if LayeredLooks.ITEMS[id] and has(id) then
			table.insert(out, id)
		end
	end
	return out
end

-- Whether a kit piece (its name, a ".2" copy suffix ignored) is covered by one of the worn layered pieces.
function LayeredLook.covers(worn: { string }, piece: string): boolean
	local name = string.gsub(piece, "%.%d+$", "")
	for _, id in worn do
		local item = LayeredLooks.ITEMS[id]
		local patterns: { string } = if item then item.replaces else {}
		for _, pattern in patterns do
			if string.find(name, pattern) then
				return true
			end
		end
	end
	return false
end

return LayeredLook
