--!strict
-- Missing art audit (docs/wyglad/BRAKI-GRAFIK.md): interface picture keys without a cell or single, items without their
-- own PNG icon, painted currencies, unique weapons without a model.   lune run tools/icons/braki.luau
-- An item that shows a stand-in picture (ItemIcons.ownPicture: a lower tier, the plain weapon of a boss item, another
-- material's icon) counts as missing: listed with the key it should get and the picture it borrows today.
local UiArt = require("../../src/shared/Logic/UiArt")
local UiArtKeys = require("../../src/shared/Logic/UiArtKeys")
local ItemIcons = require("../../src/shared/Logic/ItemIcons")
local Atlas = require("../../src/shared/Data/ItemIconAtlas")
local Items = require("../../src/shared/Data/Items")
local WeaponLooks = require("../../src/shared/Data/WeaponLooks")

-- Every sheet counts as ready: the question is which pictures exist, not which are uploaded.
local function all(_n: number): boolean
	return true
end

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

print("== ITEMS (own picture key <- what the game shows today)")
local m, stand = 0, 0
local ids = {}
for id in Items.byId do
	table.insert(ids, id)
end
table.sort(ids)
for _, id in ids do
	local def = Items.byId[id]
	local shown, own = ItemIcons.ownPicture(def, all)
	if not own then
		local cands = ItemIcons.candidates(def)
		print(id, def.category, def.type or "", cands[1] and cands[1].key or "?", "<-", shown or "code-drawn")
		m += 1
		if shown then
			stand += 1
		end
	end
end
print("items missing", m, "(with a stand-in picture", stand, ")")

print("== CURRENCIES (painted ui/<name>, Graphics\\tylko_2d\\waluty\\<name>.png)")
local c = 0
for _, key in { "ui/gold", "ui/exp", "ui/dragon" } do
	if not Atlas.PNG[key] then
		print(key)
		c += 1
	end
end
print("currencies missing", c)

print("== UNIQUE WEAPON MODELS")
for _, id in ids do
	local def = Items.byId[id]
	if
		string.sub(id, 1, 7) == "unique_"
		and (def.slot == "weapon" or def.slot == "offhand")
		and not WeaponLooks.assets[id]
	then
		print(id, def.slot, def.type)
	end
end
