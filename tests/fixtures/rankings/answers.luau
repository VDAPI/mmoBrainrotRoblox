--!strict
-- Open Cloud answers for tests/rankingsfetch.spec (S125), already decoded from JSON. Scores are encoded like the game:
-- level 63 at half of the level = 63 x 10^10 + 5 x 10^8; level 100 reached at 1791763200 = 100 x 10^10 + (10^10 - 1 -
-- 1791763200).

return {
	ordered = {
		level = {
			orderedDataStoreEntries = {
				{ id = "111_1", value = 1008208236799, path = "x" },
				{ id = "222_2", value = 630500000000, path = "x" },
				{ id = "333_1", value = 500000000000, path = "x" }, -- no metadata: dropped
				{ id = "444_1", value = 400000000000, path = "x" }, -- deleted marker: dropped
			},
		},
	},
	meta = {
		["111_1"] = { value = { n = "Aria", c = "Mage", g = "ORD", l = 100, u = 111, t = 5 } },
		["222_2"] = { value = { n = "Borin", c = "Warrior", l = 63, u = 222, t = 5 } },
		["444_1"] = { value = { n = "", t = 5, d = true } },
	},
	-- powroty/rankingi: the week's map (sort key = points x 10 x 10^6 + the time part) and the guilds' week map
	week = {
		memoryStoreSortedMapItems = {
			{ id = "222_w", value = { s = 5400999000, m = { n = "Borin", c = "Warrior", l = 63, t = 0 } } },
			{ id = "555_w", value = { s = 7000999000, m = { n = "Cyra", c = "Hunter", g = "ORD", l = 50, t = 0 } } },
			{ id = "666_w", value = { s = 100999000 } }, -- no metadata: dropped
		},
	},
	guildWeek = {
		memoryStoreSortedMapItems = {
			{
				id = "g_abc",
				value = { s = 3000, m = { n = "Order", g = "ORD", l = 100, m = 12, t = 5 }, p = { ["555"] = 3000 } },
			},
		},
	},
	hofMage = {
		value = { entries = { { k = "111_1", n = "Aria", c = "Mage", u = 111, at = 1791763200 + 3700, cid = "c1" } } },
	},
}
