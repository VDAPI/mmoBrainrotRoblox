--!strict
-- Backpacks (DESIGN §5.7): the item in the backpack slot sets the inventory capacity.
-- Sold by the backpack merchant (S06) at these levels and prices.

local Types = require("./Types")

-- `value` (S31): the starting backpack is not sold (buyPrice 0) but still has a value; the rest are worth 1/4.
local DEFS: { { capacity: number, level: number, buyPrice: number, color: string, value: number? } } = {
	{ capacity = 20, level = 1, buyPrice = 0, color = "#B89B5A", value = 25 },
	{ capacity = 30, level = 1, buyPrice = 300, color = "#9C8A72" },
	-- S32: 45 and 60 slots cheaper (2500 / 9000 was everything a player earns up to level 10 / 18).
	{ capacity = 45, level = 8, buyPrice = 1500, color = "#8A6B4A" },
	{ capacity = 60, level = 15, buyPrice = 5000, color = "#6F8F5A" },
	{ capacity = 80, level = 25, buyPrice = 30000, color = "#4A8FE7" },
	-- S92: 100 slots 80 000 -> 50 000 (11.4 -> 7.1 levels of income at 35; 3-8 in the balance plan F)
	{ capacity = 100, level = 35, buyPrice = 50000, color = "#3D6FD6" },
	-- S93: 130 slots 200 000 -> 76 000 (13.2 -> ~5 levels of income at 50)
	{ capacity = 130, level = 50, buyPrice = 76000, color = "#B455FF" },
	-- S94: 160 slots 500 000 -> 185 000 and 200 slots 1 200 000 -> 285 000 (~8 levels of income at 65 / 80; 5-12
	-- in the balance plan F)
	{ capacity = 160, level = 65, buyPrice = 205000, color = "#FF9F1C" }, -- 2026-12-10: 185 000 -> 205 000 (more income from drops)
	{ capacity = 200, level = 80, buyPrice = 310000, color = "#E8C25A" }, -- 2026-12-10: 285 000 -> 310 000 (more income from drops)
}

-- 2026-10-10: backpacks from the premium shop (Data/Products, Dragon Shards): no level requirement, never sold by
-- the backpack merchant (buyPrice 0). Owner 2026-12-15 (audit przedmioty-plecak, question 2): a merchant takes one for
-- 1 gold once a bigger backpack replaced it, so it is no dead slot (it was noSell).
local PREMIUM: { { capacity: number, color: string } } = {
	{ capacity = 100, color = "#5FD3C4" },
	{ capacity = 150, color = "#C77BFF" },
	{ capacity = 200, color = "#FF6FAE" },
}

local LIST: { Types.ItemDef } = {}
for _, def in DEFS do
	local id = `backpack_{def.capacity}`
	table.insert(LIST, {
		id = id,
		category = "backpack",
		type = "backpack",
		slot = "backpack",
		level = def.level,
		stackable = false,
		maxStack = 1,
		nameKey = `item.{id}.name`,
		icon = { glyph = "▣", color = def.color },
		price = def.value or math.floor(def.buyPrice / 4),
		buyPrice = def.buyPrice,
		capacity = def.capacity,
	})
end
for _, def in PREMIUM do
	local id = `backpack_premium_{def.capacity}`
	table.insert(LIST, {
		id = id,
		category = "backpack",
		type = "backpack",
		slot = "backpack",
		level = 1,
		stackable = false,
		maxStack = 1,
		nameKey = `item.{id}.name`,
		icon = { glyph = "▣", color = def.color },
		price = 1,
		buyPrice = 0,
		capacity = def.capacity,
		-- owner 2026-10-31: binds when equipped, as before (Data/Binding); other backpacks never bind
		bind = "equip",
	})
end

return LIST
