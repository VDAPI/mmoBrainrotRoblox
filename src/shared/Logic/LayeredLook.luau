--!strict
-- Owner 2026-12-07 / 2026-12-11: which layered looks a kit wears and which of its rigid pieces they cover
-- (Data/LayeredLooks).

local LayeredLooks = require("../Data/LayeredLooks")

local LayeredLook = {}

-- The layered looks `kit` wears: those whose every layer `has(asset)` says is in the place (a look missing a layer
-- would leave its trims floating or its robe bare); none in a preview, none while they are off.
function LayeredLook.worn(kit: string?, preview: boolean, has: (asset: string) -> boolean): { string }
	local out: { string } = {}
	if kit == nil or preview or not LayeredLooks.ENABLED then
		return out
	end
	local ids: { string } = LayeredLooks.BY_KIT[kit] or {}
	for _, id in ids do
		local item = LayeredLooks.ITEMS[id]
		if item and #item.layers > 0 then
			local complete = true
			for _, layer in item.layers do
				if not has(layer.asset) then
					complete = false
					break
				end
			end
			if complete then
				table.insert(out, id)
			end
		end
	end
	return out
end

-- The layers to put on for the worn looks, bottom to top, each with its WrapLayer.Order (one after another from
-- LayeredLooks.ORDER, so every layer sits on the one before it).
function LayeredLook.layers(worn: { string }): { { asset: string, role: string, order: number } }
	local out = {}
	local order = LayeredLooks.ORDER
	for _, id in worn do
		local item = LayeredLooks.ITEMS[id]
		local layers: { LayeredLooks.Layer } = if item then item.layers else {}
		for _, layer in layers do
			table.insert(out, { asset = layer.asset, role = layer.role, order = order })
			order += 1
		end
	end
	return out
end

-- Whether a kit piece (its name, a ".2" copy suffix ignored) is covered by one of the worn layered looks.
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
