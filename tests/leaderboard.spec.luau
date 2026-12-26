--!strict
-- Leaderboards (S124, DESIGN-17 §5): the board data, the score encoding, board ids, the in-memory board, write
-- throttling, rows and the own line, the Hall of Fame list and the town board panels. The Roblox stores are not here
-- (no DataStoreService in Lune): the server only calls these functions. S125: weekly EXP and the guild board below.

local Classes = require("../src/shared/Data/Classes")
local Config = require("../src/shared/Config")
local Exp = require("../src/shared/Logic/Exp")
local Leaderboard = require("../src/shared/Logic/Leaderboard")
local Leaderboards = require("../src/shared/Data/Leaderboards")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local CFG = { excludeAdmins = true, minLevel = Config.Leaderboard.minLevel }
local MAX = Config.MaxLevel

local function placeholders(text: string): { string }
	local out = {}
	for name in string.gmatch(text, "{([%w_]+)}") do
		table.insert(out, name)
	end
	table.sort(out)
	return out
end

local function entry(key: string, score: number): Leaderboard.Entry
	return { key = key, score = score }
end

local function keysOf(entries: { Leaderboard.Entry }): { string }
	local out = {}
	for _, e in entries do
		table.insert(out, e.key)
	end
	return out
end

local function plain(value: any, path: string)
	local kind = type(value)
	if kind == "table" then
		for k, v in value do
			if type(k) ~= "string" and type(k) ~= "number" then
				error(`{path}: key of type {type(k)}`)
			end
			plain(v, `{path}.{k}`)
		end
	elseif kind ~= "string" and kind ~= "number" and kind ~= "boolean" then
		error(`{path}: value of type {kind}`)
	end
end

T.describe("Leaderboards (S124)", function()
	T.it("defines a level board, one per class and a Hall of Fame per class", function()
		local seen = {}
		for _, def in Leaderboards.list do
			T.expect(seen[def.id]).toBeNil()
			seen[def.id] = true
			T.expect({ def.id, def.kind == "ordered" or def.kind == "sorted" or def.kind == "list" })
				.toEqual({ def.id, true })
			T.expect({ def.id, def.ttl ~= nil }).toEqual({ def.id, def.kind == "sorted" })
			T.expect({ def.id, def.max ~= nil }).toEqual({ def.id, def.kind == "list" })
			T.expect({ def.id, def.mode ~= nil }).toEqual({ def.id, def.kind == "list" })
			if def.score then
				T.expect({ def.id, Leaderboard.SCORERS[def.score] ~= nil }).toEqual({ def.id, true })
			end
			for _, part in def.parts or {} do
				T.expect({ def.id, part, Leaderboard.PARTS[part] ~= nil }).toEqual({ def.id, part, true })
			end
			T.expect(Leaderboards.get(def.id)).toBe(def)
		end
		local level = Leaderboards.get("level") :: Leaderboards.BoardDef
		T.expect(level.kind).toBe("ordered")
		T.expect(level.class).toBeNil()
		T.expect(level.score).toBe("level")
		for _, class in Classes.order do
			local lower = string.lower(class)
			local byClass = Leaderboards.get(`level_{lower}`) :: Leaderboards.BoardDef
			T.expect({ byClass.kind, byClass.class, byClass.score }).toEqual({ "ordered", class, "level" })
			local hof = Leaderboards.get(`hof_{lower}`) :: Leaderboards.BoardDef
			T.expect({ hof.kind, hof.class, hof.max, hof.mode }).toEqual({ "list", class, 10, "first" })
		end
		T.expect(table.isfrozen(Leaderboards :: any)).toBe(true)
		T.expect(table.isfrozen(Leaderboards.list)).toBe(true)
		T.expect(table.isfrozen(level)).toBe(true)
	end)

	T.it("tabs, filters, panels and plinths point at real boards", function()
		for _, tab in Leaderboards.tabs do
			for _, id in tab.boards do
				T.expect({ tab.id, id, Leaderboards.get(id) ~= nil }).toEqual({ tab.id, id, true })
			end
			if tab.filter == "class" then
				for _, class in Classes.order do
					local n = 0
					for _, id in tab.boards do
						if (Leaderboards.get(id) :: any).class == class then
							n += 1
						end
					end
					T.expect({ tab.id, class, n }).toEqual({ tab.id, class, 1 })
					T.expect(Leaderboard.boardFor(tab, class)).toBe(`{tab.id}_{string.lower(class)}`)
				end
			end
		end
		-- powroty/rankingi 2026-12-15: five tabs, the week first
		local ids = {}
		for _, tab in Leaderboards.tabs do
			table.insert(ids, tab.id)
		end
		T.expect(ids).toEqual({ "week", "level", "guild", "arena", "hof" })
		T.expect(Leaderboard.boardFor(Leaderboards.tabs[1], nil)).toBe("week")
		local levelTab = Leaderboards.tabs[2]
		T.expect(Leaderboard.boardFor(levelTab, nil)).toBe("level")
		T.expect(Leaderboard.boardFor(Leaderboards.tabs[5], nil)).toBeNil()
		for _, panel in Leaderboards.TOWN.panels do
			for _, id in panel.boards do
				-- "@lastWeek" is the server's pseudo board of the last week's winners
				local real = id == "@lastWeek" or Leaderboards.get(id) ~= nil
				T.expect({ panel.id, id, real }).toEqual({ panel.id, id, true })
			end
		end
		for i, plinth in Leaderboards.TOWN.plinths do
			local def = Leaderboards.get(plinth.board) :: Leaderboards.BoardDef
			T.expect(def.kind).toBe("list")
			T.expect(def.class).toBe(Classes.order[i])
		end
		T.expect(#Leaderboards.TOWN.plinths).toBe(#Town.fame.plinths)
		T.expect(Leaderboards.TOWN.panels[1].n).toBe(Config.Leaderboard.townTop)
	end)

	T.it("has every text in both languages with the same placeholders", function()
		local keys = {}
		for _, def in Leaderboards.list do
			table.insert(keys, def.nameKey)
		end
		for _, tab in Leaderboards.tabs do
			table.insert(keys, tab.nameKey)
		end
		for _, panel in Leaderboards.TOWN.panels do
			table.insert(keys, panel.titleKey)
		end
		for _, plinth in Leaderboards.TOWN.plinths do
			table.insert(keys, plinth.captionKey)
		end
		for key in en do
			if string.sub(key, 1, 12) == "leaderboard." or string.sub(key, 1, 10) == "town.fame." then
				table.insert(keys, key)
			end
		end
		for key in pl do
			if string.sub(key, 1, 12) == "leaderboard." or string.sub(key, 1, 10) == "town.fame." then
				table.insert(keys, key)
			end
		end
		for _, key in keys do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
			T.expect({ key, placeholders(pl[key]) }).toEqual({ key, placeholders(en[key]) })
		end
	end)

	T.it("encodes the level score as a whole number that orders levels, EXP and the first at the top", function()
		local now = 1791763200
		for _, level in { 1, 2, 19, 20, 57, 98, 99 } do
			local need = Exp.expToNext(level)
			local a = Leaderboard.levelScore(level, 0, nil, now)
			local b = Leaderboard.levelScore(level, need // 2, nil, now)
			local c = Leaderboard.levelScore(level, need - 1, nil, now)
			T.expect(a < b and b < c).toBe(true)
			T.expect(c < Leaderboard.levelScore(level + 1, 0, nil, now)).toBe(true)
			for _, s in { a, b, c } do
				T.expect(s % 1).toBe(0)
				T.expect(s < 2 ^ 53).toBe(true)
			end
		end
		local early = Leaderboard.levelScore(MAX, 0, now - 1000, now)
		local late = Leaderboard.levelScore(MAX, 0, now, now)
		T.expect(early > late).toBe(true)
		T.expect(late > Leaderboard.levelScore(MAX - 1, Exp.expToNext(MAX - 1) - 1, nil, now)).toBe(true)
		T.expect(Leaderboard.levelScore(MAX, 0, nil, now)).toBe(late)
		T.expect(late < 2 ^ 53 and late % 1 == 0).toBe(true)
		T.expect(Leaderboard.levelScore(0, 0, nil, now)).toBe(Leaderboard.levelScore(1, 0, nil, now))
		T.expect(Leaderboard.levelScore(150, 0, now, now)).toBe(late)
		-- more EXP than the level needs stays inside the level
		T.expect(Leaderboard.levelScore(10, 1e12, nil, now) < Leaderboard.levelScore(11, 0, nil, now)).toBe(true)

		local level, frac = Leaderboard.decodeLevel(Leaderboard.levelScore(57, Exp.expToNext(57) * 0.43, nil, now))
		T.expect(level).toBe(57)
		T.expect(frac ~= nil and frac >= 0.42 and frac <= 0.44).toBe(true)
		local top, topFrac = Leaderboard.decodeLevel(early)
		T.expect(top).toBe(MAX)
		T.expect(topFrac).toBeNil()
		local one, oneFrac = Leaderboard.decodeLevel(Leaderboard.levelScore(1, 0, nil, now))
		T.expect(one).toBe(1)
		T.expect(oneFrac).toBe(0)
	end)

	T.it("scores only the level, EXP and the moment of the top level", function()
		local now = 1791763200
		local base = { level = 42, exp = 1234, reached100At = nil, name = "Aria", class = "Mage" }
		local rich = table.clone(base) :: any
		rich.title = "title_highborn"
		rich.guildId = "g1"
		rich.gold = 1e9
		rich.lure = { untilTs = 1e12, on = true }
		rich.equipment = { weapon = { id = "x", rarity = 5 } }
		rich.class = "Warrior"
		for name, scorer in Leaderboard.SCORERS do
			T.expect({ name, scorer(base, now) }).toEqual({ name, scorer(rich, now) })
		end
	end)

	T.it("builds and reads board instance ids", function()
		local def, parts = Leaderboard.resolve("level")
		T.expect(def).toBe(Leaderboards.get("level"))
		T.expect(parts).toBeNil()
		T.expect((Leaderboard.resolve("level_mage"))).toBe(Leaderboards.get("level_mage"))
		T.expect((Leaderboard.resolve("nothing"))).toBeNil()
		T.expect((Leaderboard.resolve(""))).toBeNil()
		T.expect((Leaderboard.resolve(string.rep("a", 200)))).toBeNil()

		local weekly: Leaderboards.BoardDef = {
			id = "x",
			kind = "sorted",
			nameKey = "x",
			scope = "character",
			parts = { "week" },
			ttl = 1,
			format = "int",
		}
		local arena: Leaderboards.BoardDef = {
			id = "arena",
			kind = "sorted",
			nameKey = "x",
			scope = "character",
			parts = { "season", "bracket" },
			ttl = 1,
			format = "int",
		}
		local defs = { weekly, arena }
		T.expect(Leaderboard.instanceId(weekly, { "2963" })).toBe("x_2963")
		local d1, p1 = Leaderboard.resolve("x_2963", defs)
		T.expect(d1).toBe(weekly)
		T.expect(p1).toEqual({ "2963" })
		T.expect(function()
			Leaderboard.instanceId(weekly, nil)
		end).toThrow()
		T.expect(function()
			Leaderboard.instanceId(weekly, { "1", "2" })
		end).toThrow()
		T.expect(function()
			Leaderboard.instanceId(Leaderboards.get("level") :: any, { "1" })
		end).toThrow()
		local d2, p2 = Leaderboard.resolve("arena_202611_40_59", defs)
		T.expect(d2).toBe(arena)
		T.expect(p2).toEqual({ "202611", "40_59" })
		T.expect((Leaderboard.resolve("arena_202611", defs))).toBeNil()
		T.expect((Leaderboard.resolve("arena_202611_", defs))).toBeNil()
		T.expect((Leaderboard.resolve("x_", defs))).toBeNil()
		T.expect((Leaderboard.resolve("x_29 63", defs))).toBeNil()
		T.expect(Leaderboard.PARTS.week({ now = 1791763200 })).toBe("2963")
		T.expect(Leaderboard.PARTS.season({ now = 1791763200 })).toBe("202610")
		T.expect(Leaderboard.partsAt(weekly, 1791763200)).toEqual({ "2963" })
		T.expect(Leaderboard.partsAt(Leaderboards.get("level") :: any, 1)).toBeNil()

		T.expect(Leaderboard.entryKey(123, 4)).toBe("123_4")
		T.expect(Leaderboard.entryKey(123, "5")).toBe("123_5")
		local user, slot = Leaderboard.parseKey("123_4")
		T.expect({ user, slot }).toEqual({ 123, "4" })
		-- the test players of a Studio multi-client test have negative ids
		local tester = Leaderboard.parseKey("-1_1")
		T.expect(tester).toBe(-1)
		T.expect((Leaderboard.parseKey("g_abc"))).toBeNil()
		T.expect((Leaderboard.parseKey("x"))).toBeNil()
	end)

	T.it("keeps an in-memory board ordered, with ties by key and expiry", function()
		local board = Leaderboard.memoryBoard()
		board.set("b", 10)
		board.set("a", 10)
		board.set("c", 30)
		board.set("d", 5, nil, 100)
		T.expect(keysOf(board.top(10, 50))).toEqual({ "c", "a", "b", "d" })
		T.expect(keysOf(board.top(10, 100))).toEqual({ "c", "a", "b" })
		T.expect(board.size(100)).toBe(3)
		board.set("c", 1)
		T.expect(keysOf(board.top(2, 0))).toEqual({ "a", "b" })
		board.remove("a")
		T.expect(keysOf(board.top(10, 0))).toEqual({ "b", "c" })
		T.expect(board.update("b", function(old)
			return (if old then old.score else 0) + 7, "meta"
		end, nil, 0)).toBe(17)
		T.expect(board.get("b", 0)).toEqual({ score = 17, value = "meta" })
		T.expect(board.update("b", function()
			return nil
		end, nil, 0)).toBeNil()
		T.expect((board.get("b", 0) :: any).score).toBe(17)
		board.update("new", function(old)
			return (if old then old.score else 0) + 3
		end, 20, 10)
		T.expect((board.get("new", 19) :: any).score).toBe(3)
		T.expect(board.get("new", 20)).toBeNil()
		board.clear()
		T.expect(board.size(0)).toBe(0)
	end)

	T.it("throttles writes per board and key", function()
		local t = Leaderboard.newThrottle()
		T.expect(Leaderboard.queue(t, "level", "1_1", { score = 5 }, 0, 60)).toBe(true)
		T.expect(#Leaderboard.due(t, 0, 60)).toBe(1)
		T.expect(Leaderboard.queue(t, "level", "1_1", { score = 6 }, 10, 60)).toBe(false)
		T.expect(Leaderboard.queue(t, "level", "1_1", { score = 7 }, 20, 60)).toBe(false)
		-- another board of the same key has its own clock
		T.expect(Leaderboard.queue(t, "level_mage", "1_1", { score = 7 }, 20, 60)).toBe(true)
		local now = Leaderboard.due(t, 30, 60)
		T.expect(#now).toBe(1)
		T.expect(now[1].board).toBe("level_mage")
		T.expect(#Leaderboard.due(t, 59, 60)).toBe(0)
		local later = Leaderboard.due(t, 60, 60)
		T.expect(#later).toBe(1)
		T.expect(later[1].score).toBe(7)
		T.expect(#Leaderboard.due(t, 200, 60)).toBe(0)

		Leaderboard.queue(t, "week", "1_1", { delta = 5 }, 100, 60)
		Leaderboard.due(t, 100, 60)
		Leaderboard.queue(t, "week", "1_1", { delta = 5 }, 110, 60)
		Leaderboard.queue(t, "week", "1_1", { delta = 3 }, 120, 60)
		T.expect(Leaderboard.pendingCount(t)).toBe(1)
		local forced = Leaderboard.due(t, 121, 60, true)
		T.expect(#forced).toBe(1)
		T.expect(forced[1].delta).toBe(8)

		Leaderboard.queue(t, "level", "2_1", { score = 1 }, 300, 60)
		Leaderboard.due(t, 300, 60)
		Leaderboard.queue(t, "level", "2_1", { score = 2 }, 310, 60)
		T.expect(#Leaderboard.due(t, 311, 60)).toBe(0)
		Leaderboard.release(t, "2_1")
		T.expect(#Leaderboard.due(t, 312, 60)).toBe(1)
		Leaderboard.queue(t, "level", "3_1", { score = 1 }, 400, 60)
		Leaderboard.queue(t, "level", "3_1", { remove = true }, 400, 60)
		local removed = Leaderboard.due(t, 400, 60)
		T.expect({ removed[1].remove, removed[1].score }).toEqual({ true, nil })
		-- a write after a queued removal replaces it (hide, then show)
		Leaderboard.queue(t, "@meta", "4_1", { remove = true }, 500, 60)
		Leaderboard.queue(t, "@meta", "4_1", { meta = { n = "A", t = 500 } }, 500, 60)
		local shown = Leaderboard.due(t, 500, 60)
		T.expect({ shown[1].remove, (shown[1].meta :: any).n }).toEqual({ nil, "A" })
	end)

	T.it("merges the own score into a cached top", function()
		local list = { entry("a", 50), entry("b", 40), entry("c", 30) }
		T.expect(keysOf(Leaderboard.mergeLocal(list, "x", 45, 10))).toEqual({ "a", "x", "b", "c" })
		T.expect(keysOf(Leaderboard.mergeLocal(list, "c", 60, 10))).toEqual({ "c", "a", "b" })
		T.expect(keysOf(Leaderboard.mergeLocal(list, "a", 35, 10))).toEqual({ "b", "a", "c" })
		T.expect(keysOf(Leaderboard.mergeLocal(list, "b", nil, 10))).toEqual({ "a", "c" })
		T.expect(keysOf(Leaderboard.mergeLocal(list, "x", 45, 3))).toEqual({ "a", "x", "b" })
		T.expect(keysOf(Leaderboard.mergeLocal(list, "x", 10, 3))).toEqual({ "a", "b", "c" })
		T.expect(keysOf(list)).toEqual({ "a", "b", "c" })
	end)

	T.it("builds rows without excluded users, with metadata and the own line", function()
		local now = 1791763200
		local def = Leaderboards.get("level") :: Leaderboards.BoardDef
		local entries = {
			entry("7_1", Leaderboard.levelScore(80, 0, nil, now)),
			entry("9_2", Leaderboard.levelScore(70, Exp.expToNext(70) // 2, nil, now)),
			entry("11_1", Leaderboard.levelScore(60, 0, nil, now)),
		}
		local meta: { [string]: Leaderboard.Meta } = {
			["7_1"] = { n = "Admin", c = "Mage", t = 0 },
			["9_2"] = { n = "Aria", c = "Cleric", g = "ORD", l = 70, t = 0 },
			["11_1"] = { n = "", t = 0, d = true },
		}
		local rows = Leaderboard.rows(def, entries, function(key)
			return meta[key]
		end, function(user)
			return user == 7
		end, "11_1")
		T.expect(#rows).toBe(2)
		local _, half = Leaderboard.decodeLevel(entries[2].score)
		T.expect({ rows[1].r, rows[1].n, rows[1].c, rows[1].g, rows[1].l, rows[1].p }).toEqual({
			1,
			"Aria",
			"@class.Cleric.name",
			"ORD",
			70,
			math.floor((half :: number) * 100),
		})
		T.expect(rows[1].p == 49 or rows[1].p == 50).toBe(true)
		T.expect({ rows[2].r, rows[2].n, rows[2].mine, rows[2].l }).toEqual({ 2, "", true, 60 })
		T.expect(rows[1].mine).toBeNil()
		T.expect(Leaderboard.rankOf(rows)).toBe(2)

		local me = Leaderboard.me({ level = 60, exp = 0 }, rows, CFG, false)
		T.expect({ me.r, me.l }).toEqual({ 2, 60 })
		local outside = Leaderboard.me({ level = 30, exp = Exp.expToNext(30) // 4 }, { rows[1] }, CFG, false)
		local need30 = Exp.expToNext(30)
		T.expect({ outside.r, outside.l, outside.p }).toEqual({ nil, 30, math.floor((need30 // 4) / need30 * 100) })
		local below = Leaderboard.me({ level = CFG.minLevel - 1, exp = 0 }, rows, CFG, false)
		T.expect(below.below).toBe(CFG.minLevel)
		T.expect(Leaderboard.me({ level = 60, exp = 0, lbHidden = true }, rows, CFG, true).hidden).toBe(true)
		local atTop = Leaderboard.me({ level = MAX, exp = 0 }, {}, CFG, false)
		T.expect({ atTop.l, atTop.p }).toEqual({ MAX, nil })
	end)

	T.it("leaves out admins and test characters, and characters below the minimum level", function()
		T.expect(Leaderboard.excluded(5, {}, { 5 }, CFG)).toBe(true)
		T.expect(Leaderboard.excluded(5, {}, { 5 }, { excludeAdmins = false, minLevel = 5 })).toBe(false)
		T.expect(Leaderboard.excluded(6, {}, { 5 }, CFG)).toBe(false)
		T.expect(Leaderboard.excluded(6, { lbHidden = true }, { 5 }, CFG)).toBe(true)
		T.expect(Leaderboard.excluded(6, nil, {}, CFG)).toBe(false)
		T.expect(Leaderboard.eligible({ level = CFG.minLevel }, CFG)).toBe(true)
		T.expect(Leaderboard.eligible({ level = CFG.minLevel - 1 }, CFG)).toBe(false)
	end)

	T.it("keeps the first ten of the Hall of Fame for good, in the order they reached the top", function()
		local list: { Leaderboard.ListEntry }? = nil
		for i = 1, 10 do
			local why
			list, why = Leaderboard.listInsert(list, { k = `u_{i}`, n = `N{i}`, at = 1000 - i }, 10, "first")
			T.expect(why).toBeNil()
		end
		local full = list :: { Leaderboard.ListEntry }
		T.expect(#full).toBe(10)
		T.expect(full[1].k).toBe("u_10")
		T.expect(Leaderboard.placeOf(full, "u_1")).toBe(10)
		local none, why = Leaderboard.listInsert(full, { k = "late", n = "L", at = 1 }, 10, "first")
		T.expect({ none, why }).toEqual({ nil, "full" })
		local dup, dupWhy = Leaderboard.listInsert(full, { k = "u_3", n = "N3", at = 5 }, 10, "first")
		T.expect({ dup, dupWhy }).toEqual({ nil, "dup" })
		T.expect(#full).toBe(10)

		-- two servers writing in the opposite order end with the same list
		local a = { k = "a", n = "A", at = 50 }
		local b = { k = "b", n = "B", at = 40 }
		local one = Leaderboard.listInsert(Leaderboard.listInsert(nil, a, 10, "first"), b, 10, "first")
		local two = Leaderboard.listInsert(Leaderboard.listInsert(nil, b, 10, "first"), a, 10, "first")
		T.expect(one).toEqual(two)
		T.expect((one :: any)[1].k).toBe("b")

		local latest: { Leaderboard.ListEntry }? = nil
		for i = 1, 6 do
			latest = Leaderboard.listInsert(latest, { k = `k{i}`, n = "x", at = i }, 4, "latest")
		end
		T.expect(#(latest :: any)).toBe(4)
		T.expect((latest :: any)[1].k).toBe("k3")

		local input = { { k = "z", n = "Z", at = 9 } }
		Leaderboard.listInsert(input, { k = "y", n = "Y", at = 1 }, 10, "first")
		T.expect(#input).toBe(1)

		local me = Leaderboard.listMe(full, "u_4", 10, false)
		T.expect(me.r).toBe(7)
		T.expect(Leaderboard.listMe({ input[1] }, "other", 10, false).left).toBe(9)
		local rows = Leaderboard.listRows(Leaderboards.get("hof_mage") :: any, full, function()
			return false
		end, "u_10")
		T.expect({ rows[1].n, rows[1].at, rows[1].mine, rows[1].c }).toEqual({ "N10", 990, true, "@class.Mage.name" })
	end)

	T.it("tells a new character on a reused slot key apart from the deleted one in the Hall of Fame", function()
		local old = { k = "7_1", n = "Old", c = "Warrior", u = 7, at = 100, cid = "c-old" }
		local list = Leaderboard.listInsert(nil, old, 10, "first") :: { Leaderboard.ListEntry }
		local again, why = Leaderboard.listInsert(list, table.clone(old), 10, "first")
		T.expect({ again, why }).toEqual({ nil, "dup" })
		T.expect(Leaderboard.placeOf(list, "7_1", "c-new")).toBeNil()
		T.expect(Leaderboard.placeOf(list, "7_1", "c-old")).toBe(1)
		T.expect(Leaderboard.listMe(list, "7_1", 10, false, "c-new").left).toBe(9)
		local rows = Leaderboard.listRows(Leaderboards.get("hof_warrior") :: any, list, function()
			return false
		end, "7_1", "c-new")
		T.expect(rows[1].mine).toBeNil()

		local new = { k = "7_1", n = "New", c = "Warrior", u = 7, at = 200, cid = "c-new" }
		local both = Leaderboard.listInsert(list, new, 10, "first") :: { Leaderboard.ListEntry }
		T.expect(#both).toBe(2)
		T.expect(Leaderboard.placeOf(both, "7_1", "c-new")).toBe(2)
		T.expect(Leaderboard.listMe(both, "7_1", 10, false, "c-new").r).toBe(2)
		-- an entry without a character id (/lb fake) matches by key alone
		T.expect(Leaderboard.placeOf({ { k = "0_1", n = "T", at = 1 } }, "0_1", "any")).toBe(1)
	end)

	T.it("builds the town board panels from snapshots as plain data", function()
		local now = 1791763200
		local fakes = Leaderboard.fakeEntries(30, now)
		T.expect(#fakes).toBe(30)
		local entries = {}
		local meta = {}
		for _, f in fakes do
			table.insert(entries, entry(f.key, f.score))
			meta[f.key] = f.meta
		end
		table.sort(entries, Leaderboard.better)
		local rows = Leaderboard.rows(Leaderboards.get("level") :: any, entries, function(key)
			return meta[key]
		end, function()
			return false
		end, nil)
		T.expect(rows[1].l).toBe(MAX)
		local hofList = { { k = "1_1", n = "First", c = "Warrior", at = now } }
		local function read(id: string): Leaderboard.Snapshot?
			if id == "@lastWeek" then
				local winners = { { p = 1, n = "Week", c = "Mage", l = 40, e = 3600, k = "pts" } }
				local weekRows = Leaderboard.winnerRows(winners :: any)
				return { id = id, kind = "sorted", format = "points", rows = weekRows, at = now, mode = "local" }
			end
			local def = Leaderboards.get(id) :: Leaderboards.BoardDef
			if def.kind == "list" then
				return {
					id = id,
					kind = def.kind,
					format = def.format,
					rows = if id == "hof_warrior"
						then Leaderboard.listRows(def, hofList, function()
							return false
						end, nil)
						else {},
					at = now,
					mode = "local",
				}
			end
			return { id = id, kind = def.kind, format = def.format, rows = rows, at = now, mode = "local" }
		end
		local panels = Leaderboard.townPanels(Leaderboards.TOWN.panels, read)
		T.expect(#panels).toBe(3)
		T.expect(panels[3].id).toBe("week")
		T.expect({ panels[3].columns[1].rows[1].n, panels[3].columns[1].rows[1].s }).toEqual({ "Week", 3600 })
		T.expect(#panels[1].columns).toBe(1)
		T.expect(#panels[1].columns[1].rows).toBe(Config.Leaderboard.townTop)
		T.expect(#panels[2].columns).toBe(#Classes.order)
		T.expect(panels[2].columns[1].titleKey).toBe("leaderboard.board.hof_warrior")
		T.expect(panels[2].columns[1].rows[1].n).toBe("First")
		T.expect(#panels[2].columns[2].rows).toBe(0)
		plain(panels, "panels")
		-- nothing read yet: empty columns
		local empty = Leaderboard.townPanels(Leaderboards.TOWN.panels, function()
			return nil
		end)
		T.expect(#empty[1].columns[1].rows).toBe(0)
	end)

	T.it("splits dates into day, month and year", function()
		T.expect(Leaderboard.dateParts(1791763200)).toEqual({ d = "12", m = "10", y = "2026" })
		T.expect(Leaderboard.dateParts(0)).toEqual({ d = "01", m = "01", y = "1970" })
	end)
end)

-- S125, powroty/rankingi 2026-12-15: the weekly ranking of Diligence Points per account (the boards, the entry and
-- its merge, the payout lock and plan with the band 4-10, the own line), the guilds by the week and the save fields.
-- The SortedMap and DataStore calls are not here: the server only calls these functions (Logic/WeekPoints:
-- tests/weekpoints.spec).
T.describe("S125 weekly Diligence Points and the guilds' week", function()
	local AccountSchema = require("../src/shared/Logic/AccountSchema")
	local TitleData = require("../src/shared/Data/Titles")
	local Time = require("../src/shared/Logic/Time")
	local WeekPoints = require("../src/shared/Logic/WeekPoints")
	local MONDAY = 1791763200 -- 2026-10-12 00:00 UTC, week 2963 (S98)
	local W = 2963

	local function weekly(points: number, at: number?): Leaderboard.WeeklyValue
		return {
			s = WeekPoints.encode(points, at or MONDAY + 60, W),
			m = { n = "Aria", c = "Mage", l = 30, t = 0 },
		}
	end

	T.it("has the week and guild boards, the rewards, the sources and the titles", function()
		T.expect((Leaderboards :: any).WEEK_BRACKETS).toBeNil()
		T.expect(Leaderboards.WEEK_SCALE).toBe(10)
		T.expect(Leaderboards.WEEK_POINTS.dayCap).toBe(360)
		T.expect(Leaderboards.WEEK_POINTS.minLevel).toBe(10)
		local rewards = Leaderboards.WEEK_REWARDS
		T.expect(rewards.shards).toEqual({ 300, 200, 100 })
		T.expect(rewards.band).toEqual({ from = 4, to = 10, shards = 40 })
		T.expect(rewards.topPct).toBe(10)
		T.expect(rewards.titleDays).toBe(7)
		for _, id in { rewards.title, rewards.topTitle } do
			local title = TitleData.get(id) :: TitleData.TitleDef
			T.expect({ id, title ~= nil }).toEqual({ id, true })
			T.expect(title.req.kind).toBe("timed")
			T.expect({ id, pl[`title.{id}`] ~= nil, en[`title.{id}`] ~= nil }).toEqual({ id, true, true })
		end
		T.expect(Leaderboards.WEEK_SOURCES.admin).toBeNil()
		for _, source in { "monster", "boss", "quest", "contract", "worldEvent" } do
			T.expect({ source, Leaderboard.countsForWeek(source) }).toEqual({ source, true })
		end
		-- kills with the Lure Cloak (CombatService source "lure") never count
		for _, source in { "admin", "purchase", "lure" } do
			T.expect({ source, Leaderboard.countsForWeek(source) }).toEqual({ source, false })
		end
		T.expect(Leaderboard.countsForWeek(nil)).toBe(false)
		local week = Leaderboards.get("week") :: Leaderboards.BoardDef
		T.expect({ week.kind, week.scope, week.format }).toEqual({ "sorted", "account", "points" })
		T.expect(week.parts).toEqual({ "week" })
		T.expect(week.score).toBeNil()
		local guild = Leaderboards.get("guild_week") :: Leaderboards.BoardDef
		T.expect({ guild.kind, guild.scope, guild.format }).toEqual({ "sorted", "guild", "guild" })
		T.expect(guild.parts).toEqual({ "week" })
		for _, gone in { "exp_week", "guild", "playtime" } do
			T.expect({ gone, Leaderboards.get(gone) }).toEqual({ gone, nil } :: any)
		end
		for _, key in { week.nameKey, guild.nameKey, "leaderboard.tab.week", "leaderboard.tab.guild" } do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
		-- the (i) text names the real rules: the daily cap, the minimum level and every reward
		T.expect(placeholders(pl["leaderboard.week.rules"])).toEqual(placeholders(en["leaderboard.week.rules"]))
	end)

	T.it("finds the weekly board ids", function()
		T.expect(Leaderboard.weekMapName(W)).toBe("week_2963")
		T.expect(Leaderboard.guildWeekName(W)).toBe("guild_week_2963")
		T.expect(Leaderboard.weekMapName(W) ~= Leaderboard.weekMapName(W + 1)).toBe(true)
		local def, parts = Leaderboard.resolve("week_2963")
		T.expect(def).toBe(Leaderboards.get("week"))
		T.expect(parts).toEqual({ "2963" })
		local gdef, gparts = Leaderboard.resolve("guild_week_2963")
		T.expect(gdef).toBe(Leaderboards.get("guild_week"))
		T.expect(gparts).toEqual({ "2963" })
		local weekTab = Leaderboards.tabs[1]
		T.expect(weekTab.id).toBe("week")
		T.expect(weekTab.filter).toBeNil()
		local weekDef = Leaderboards.get(weekTab.boards[1]) :: Leaderboards.BoardDef
		T.expect(Leaderboard.instanceId(weekDef, Leaderboard.partsAt(weekDef, MONDAY + 3600))).toBe("week_2963")
		local function readable(id: string, now: number): boolean
			local d, p = Leaderboard.resolve(id)
			return d ~= nil and Leaderboard.readable(d, p, now)
		end
		T.expect(readable("week_2963", MONDAY + 86400)).toBe(true)
		T.expect(readable("guild_week_2963", MONDAY + 86400)).toBe(true)
		T.expect(readable("week_2962", MONDAY + 60)).toBe(true)
		T.expect(readable("week_2962", MONDAY + Leaderboard.READ_GRACE + 60)).toBe(false)
		T.expect(readable("week_2964", MONDAY + 60)).toBe(false)
		for _, bad in { "week_2963_1", "week_abc", "week_02963", "exp_week_2963" } do
			T.expect({ bad, readable(bad, MONDAY + 60) }).toEqual({ bad, false })
		end
		T.expect(Leaderboard.readable(Leaderboards.get("week") :: any, nil, MONDAY)).toBe(false)
	end)

	T.it("builds the account's weekly entry and merges it as an absolute total", function()
		local e = Leaderboard.weeklyEntry({
			userId = 123,
			name = "Aria",
			class = "Mage",
			level = 30,
			guildTag = "ORD",
			score = 4321,
			at = MONDAY + 100,
			week = W,
		})
		-- one entry per account, whatever character earned the points
		T.expect(e.key).toBe("123_w")
		T.expect((Leaderboard.parseKey(e.key))).toBe(123)
		T.expect(WeekPoints.decode(e.sortKey)).toBe(4321)
		T.expect(e.value).toEqual({
			s = e.sortKey,
			m = { n = "Aria", c = "Mage", g = "ORD", l = 30, t = 0 },
		})
		T.expect(Leaderboard.mergeWeekly(nil, weekly(10))).toEqual(weekly(10))
		T.expect(Leaderboard.mergeWeekly(weekly(10), weekly(10))).toEqual(weekly(10))
		T.expect(Leaderboard.mergeWeekly(weekly(10), weekly(25))).toEqual(weekly(25))
		-- an older, lower total from another server never replaces a higher one
		T.expect(Leaderboard.mergeWeekly(weekly(25), weekly(10))).toBeNil()
	end)

	T.it("claims the payout lock once, lets a stale lock be taken over and keeps what was sent", function()
		local record, err = Leaderboard.claimPayout(nil, "jobA", 1000, 900)
		T.expect(err).toBeNil()
		T.expect(record).toEqual({ state = "claimed", job = "jobA", at = 1000, sent = {}, winners = {} })
		local claimed =
			{ state = "claimed", job = "jobA", at = 1000, sent = { ["1_w"] = true }, winners = { { p = 1 } } }
		T.expect({ Leaderboard.claimPayout(claimed, "jobB", 1100, 900) }).toEqual({ nil, "busy" })
		local taken = Leaderboard.claimPayout(claimed, "jobB", 2000, 900)
		T.expect(taken.job).toBe("jobB")
		T.expect(taken.sent).toEqual({ ["1_w"] = true })
		T.expect(taken.winners).toEqual({ { p = 1 } })
		T.expect(claimed.job).toBe("jobA")
		T.expect({ Leaderboard.claimPayout({ state = "done" }, "jobA", 1100, 900) }).toEqual({ nil, "done" })
		local reset = Leaderboard.claimPayout({ state = "reset", at = 1 }, "jobC", 5, 900)
		T.expect(reset.state).toBe("claimed")
	end)

	T.it("plans the top three with shards and a title and places 4-10 with the band's shards", function()
		local function e(key: string, points: number, at: number?): { key: string, value: any }
			return {
				key = key,
				value = { s = WeekPoints.encode(points, at or MONDAY + 60, W), m = { n = key, c = "Mage", l = 30 } },
			}
		end
		local top = {
			e("20_w", 3000, MONDAY + 50),
			e("21_w", 0),
			e("bad", 9999),
			e("22_w", 3000, MONDAY + 70),
			e("23_w", 3000, MONDAY + 90),
			e("24_w", 7000),
		}
		for i = 30, 40 do
			table.insert(top, e(`{i}_w`, 100 - i))
		end
		local plan = Leaderboard.payoutPlan(W, top)
		T.expect(#plan).toBe(10)
		local untilTs = Time.weekStart(W + 1) + 7 * 86400
		local got = {}
		for _, p in plan do
			table.insert(got, { p.place, p.key, p.userId, p.shards, p.title or false, p.score })
		end
		T.expect(got).toEqual({
			-- equal points: who got there first is higher
			{ 1, "24_w", 24, 300, "weekly_diligent", 7000 },
			{ 2, "20_w", 20, 200, "weekly_diligent", 3000 },
			{ 3, "22_w", 22, 100, "weekly_diligent", 3000 },
			{ 4, "23_w", 23, 40, false, 3000 },
			{ 5, "30_w", 30, 40, false, 70 },
			{ 6, "31_w", 31, 40, false, 69 },
			{ 7, "32_w", 32, 40, false, 68 },
			{ 8, "33_w", 33, 40, false, 67 },
			{ 9, "34_w", 34, 40, false, 66 },
			{ 10, "35_w", 35, 40, false, 65 },
		} :: any)
		T.expect(plan[1].untilTs).toBe(untilTs)
		T.expect(Leaderboard.payoutPlan(W, top)).toEqual(plan)
		T.expect(#Leaderboard.payoutPlan(W, {})).toBe(0)
		local winners = Leaderboard.winnersOf(plan)
		T.expect(winners[1]).toEqual({ p = 1, n = "24_w", c = "Mage", l = 30, e = 7000, k = "pts" })
		for _, w in winners do
			for key in w do
				T.expect({ key, key ~= "userId" and key ~= "key" }).toEqual({ key, true })
			end
		end
		local rows = Leaderboard.winnerRows(winners, 3)
		T.expect(#rows).toBe(3)
		T.expect({ rows[1].r, rows[1].s, rows[1].c }).toEqual({ 1, 7000, "@class.Mage.name" })
		-- winners of the old rules (levels or EXP) are not shown
		T.expect(#Leaderboard.winnerRows({ { b = 2, p = 1, n = "Old", e = 900 } })).toBe(0)
		T.expect(#Leaderboard.winnerRows(nil)).toBe(0)
	end)

	T.it("gives the own line: rank or top N%, the goals, the points left today", function()
		T.expect(Leaderboard.weekEndsIn(Time.weekStart(W))).toBe(7 * 86400)
		T.expect(Leaderboard.weekEndsIn(MONDAY + 3600)).toBe(7 * 86400 - 3600)
		T.expect(Leaderboard.PARTS.week({ now = MONDAY + 3600 })).toBe("2963")
		local now = MONDAY + 3600
		local state = WeekPoints.new()
		state = (WeekPoints.gain(state, now, 40, WeekPoints.rate(40) * 150))
		T.expect(WeekPoints.score(state, W)).toBe(1500)
		local scores = {}
		for i = 1, 100 do
			table.insert(scores, i * 100)
		end
		local dist = WeekPoints.dist(scores, W, now)
		local me = Leaderboard.weekMe(state, 40, {}, W, false, dist, now)
		T.expect(me.s).toBe(1500)
		T.expect(me.r).toBeNil()
		T.expect(me.pct).toBe(86)
		T.expect(me.cut).toBe(9100)
		T.expect(me.toTop).toBe(7600)
		T.expect(me.reach).toBe(1)
		T.expect(me.got).toBe(0)
		T.expect(me.today).toBe(210)
		T.expect(me.n).toBe(100)
		T.expect(me.below).toBeNil()
		-- on the board: the place, no percent
		local rows = { { r = 1, n = "X", s = 9000 }, { r = 2, n = "Me", s = 1500, mine = true } } :: { Leaderboard.Row }
		local onBoard = Leaderboard.weekMe(state, 40, rows, W, false, dist, now)
		T.expect({ onBoard.r, onBoard.pct }).toEqual({ 2, nil } :: any)
		-- a distribution of another week is not used
		local old = Leaderboard.weekMe(state, 40, {}, W, false, WeekPoints.dist(scores, W - 1, now), now)
		T.expect({ old.pct, old.cut, old.n }).toEqual({ nil, nil, nil } :: any)
		T.expect(Leaderboard.weekMe(state, 5, {}, W, false, nil, now).below).toBe(10)
		T.expect(Leaderboard.weekMe(state, 40, {}, W, true, nil, now)).toEqual({ hidden = true })
		T.expect(Leaderboard.weekMe(nil, 40, {}, W, false, nil, now).s).toBe(0)
	end)

	T.it("scores a guild's week by its best members' points, a member's points only grow", function()
		local points = {}
		for i = 1, 12 do
			points[tostring(i)] = i * 50
		end
		T.expect(Leaderboard.guildWeekScore(points, 10)).toBe(150 + 200 + 250 + 300 + 350 + 400 + 450 + 500 + 550 + 600)
		T.expect(Leaderboard.guildWeekScore({ a = 10, b = 20, c = 0 }, 10)).toBe(30)
		T.expect(Leaderboard.guildWeekScore({}, 10)).toBe(0)
		T.expect(Leaderboard.guildWeekScore(nil, 10)).toBe(0)
		local meta = { n = "Order", g = "ORD", l = 60, m = 3, t = 0 }
		local first = Leaderboard.mergeGuildWeek(nil, 7, 1200, meta) :: Leaderboard.GuildWeekValue
		T.expect(first.p).toEqual({ ["7"] = 1200 })
		local more = Leaderboard.mergeGuildWeek(first, 8, 800, meta) :: Leaderboard.GuildWeekValue
		T.expect(more.p).toEqual({ ["7"] = 1200, ["8"] = 800 })
		T.expect(more.s).toBe(Leaderboard.guildWeekScore(more.p))
		-- a retried or older lower write changes nothing
		T.expect(Leaderboard.mergeGuildWeek(more, 7, 1000, meta)).toBeNil()
		T.expect(Leaderboard.mergeGuildWeek(more, 7, 1200, meta)).toBeNil()
		-- a member who left is dropped when the member list is given
		local left = Leaderboard.mergeGuildWeek(more, 7, 1300, meta, { ["7"] = true }) :: Leaderboard.GuildWeekValue
		T.expect(left.p).toEqual({ ["7"] = 1300 })
		T.expect(Leaderboard.guildKey("abc")).toBe("g_abc")
		T.expect((Leaderboard.parseKey("g_abc"))).toBeNil()
		local def = Leaderboards.get("guild_week") :: Leaderboards.BoardDef
		local rows = Leaderboard.rows(def, { { key = "g_abc", score = 2000, value = meta } }, function()
			return nil
		end, function()
			return false
		end, "g_abc")
		T.expect({ rows[1].s, rows[1].m, rows[1].g, rows[1].n, rows[1].mine, rows[1].c })
			.toEqual({ 2000, 3, "ORD", "Order", true, nil } :: any)
		T.expect(Leaderboard.guildMe(nil, rows)).toEqual({ none = true })
		T.expect(Leaderboard.guildMe({ members = {} }, rows)).toEqual({ r = 1, s = 2000 })
		T.expect(Leaderboard.guildMe({ members = {} }, {}, 55)).toEqual({ s = 55 })
		-- the "Guild" filter: one row per account (its highest character), by the week's points
		local members = {
			c1 = { userId = 7, name = "Low", class = "Mage", level = 20 },
			c2 = { userId = 7, name = "High", class = "Warrior", level = 50 },
			c3 = { userId = 8, name = "Other", class = "Cleric", level = 30 },
			c4 = { userId = 9, name = "Idle", class = "Hunter", level = 40 },
		}
		local memberRows = Leaderboard.guildMemberRows(members, { ["7"] = 1300, ["8"] = 2000 }, 7)
		local got = {}
		for _, r in memberRows do
			table.insert(got, { r.r, r.n, r.s, r.mine or false })
		end
		T.expect(got).toEqual({ { 1, "Other", 2000, false }, { 2, "High", 1300, true }, { 3, "Idle", 0, false } })
	end)

	T.it("reads the weekly metadata from the entry itself and shows whole points", function()
		local def = Leaderboards.get("week") :: Leaderboards.BoardDef
		local rows = Leaderboard.rows(def, {
			{
				key = "5_w",
				score = WeekPoints.encode(900, MONDAY + 10, W),
				value = { n = "Week", c = "Hunter", l = 33, t = 0 },
			},
		}, function()
			return { n = "Stale", c = "Mage", l = 1, t = 0 }
		end, function()
			return false
		end, nil)
		T.expect({ rows[1].n, rows[1].c, rows[1].l, rows[1].s }).toEqual({ "Week", "@class.Hunter.name", 33, 900 })
	end)

	T.it("keeps the week per account in the save, from the template without a migration", function()
		local template = AccountSchema.accountTemplate() :: any
		T.expect(template.weekPts).toEqual(WeekPoints.new())
		local character = AccountSchema.characterTemplate()
		T.expect(character.timedTitles).toEqual({})
		T.expect(AccountSchema.CURRENT).toBe(15) -- S132: 9 = class outfits; S134g: 10 = item effects; S134k: 11 = contracts; S137: 12 = skill points
		local data: any = {
			schema = AccountSchema.CURRENT,
			characters = { ["1"] = { id = "x", name = "Old", class = "Mage", level = 40 } },
		}
		AccountSchema.migrate(data)
		T.expect(data.weekPts).toEqual(WeekPoints.new())
		T.expect(data.characters["1"].timedTitles).toEqual({})
		T.expect(data.characters["1"].level).toBe(40)
	end)

	T.it("fills the weekly and guild boards for /lb fake deterministically", function()
		local a = Leaderboard.fakeWeekly(40, MONDAY)
		T.expect(a).toEqual(Leaderboard.fakeWeekly(40, MONDAY))
		for i, f in a do
			T.expect(string.sub(f.key, -2)).toBe("_w")
			if i > 1 then
				T.expect(f.value.s < a[i - 1].value.s).toBe(true)
			end
		end
		local g = Leaderboard.fakeGuilds(40, MONDAY)
		T.expect(#g).toBe(30)
		T.expect(g[1].key).toBe("g_fake1")
		T.expect(g[1].value.s > g[2].value.s).toBe(true)
		T.expect(g[1].value.s).toBe(Leaderboard.guildWeekScore(g[1].value.p))
	end)
end)

T.describe("S126 arena boards", function()
	T.it("reads and builds arena board ids with the arena brackets", function()
		local arena = Leaderboards.get("arena") :: Leaderboards.BoardDef
		T.expect({ arena.kind, arena.scope, arena.score, arena.format })
			.toEqual({ "ordered", "character", nil, "rating" } :: any)
		local def, parts = Leaderboard.resolve("arena_202611_40_59")
		T.expect(def).toBe(arena)
		T.expect(parts).toEqual({ "202611", "40_59" })
		T.expect(Leaderboard.instanceId(arena, { "202611", "80_100" })).toBe("arena_202611_80_100")
		T.expect((Leaderboard.resolve("arena_202611_10_19"))).toBeNil()
		T.expect((Leaderboard.resolve("arena_x_40_59"))).toBeNil()
		T.expect((Leaderboard.resolve("arena_202611"))).toBeNil()
		T.expect((Leaderboard.resolve("arena_2026111_40_59"))).toBeNil()
		T.expect(Leaderboard.PARTS.season({ now = 1793491200 })).toBe("202611")
		T.expect(Leaderboard.PARTS.arenaBracket({ now = 0, arenaBracket = "60_79" })).toBe("60_79")
		T.expect(Leaderboard.PARTS.arenaBracket({ now = 0, level = 45 })).toBe("40_59")
		-- the weekly ids keep resolving
		local week, weekParts = Leaderboard.resolve("week_2963")
		T.expect(week).toBe(Leaderboards.get("week"))
		T.expect(weekParts).toEqual({ "2963" })
	end)

	T.it("gives the arena tab one board per arena bracket of this season", function()
		local tab: Leaderboards.TabDef? = nil
		for _, t in Leaderboards.tabs do
			if t.id == "arena" then
				tab = t
			end
		end
		local arenaTab = tab :: Leaderboards.TabDef
		T.expect(arenaTab.filter).toBe("arenaBracket")
		T.expect(Leaderboard.boardFor(arenaTab, "40_59", 1793491200)).toBe("arena_202611_40_59")
		T.expect(Leaderboard.boardFor(arenaTab, "nope", 1793491200)).toBe("arena_202611_20_39")
		T.expect(Leaderboard.boardFor(arenaTab, "40_59", nil)).toBeNil()
		-- 2026-12-15 arena_ranking_wdr (audit P3): one arena tab, its mode switch picks the board
		T.expect(arenaTab.boards).toEqual({ "arena", "arena3" })
		T.expect(Leaderboard.boardFor(arenaTab, "40_59", 1793491200, "arena3")).toBe("arena3_202611_40_59")
		T.expect(Leaderboard.boardFor(arenaTab, "40_59", 1793491200, "level")).toBe("arena_202611_40_59")
		for _, t in Leaderboards.tabs do
			T.expect(t.id ~= "arena3").toBe(true)
		end
		local arena = Leaderboards.get("arena") :: Leaderboards.BoardDef
		T.expect(Leaderboard.readable(arena, { "202611", "40_59" }, 1793491200)).toBe(true)
		T.expect(Leaderboard.readable(arena, { "202611", "10_19" }, 1793491200)).toBe(false)
		T.expect(Leaderboard.readable(arena, { "202610", "40_59" }, 1793491200 + 7200)).toBe(false)
		for _, key in
			{ "leaderboard.board.arena", "leaderboard.tab.arena", "leaderboard.arena.you", "leaderboard.arena.outside" }
		do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
			T.expect(placeholders(pl[key])).toEqual(placeholders(en[key]))
		end
	end)

	T.it("builds the rows and the own line of an arena board", function()
		local arena = Leaderboards.get("arena") :: Leaderboards.BoardDef
		local metas: { [string]: Leaderboard.Meta } = {
			["1_1"] = { n = "Aria", c = "Mage", l = 45, t = 0 },
			["2_1"] = { n = "Borg", c = "Warrior", l = 50, t = 0 },
		}
		local rows = Leaderboard.rows(arena, { entry("2_1", 1300), entry("1_1", 1100) }, function(key)
			return metas[key]
		end, function()
			return false
		end, "1_1")
		T.expect({ rows[1].n, rows[1].s, rows[1].l }).toEqual({ "Borg", 1300, 50 })
		T.expect(rows[2].mine).toBe(true)
		local character = { level = 45, arena = { rating = 1100, played = 7, played3 = 2 } }
		T.expect(Leaderboard.arenaMe(character, rows, false)).toEqual({ r = 2, s = 1100 })
		T.expect(Leaderboard.arenaMe(character, {}, false)).toEqual({ s = 1100 })
		-- 2026-12-15 arena_ranking_wdr (audit P4): on the board from the 5th rated match of the mode
		T.expect(Leaderboard.arenaMe(character, {}, false, "rating3")).toEqual({ s = 1000, need = 3 })
		T.expect(Leaderboard.arenaMe({ level = 12 }, rows, false)).toEqual({ below = 20 })
		T.expect(Leaderboard.arenaMe(character, rows, true)).toEqual({ hidden = true })
	end)

	T.it("S127: memoryBoard.range: ascending, exclusive bounds, count, expired entries skipped", function()
		local board = Leaderboard.memoryBoard()
		board.set("b", 20)
		board.set("a", 20)
		board.set("c", 10)
		board.set("d", 30)
		board.set("e", 25, nil, 50)
		local function rangeKeys(lo: number?, hi: number?, count: number, now: number): { string }
			local out = {}
			for _, e in board.range(lo, hi, count, now) do
				table.insert(out, e.key)
			end
			return out
		end
		T.expect(rangeKeys(nil, nil, 10, 0)).toEqual({ "c", "a", "b", "e", "d" })
		T.expect(rangeKeys(10, 30, 10, 0)).toEqual({ "a", "b", "e" })
		T.expect(rangeKeys(nil, nil, 2, 0)).toEqual({ "c", "a" })
		T.expect(rangeKeys(10, nil, 10, 60)).toEqual({ "a", "b", "d" })
		T.expect(rangeKeys(30, nil, 10, 0)).toEqual({})
	end)
end)

T.describe("Leaderboard playtime (S156, removed in powroty/rankingi)", function()
	T.it("has no board or tab that rewards time in the game", function()
		T.expect(Leaderboards.get("playtime")).toBeNil()
		T.expect((Leaderboard.SCORERS :: any).playtime).toBeNil()
		for _, tab in Leaderboards.tabs do
			T.expect(tab.id ~= "playtime").toBe(true)
		end
	end)
end)

return nil
