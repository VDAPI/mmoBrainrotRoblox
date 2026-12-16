--!strict
local PathData = require("../src/shared/Data/Paths")
local Quests = require("../src/shared/Data/Quests")
local TitleData = require("../src/shared/Data/Titles")
local UiPalette = require("../src/shared/Data/UiPalette")
local Titles = require("../src/shared/Logic/Titles")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

-- S138: a character whose leading direction (Logic/Paths.mainOf) is `pathId`: rows of that real path filled bottom-up
-- (first node of a choice row) up to MAIN_MIN_POINTS ranks; nil = no ranks (no leading direction).
local function leading(pathId: string?, title: string?): any
	local path = if pathId then PathData.get(pathId) else nil
	local nodes: { [string]: number } = {}
	local have = 0
	if path then
		for _, row in path.rows do
			for _, node in row.nodes do
				if have < PathData.MAIN_MIN_POINTS then
					nodes[node.id] = node.maxRank
					have += node.maxRank
				end
				if row.choice then
					break
				end
			end
		end
	end
	return {
		class = if path then path.class else "Mage",
		level = 100,
		title = title,
		path = { nodes = nodes, bp = {} },
	}
end

local function character(level: number, mainDone: number, kills: number, duels: number): any
	return {
		level = level,
		quests = { mainDone = mainDone },
		pvp = { kills = kills, deaths = 0, duelsWon = duels, duelsLost = 0 },
	}
end

T.describe("Titles", function()
	T.it("a fresh character has none", function()
		T.expect(#Titles.unlocked(character(1, 0, 0, 0))).toBe(0)
	end)

	T.it("unlocks by level, story, duels and PvP kills", function()
		-- Q-pierwsza-godzina: wolfAlpha (7) moved herbs (the sentinel's quest) to the 11th place
		local list = Titles.unlocked(character(50, 11, 10, 10))
		local set = {}
		for _, id in list do
			set[id] = true
		end
		T.expect(set.wanderer).toBe(true)
		T.expect(set.veteran).toBe(true)
		T.expect(set.champion).toBeNil()
		T.expect(set.sentinel).toBe(true)
		T.expect(set.duelist).toBe(true)
		T.expect(set.bloodied).toBe(true)
		T.expect(set.warlord).toBeNil()
	end)

	T.it("shows the chosen title only while unlocked", function()
		local c = character(30, 0, 0, 0)
		c.title = "adventurer"
		T.expect(Titles.shown(c)).toBe("adventurer")
		c.title = "legend"
		T.expect(Titles.shown(c)).toBeNil()
		c.title = "nope"
		T.expect(Titles.shown(c)).toBeNil()
	end)

	-- S102 (B6): story titles follow the quest positions, so story insertions never move their meaning
	T.it("the story title needs Vaelgrath", function()
		local def = TitleData.get("dragonbane")
		T.expect(def and def.req.value).toBe(Quests.Main.indexOf.vaelgrath)
	end)

	-- S105: Dragonbane exactly from vaelgrath; the finale's title from firstSpring, in the same shape
	T.it("dragonbane from vaelgrath, thornbearer from firstSpring (S105)", function()
		local Main = Quests.Main
		local function done(n: number): any
			return character(100, n, 0, 0)
		end
		T.expect(Titles.isUnlocked(done(Main.indexOf.vaelgrath - 1), "dragonbane")).toBe(false)
		T.expect(Titles.isUnlocked(done(Main.indexOf.vaelgrath), "dragonbane")).toBe(true)
		T.expect(Titles.isUnlocked(done(Main.indexOf.firstSpring - 1), "thornbearer")).toBe(false)
		T.expect(Titles.isUnlocked(done(Main.indexOf.firstSpring), "thornbearer")).toBe(true)
		local def = assert(TitleData.get("thornbearer"))
		T.expect(def.req).toEqual({ kind = "mainDone", value = Main.indexOf.firstSpring })
		T.expect(def.wiki).toBeNil() -- S109: published on the wiki
		-- right after Dragonbane on the list
		local at: { [string]: number } = {}
		for i, t in TitleData.list do
			at[t.id] = i
		end
		T.expect(at.thornbearer).toBe(at.dragonbane + 1)
		T.expect(en["title.thornbearer"] ~= nil and pl["title.thornbearer"] ~= nil).toBe(true)
	end)

	T.it("sentinel = the tutorial", function()
		local def = TitleData.get("sentinel")
		T.expect(def and def.req.value).toBe(Quests.Main.indexOf.herbs)
	end)

	T.it("ids are unique and every title has a rarity whose colour comes from UiPalette", function()
		local seen = {}
		for _, def in TitleData.list do
			T.expect(seen[def.id]).toBeNil()
			seen[def.id] = true
			T.expect({ def.id, Titles.rank(def.rarity) > 0 }).toEqual({ def.id, true })
			T.expect({ def.id, def.color }).toEqual({ def.id, (UiPalette.titleRarity :: any)[def.rarity] })
			T.expect(def.nameKey).toBe(`title.{def.id}`)
		end
	end)
end)

T.describe("Path titles (S59; S138: the leading direction)", function()
	-- two real Cleric directions (tree 2.0) under test titles (Titles reads the leading direction through Logic/Paths)
	local LIST: { any } = {
		{ id = "wanderer", nameKey = "title.wanderer", req = { kind = "level", value = 10 }, color = "#FFFFFF" },
		{
			id = "path_a",
			nameKey = "title.path_a",
			req = { kind = "mainPath", path = "healer" },
			color = "#FFFFFF",
		},
		{
			id = "path_b",
			nameKey = "title.path_b",
			req = { kind = "mainPath", path = "inquisitor" },
			color = "#FFFFFF",
		},
	}

	local function hero(main: string?, title: string?): any
		return leading(main, title)
	end

	-- powroty/tytuly 2026-12-15: nothing chosen = no title (it was the leading direction's title)
	T.it("nothing shows when nothing was chosen; the path title unlocks with its direction", function()
		local c = hero("healer", nil)
		T.expect(Titles.shown(c, LIST)).toBeNil()
		local set = {}
		for _, id in Titles.unlocked(c, LIST) do
			set[id] = true
		end
		T.expect(set.wanderer).toBe(true)
		T.expect(set.path_a).toBe(true)
		T.expect(set.path_b).toBeNil()
		-- no point in a direction: no direction leads, no path title (every class is on a tree since the Mage 2.0: one
		-- trunk point already leads, so MAIN_MIN_POINTS no longer applies)
		local thin = hero("healer", nil)
		table.clear(thin.path.nodes)
		T.expect(Titles.isUnlocked(thin, "path_a", LIST)).toBe(false)
		-- drzewka 2.0 (the Mage): the direction of the first trunk point leads, from one point on
		local mage = { class = "Mage", level = 100, path = { nodes = { runist_weaveRune = 1 }, bp = {} } }
		T.expect(Titles.isUnlocked(mage, "path_runist")).toBe(true)
	end)

	T.it("a choice, a hidden title and a choice that is no longer unlocked", function()
		T.expect(Titles.shown(hero("healer", "wanderer"), LIST)).toBe("wanderer")
		T.expect(Titles.shown(hero("healer", Titles.NONE), LIST)).toBeNil()
		local c = hero("healer", "path_a")
		T.expect(Titles.shown(c, LIST)).toBe("path_a")
		-- the other direction leads now: the chosen title locks and nothing shows (no fallback since powroty/tytuly)
		local other = hero("inquisitor", "path_a")
		T.expect(Titles.isUnlocked(other, "path_a", LIST)).toBe(false)
		T.expect(Titles.shown(other, LIST)).toBeNil()
		T.expect(Titles.shown(hero(nil, nil), LIST)).toBeNil()
		T.expect(Titles.shown({ level = 30 }, LIST)).toBeNil()
		T.expect(Titles.shown(nil, LIST)).toBeNil()
	end)

	T.it("game titles and paths point at each other", function()
		for _, def in TitleData.list do
			T.expect(def.id ~= Titles.NONE).toBe(true)
			local req: any = def.req
			if req.kind == "mainPath" then
				local path: any = PathData.byId[req.path]
				local ok = path ~= nil and path.titleId == def.id
				if req.branch ~= nil then
					-- drzewka 2.0: a branch title (path_standard: the Guardian's Banner branch)
					ok = false
					for _, branch in (if path then path.branches else nil) or {} do
						ok = ok or branch.id == req.branch
					end
				end
				T.expect({ id = def.id, ok = ok }).toEqual({ id = def.id, ok = true })
			end
		end
		for _, path in PathData.list do
			local def = TitleData.get(path.titleId)
			local req: any = def and def.req
			T.expect({ path = path.id, ok = req ~= nil and req.kind == "mainPath" and req.path == path.id }).toEqual({
				path = path.id,
				ok = true,
			})
			local key = `title.{path.titleId}`
			T.expect({ key = key, ok = (pl :: any)[key] ~= nil and (en :: any)[key] ~= nil }).toEqual({
				key = key,
				ok = true,
			})
		end
	end)
end)

T.describe("VIP title (S121)", function()
	local function hero(main: string?, title: string?): any
		return leading(main, title)
	end

	local function has(list: { string }, id: string): boolean
		return table.find(list, id) ~= nil
	end

	T.it("is unlocked only with the VIP context", function()
		local c = hero(nil, nil)
		T.expect(has(Titles.unlocked(c), "vip")).toBe(false)
		T.expect(has(Titles.unlocked(c, nil, { vip = false }), "vip")).toBe(false)
		T.expect(has(Titles.unlocked(c, nil, { vip = true }), "vip")).toBe(true)
		T.expect(Titles.isUnlocked(c, "vip")).toBe(false)
		T.expect(Titles.isUnlocked(c, "vip", nil, { vip = true })).toBe(true)
		local def = TitleData.get("vip")
		T.expect(def ~= nil and def.wiki == nil).toBe(true) -- S131: published with the VIP article
		T.expect((pl :: any)["title.vip"] ~= nil and (en :: any)["title.vip"] ~= nil).toBe(true)
	end)

	T.it("a chosen VIP title stops showing when VIP ends (no path fallback)", function()
		local withPath = hero(nil, "vip")
		T.expect(Titles.shown(withPath, nil, { vip = true })).toBe("vip")
		T.expect(Titles.shown(withPath, nil, { vip = false })).toBeNil()
		T.expect(Titles.shown(withPath)).toBeNil()
		local first = PathData.list[1]
		if first then
			local c = hero(first.id, "vip")
			T.expect(Titles.shown(c, nil, { vip = false })).toBeNil()
		end
	end)
end)

T.describe("Timed titles (S125)", function()
	local NOW = 1791763200

	local function timed(untilTs: number?, title: string?): any
		return {
			level = 1,
			title = title,
			timedTitles = if untilTs then { weekly_diligent = untilTs } else {},
			path = { nodes = {}, bp = {} },
		}
	end

	T.it("unlocks a timed title while its term is in the future", function()
		local def = TitleData.get("weekly_diligent") :: TitleData.TitleDef
		T.expect(def.req.kind).toBe("timed")
		T.expect(Titles.isUnlocked(timed(NOW + 10), "weekly_diligent", nil, { now = NOW })).toBe(true)
		T.expect(Titles.isUnlocked(timed(NOW - 1), "weekly_diligent", nil, { now = NOW })).toBe(false)
		T.expect(Titles.isUnlocked(timed(NOW), "weekly_diligent", nil, { now = NOW })).toBe(false)
		T.expect(Titles.isUnlocked(timed(nil), "weekly_diligent", nil, { now = NOW })).toBe(false)
		T.expect(Titles.isUnlocked({ level = 1 }, "weekly_diligent", nil, { now = NOW })).toBe(false)
		T.expect(table.find(Titles.unlocked(timed(NOW + 10), nil, { now = NOW }), "weekly_diligent") ~= nil).toBe(true)
		T.expect(Titles.timedUntil(timed(NOW + 10), "weekly_diligent")).toBe(NOW + 10)
		T.expect(Titles.timedUntil(timed(nil), "weekly_diligent")).toBeNil()
		T.expect(Titles.contextOf(nil, false, NOW).now).toBe(NOW)
	end)

	T.it("a chosen expired timed title stops showing", function()
		local c = timed(NOW - 5, "weekly_diligent")
		T.expect(Titles.shown(timed(NOW + 5, "weekly_diligent"), nil, { now = NOW })).toBe("weekly_diligent")
		T.expect(Titles.shown(c, nil, { now = NOW })).toBeNil()
	end)

	T.it("grants the later term and prunes only expired entries, never touching the input", function()
		local before = { weekly_diligent = NOW + 100, other = NOW - 1 }
		local granted = Titles.grantTimed(before, "weekly_diligent", NOW + 50)
		T.expect(granted.weekly_diligent).toBe(NOW + 100)
		T.expect(Titles.grantTimed(before, "weekly_diligent", NOW + 500).weekly_diligent).toBe(NOW + 500)
		T.expect(before.weekly_diligent).toBe(NOW + 100)
		T.expect(Titles.grantTimed(nil, "weekly_diligent", NOW)).toEqual({ weekly_diligent = NOW })
		local kept, removed = Titles.pruneTimed(before, NOW)
		T.expect(kept).toEqual({ weekly_diligent = NOW + 100 })
		T.expect(removed).toBe(true)
		local same, none = Titles.pruneTimed(kept, NOW)
		T.expect(same).toEqual(kept)
		T.expect(none).toBe(false)
		T.expect(before.other).toBe(NOW - 1)
	end)

	T.it("every timed title has its name and is on the wiki since S131", function()
		for _, def in TitleData.list do
			if def.req.kind == "timed" then
				T.expect({ def.id, pl[def.nameKey] ~= nil, en[def.nameKey] ~= nil }).toEqual({ def.id, true, true })
				T.expect({ def.id, def.wiki }).toEqual({ def.id, nil })
			end
		end
	end)
end)

T.describe("S128 arena season titles", function()
	T.it("unlocks a season title from character.arena.titles and names its season", function()
		T.expect(Titles.isUnlocked({ level = 50 }, "arena_gold")).toBe(false)
		local c: any = { level = 50, arena = { titles = { gold = "202611" } } }
		T.expect(Titles.isUnlocked(c, "arena_gold")).toBe(true)
		T.expect(Titles.isUnlocked(c, "arena_silver")).toBe(false)
		T.expect(Titles.argsOf(c, "arena_gold")).toEqual({ season = "202611" })
		T.expect(Titles.argsOf(c, "wanderer")).toBeNil()
		T.expect(Titles.argsOf(c, "arena_master")).toBeNil()
		local listed = Titles.unlocked(c)
		T.expect(table.find(listed, "arena_gold") ~= nil).toBe(true)
	end)

	T.it("every season title carries {season} in both languages, a plain name and stays off the wiki", function()
		local n = 0
		for _, def in TitleData.list do
			if def.seasonArg then
				n += 1
				for _, lang in { pl, en } do
					local text = lang[def.nameKey]
					T.expect({ def.id, text ~= nil and string.find(text, "{season}", 1, true) ~= nil }).toEqual({
						def.id,
						true,
					})
					T.expect({ def.id, lang[`{def.nameKey}.plain`] ~= nil }).toEqual({ def.id, true })
				end
			end
			if def.req.kind == "arenaSeason" then
				T.expect({ def.id, def.wiki, def.seasonArg }).toEqual({ def.id, nil, true }) -- S131: published
			end
		end
		T.expect(n).toBe(5)
	end)
end)

-- S151: achievement titles (req.kind "achievement"): a character achievement from character.ach.done, an account one
-- from the context (account.ach.done through Titles.contextOf)
T.describe("Achievement titles (S151)", function()
	T.it("a character achievement unlocks its title on that character only", function()
		local c = character(80, 0, 0, 0)
		T.expect(Titles.isUnlocked(c, "ach_elusive")).toBe(false)
		c.ach = { c = {}, s = {}, done = { dodge3 = 1700000000 } }
		T.expect(Titles.isUnlocked(c, "ach_elusive")).toBe(true)
		T.expect(Titles.isUnlocked(character(80, 0, 0, 0), "ach_elusive")).toBe(false)
	end)

	T.it("an account achievement unlocks its title for every character of the account", function()
		local account = { cosmetics = { owned = {} }, ach = { c = {}, s = {}, done = { worldBoss1 = 1 }, paid = {} } }
		local ctx = Titles.contextOf(account, false)
		T.expect(Titles.isUnlocked(character(1, 0, 0, 0), "ach_ancestorbane", nil, ctx)).toBe(true)
		T.expect(Titles.isUnlocked(character(1, 0, 0, 0), "ach_ancestorbane")).toBe(false)
		T.expect(Titles.isUnlocked(character(1, 0, 0, 0), "ach_ancestorbane", nil, Titles.contextOf({}, false)))
			.toBe(false)
	end)

	T.it("every achievement title names a deed or a Glory milestone with that title as reward", function()
		local Achievements = require("../src/shared/Data/Achievements")
		local n = 0
		for _, def in TitleData.list do
			if def.req.kind == "achievement" and def.legacy ~= true then
				n += 1
				local id = (def.req :: any).id
				local source: any = Achievements.get(id) or Achievements.milestone(id)
				T.expect({ def.id, source ~= nil and source.reward.title }).toEqual({ def.id, def.id })
				T.expect({ def.id, def.wiki }).toEqual({ def.id, nil })
				T.expect({ def.id, pl[def.nameKey] ~= nil, en[def.nameKey] ~= nil }).toEqual({ def.id, true, true })
				-- powroty/kronika: the Kronika's own titles carry their rarity
				if string.sub(def.id, 1, 3) == "kr_" then
					T.expect({ def.id, def.rarity ~= nil }).toEqual({ def.id, true })
				end
			end
		end
		-- S151: 7, audit lochy: + 4 boss feats, Q-powtarzalne: + 2 of the series of days; powroty/kronika: the deeds' and
		-- milestones' own titles (the 4 S151c bestiary regions are legacy since the merge with powroty/bestiariusz)
		T.expect(n >= 13).toBe(true)
	end)

	T.it("legacy titles: kept by whoever earned them, never a goal, listed only once unlocked", function()
		local Achievements = require("../src/shared/Data/Achievements")
		local Titles = require("../src/shared/Logic/Titles")
		local legacy = 0
		for _, def in TitleData.list do
			if def.legacy then
				legacy += 1
				T.expect({ def.id, def.req.kind, Achievements.get((def.req :: any).id) })
					.toEqual({ def.id, "achievement", nil })
				T.expect({ def.id, def.wiki }).toEqual({ def.id, false })
			end
		end
		T.expect(legacy).toBe(4)
		local function listed(character: any): boolean
			for _, e in Titles.catalog(character) do
				if e.id == "ach_lore_meadows" then
					return true
				end
			end
			return false
		end
		T.expect(listed({ level = 1, ach = { done = {} } })).toBe(false)
		T.expect(listed({ level = 1, ach = { done = { bestiary_meadows = 1 } } })).toBe(true)
	end)

	T.it("the old level, story, duel and PvP titles keep their requirements", function()
		local kinds = {
			wanderer = "level",
			adventurer = "level",
			veteran = "level",
			champion = "level",
			legend = "level",
			sentinel = "mainDone",
			dragonbane = "mainDone",
			thornbearer = "mainDone",
			duelist = "duelsWon",
			gladiator = "duelsWon",
			bloodied = "pvpKills",
			warlord = "pvpKills",
		}
		for id, kind in kinds do
			local def = TitleData.get(id)
			T.expect({ id, def and def.req.kind }).toEqual({ id, kind })
		end
	end)
end)

-- powroty/tytuly 2026-12-15 (audit "osiagniecia" §d): the catalog of every title, rarities, sources and names.
T.describe("Title catalog (powroty/tytuly)", function()
	local function ids(entries: { Titles.Entry }): { [string]: Titles.Entry }
		local out = {}
		for _, e in entries do
			out[e.id] = e
		end
		return out
	end

	T.it("lists every title, locked ones too, without the path titles of other classes", function()
		local c = leading("destroyer", "wanderer")
		local entries = Titles.catalog(c)
		local by = ids(entries)
		local expected = 0
		for _, def in TitleData.list do
			local req: any = def.req
			local path = if req.kind == "mainPath" then PathData.get(req.path) else nil
			-- merge powroty/kronika: a locked legacy title is not listed
			if def.legacy ~= true and (path == nil or path.class == c.class) then
				expected += 1
				T.expect({ def.id, by[def.id] ~= nil }).toEqual({ def.id, true })
			else
				T.expect({ def.id, by[def.id] }).toEqual({ def.id, nil })
			end
		end
		T.expect(#entries).toBe(expected)
		T.expect(by.wanderer.unlocked).toBe(true)
		T.expect(by.wanderer.current).toBe(true)
		T.expect(by.path_destroyer.unlocked).toBe(true)
		T.expect(by.thornbearer.unlocked).toBe(false)
		local have, total = Titles.counts(entries)
		T.expect(total).toBe(expected)
		T.expect(have).toBe(#Titles.unlocked(c))
	end)

	T.it("groups by rarity (legendary first), the unlocked first inside a group, exactly one current", function()
		local c = character(50, 0, 0, 0)
		c.title = "veteran"
		local entries = Titles.catalog(c)
		local currents = 0
		for i, e in entries do
			if e.current then
				currents += 1
				T.expect(e.id).toBe("veteran")
			end
			local nextOne = entries[i + 1]
			if nextOne then
				local a, b = Titles.rank(e.rarity), Titles.rank(nextOne.rarity)
				T.expect(a >= b).toBe(true)
				if a == b and not e.unlocked then
					T.expect({ e.id, nextOne.id, nextOne.unlocked }).toEqual({ e.id, nextOne.id, false })
				end
			end
		end
		T.expect(currents).toBe(1)
		T.expect(entries[1].rarity).toBe("legendary")
		-- a hidden title: nothing current
		c.title = Titles.NONE
		for _, e in Titles.catalog(c) do
			T.expect(e.current).toBe(false)
		end
		local legacy = 0
		for _, def in TitleData.list do
			if def.legacy then
				legacy += 1
			end
		end
		T.expect(#Titles.catalog(nil)).toBe(#TitleData.list - legacy)
	end)

	T.it("a title another system appends shows up by itself, with its source and secret flag", function()
		local LIST: { any } = {
			{ id = "a", nameKey = "title.wanderer", req = { kind = "level", value = 1 }, rarity = "common" },
			{
				id = "deed",
				nameKey = "title.legend",
				req = { kind = "achievement", id = "nope" },
				rarity = "legendary",
				source = { key = "title.src.tutorial" },
				secret = true,
			},
		}
		local entries = Titles.catalog(character(5, 0, 0, 0), LIST)
		T.expect(#entries).toBe(2)
		T.expect(entries[1].id).toBe("deed")
		T.expect(entries[1].secret).toBe(true)
		T.expect(entries[2].unlocked).toBe(true)
		T.expect((Titles.sourceOf(LIST[2]))).toBe("title.src.tutorial")
		-- an unknown achievement's name falls back to the plain line, never "{name}"
		local plain = { id = "x", nameKey = "title.legend", req = { kind = "achievement", id = "nope" } }
		T.expect((Titles.sourceOf(plain :: any))).toBe("title.src.achievement.any")
	end)

	T.it("a timed title carries its end while unlocked", function()
		local NOW = 1791763200
		local c = { level = 1, timedTitles = { weekly_diligent = NOW + 100 }, path = { nodes = {}, bp = {} } }
		local by = ids(Titles.catalog(c, nil, { now = NOW }))
		T.expect(by.weekly_diligent.unlocked).toBe(true)
		T.expect(by.weekly_diligent.untilTs).toBe(NOW + 100)
		T.expect(ids(Titles.catalog(c, nil, { now = NOW + 200 })).weekly_diligent.untilTs).toBeNil()
	end)

	T.it("every title has a source line in both languages whose names resolve", function()
		for _, def in TitleData.list do
			local key, args = Titles.sourceOf(def)
			T.expect({ def.id, pl[key] ~= nil, en[key] ~= nil }).toEqual({ def.id, true, true })
			for name, value in args or {} do
				if type(value) == "string" and string.sub(value, 1, 1) == "@" then
					local k = string.sub(value, 2)
					T.expect({ def.id, name, pl[k] ~= nil, en[k] ~= nil }).toEqual({ def.id, name, true, true })
				end
				T.expect({ def.id, string.find(pl[key], "{" .. name .. "}", 1, true) ~= nil }).toEqual({ def.id, true })
			end
			if string.find(pl[key], "{value}", 1, true) then
				T.expect({ def.id, args and args.value }).toEqual({ def.id, (def.req :: any).value })
			end
			-- the plain fallback of every kind exists too
			local any = `title.src.{def.req.kind}.any`
			T.expect({ any, pl[any] ~= nil, en[any] ~= nil }).toEqual({ any, true, true })
			T.expect({ def.id, pl[`title.rarity.{def.rarity}`] ~= nil }).toEqual({ def.id, true })
		end
	end)

	T.it("a bought title is at most rare; VIP and premium-shop titles are marked bought", function()
		for _, def in TitleData.list do
			if def.bought then
				T.expect({ def.id, Titles.rank(def.rarity) <= Titles.rank("rare") }).toEqual({ def.id, true })
			end
			if def.req.kind == "vip" then
				T.expect({ def.id, def.bought }).toEqual({ def.id, true })
			end
		end
		local Cosmetics = require("../src/shared/Data/Cosmetics")
		for _, def in TitleData.list do
			local req: any = def.req
			local cos = if req.kind == "cosmetic" then (Cosmetics :: any).get(req.id) else nil
			-- sold for Dragon Shards in the weekly wardrobe shop
			if cos and cos.weekly == true then
				T.expect({ def.id, def.bought }).toEqual({ def.id, true })
			end
		end
	end)

	T.it("names are unique in both languages, and VIP is not a title name", function()
		for _, lang in { pl, en } do
			local seen: { [string]: string } = {}
			for _, def in TitleData.list do
				local name = lang[if def.seasonArg then `{def.nameKey}.plain` else def.nameKey]
				T.expect({ def.id, seen[name] }).toEqual({ def.id, nil })
				seen[name] = def.id
				T.expect({ def.id, string.find(name, "VIP", 1, true) }).toEqual({ def.id, nil })
			end
		end
		-- audit "osiagniecia" #16: the repeated words stay once each (the arena's season series aside)
		for _, word in { "Strażnik", "Pogromca", "Weteran", "Gladiator", "Czempion" } do
			local n = 0
			for _, def in TitleData.list do
				if def.req.kind ~= "arenaSeason" and string.find(pl[def.nameKey], word, 1, true) then
					n += 1
				end
			end
			T.expect({ word, n <= 1 }).toEqual({ word, true })
		end
	end)

	T.it("a legendary title is drawn between two diamonds", function()
		T.expect(Titles.decorate("legendary", "X")).toBe("◆ X ◆")
		T.expect(Titles.decorate("epic", "X")).toBe("X")
		T.expect(Titles.decorate(nil, "X")).toBe("X")
		T.expect(Titles.RARITIES).toEqual({ "common", "rare", "epic", "legendary" })
	end)
end)

return nil
