--!strict
-- Missing art audit (docs/wyglad/BRAKI-GRAFIK.md): interface picture keys without a cell or single, items without a PNG
-- icon, unique weapons without a model.   lune run tools/icons/braki.luau
local UiArt = require("../../src/shared/Logic/UiArt")
local UiArtKeys = require("../../src/shared/Logic/UiArtKeys")
local ItemIcons = require("../../src/shared/Logic/ItemIcons")
local Atlas = require("../../src/shared/Data/ItemIconAtlas")
local Items = require("../../src/shared/Data/Items")
local WeaponLooks = require("../../src/shared/Data/WeaponLooks")
print("== UI")
local n = 0
for cat, keys in UiArtKeys.byCategory() do
	table.sort(keys)
	for _, k in keys do
		if not UiArt.cell(k) and not UiArt.single(k) then
			print(cat, k)
			n += 1
		end
	end
end
print("UI missing", n)
print("== ITEMS")
local m = 0
local ids = {}
for id in Items.byId do table.insert(ids, id) end
table.sort(ids)
for _, id in ids do
	local def = Items.byId[id]
	local ok = false
	for _, c in ItemIcons.candidates(def) do
		if Atlas.PNG[c.key] then ok = true break end
	end
	if not ok then
		local cands = {}
		for _, c in ItemIcons.candidates(def) do table.insert(cands, c.key) end
		print(id, def.category, def.type or "", table.concat(cands, ",")); m += 1
	end
end
print("items missing", m)
print("== UNIQUE WEAPON MODELS")
for _, id in ids do
	local def = Items.byId[id]
	if string.sub(id,1,7)=="unique_" and (def.slot=="weapon" or def.slot=="offhand") and not WeaponLooks.assets[id] then
		print(id, def.slot, def.type)
	end
end
