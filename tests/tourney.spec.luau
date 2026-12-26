--!strict
-- Champion's Tournament (S130, DESIGN-17 §8): the bracket (Logic/Bracket, with a simulation of tournaments of bots),
-- the rules (Logic/Tourney: phases, signups, the full list, rewards), the data, the save field and the source text of
-- the server modules (no purchases, every Roblox service in pcall, the S127 registry only).

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local AccountSchema = require("../src/shared/Logic/AccountSchema")
local Arena = require("../src/shared/Data/Arena")
local ArenaRules = require("../src/shared/Logic/ArenaRules")
local Bracket = require("../src/shared/Logic/Bracket")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local Rng = require("../src/shared/Logic/Rng")
local Schedule = require("../src/shared/Logic/Schedule")
local ScheduledEvents = require("../src/shared/Data/ScheduledEvents")
local T = require("./Test")
local Titles = require("../src/shared/Data/Titles")
local Tourney = require("../src/shared/Logic/Tourney")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local DAY = 86400
local TOURNEY = Arena.TOURNEY
local DEF = ScheduledEvents.get("tourney") :: ScheduledEvents.EventDef

local function keys(n: number): { string }
	local out = {}
	for i = 1, n do
		table.insert(out, `{i}_1`)
	end
	return out
end

local function sorted(list: { number }): { number }
	local copy = table.clone(list)
	table.sort(copy)
	return copy
end

T.describe("Tourney T1: the bracket", function()
	T.it("size and the standard seeding", function()
		for n, size in { [2] = 2, [3] = 4, [4] = 4, [5] = 8, [8] = 8, [9] = 16, [17] = 32, [32] = 32 } do
			T.expect({ n, Bracket.size(n) }).toEqual({ n, size })
		end
		T.expect(Bracket.order(8)).toEqual({ 1, 8, 4, 5, 2, 7, 3, 6 })
		T.expect(Bracket.order(4)).toEqual({ 1, 4, 2, 3 })
		for _, size in { 2, 4, 8, 16, 32 } do
			local order = Bracket.order(size)
			local expected = {}
			for i = 1, size do
				expected[i] = i
			end
			T.expect(sorted(order)).toEqual(expected)
			for j = 1, size // 2 do
				T.expect(order[j * 2 - 1] + order[j * 2]).toBe(size + 1)
			end
		end
	end)

	T.it("byes go to the top seeds, are decided at once and move on; never a bye against a bye", function()
		for n = 4, 32 do
			local seeds = keys(n)
			local b = Bracket.new(seeds)
			local byes = 0
			local winners: { [string]: boolean } = {}
			for _, m in b.matches do
				if m.round == 1 then
					T.expect({ n, m.id, m.a ~= nil or m.b ~= nil }).toEqual({ n, m.id, true })
					if m.reason == "bye" then
						byes += 1
						winners[m.winner :: string] = true
					end
				end
			end
			T.expect({ n, byes }).toEqual({ n, b.size - n })
			for i = 1, b.size - n do
				T.expect({ n, i, winners[seeds[i]] == true }).toEqual({ n, i, true })
			end
			-- the winner of a bye stands in its round-2 match
			for key in winners do
				local found = false
				for _, m in b.matches do
					if m.round == 2 and (m.a == key or m.b == key) then
						found = true
					end
				end
				T.expect({ n, key, found }).toEqual({ n, key, true })
			end
		end
	end)

	T.it("ready and report: only full matches, the winner moves on, bad reports fail", function()
		local b = Bracket.new(keys(6))
		for _, m in Bracket.ready(b) do
			T.expect(m.a ~= nil and m.b ~= nil and m.winner == nil).toBe(true)
		end
		local first = Bracket.ready(b)[1]
		local id, winner = first.id, first.a :: string
		Bracket.report(b, id, winner, "win")
		for _, m in Bracket.ready(b) do
			T.expect(m.id ~= id).toBe(true)
		end
		local inNext = false
		for _, m in b.matches do
			if m.round == 2 and (m.a == winner or m.b == winner) then
				inNext = true
			end
		end
		T.expect(inNext).toBe(true)
		-- twice, a stranger, a match without a pair
		T.expect((pcall(Bracket.report, b, id, winner, "win"))).toBe(false)
		local other = Bracket.ready(b)[1]
		T.expect((pcall(Bracket.report, b, other.id, "nobody", "win"))).toBe(false)
		local final = b.matches[#b.matches]
		T.expect((pcall(Bracket.report, b, final.id, "1_1", "win"))).toBe(false)
	end)

	T.it("withdraw: walkovers now or once the opponent is known; two absent; an absent final winner", function()
		-- a known opponent
		local b = Bracket.new({ "A", "B", "C", "D" }) -- A-D, B-C
		Bracket.withdraw(b, "D")
		T.expect(b.matches[1].winner).toBe("A")
		T.expect(b.matches[1].reason).toBe("walkover")
		-- an unknown opponent: A won, then left; B wins the final by walkover once known
		local c = Bracket.new({ "A", "B", "C", "D" })
		Bracket.report(c, 1, "A", "win")
		Bracket.withdraw(c, "A")
		T.expect(Bracket.done(c)).toBe(false)
		Bracket.report(c, 2, "B", "win")
		T.expect(Bracket.done(c)).toBe(true)
		T.expect(c.matches[3].reason).toBe("walkover")
		T.expect(Bracket.champion(c)).toBe("B")
		-- both gone at once (the same tick): the higher seed goes on (absent) and loses the next by walkover
		local d = Bracket.new({ "A", "B", "C", "D" })
		d.absent.A = true
		Bracket.withdraw(d, "D")
		T.expect(d.matches[1].winner).toBe("A")
		T.expect(d.matches[1].reason).toBe("walkover")
		Bracket.report(d, 2, "C", "win")
		T.expect(Bracket.champion(d)).toBe("C")
		-- a final won by an absent player: no champion
		local e = Bracket.new({ "A", "B" })
		e.absent.A = true
		Bracket.withdraw(e, "B")
		T.expect(Bracket.done(e)).toBe(true)
		T.expect(Bracket.champion(e)).toBeNil()
		T.expect((pcall(Bracket.new, { "A" }))).toBe(false)
	end)

	T.it("places: champion 1, finalist 2, semifinals 3, quarterfinals 5, round of 32 17", function()
		local function play(n: number): Bracket.Bracket
			local b = Bracket.new(keys(n))
			while not Bracket.done(b) do
				local m = Bracket.ready(b)[1]
				Bracket.report(b, m.id, m.a :: string, "win") -- the higher seed always wins
			end
			return b
		end
		local b8 = play(8)
		T.expect(Bracket.placeOf(b8, "1_1")).toBe(1)
		T.expect(Bracket.placeOf(b8, "2_1")).toBe(2)
		T.expect(Bracket.placeOf(b8, "3_1")).toBe(3)
		T.expect(Bracket.placeOf(b8, "4_1")).toBe(3)
		for i = 5, 8 do
			T.expect(Bracket.placeOf(b8, `{i}_1`)).toBe(5)
		end
		local b32 = play(32)
		T.expect(Bracket.placeOf(b32, "32_1")).toBe(17)
		T.expect(Bracket.placeOf(b32, "9_1")).toBe(9)
		local running = Bracket.new(keys(8))
		T.expect(Bracket.placeOf(running, "1_1")).toBeNil()
		T.expect({ Bracket.placeRange(b8, 5) }).toEqual({ 5, 8 })
		T.expect({ Bracket.placeRange(b8, 17) }).toEqual({ 17, 32 })
		T.expect({ Bracket.placeRange(b8, 3) }).toEqual({ 3, 4 })
	end)

	T.it("bots: 200 tournaments for every size 4..32 end well, the same seed the same way", function()
		local function run(n: number, seed: number): (Bracket.Bracket, number)
			local rng = Rng.new(seed)
			local b = Bracket.new(keys(n))
			local steps = 0
			while not Bracket.done(b) do
				steps += 1
				if steps > n then
					error(`n={n} seed={seed}: more than {n} steps`)
				end
				local ready = Bracket.ready(b)
				if #ready == 0 then
					error(`n={n} seed={seed}: stuck`)
				end
				local m = ready[rng:int(1, #ready)]
				if rng:chance(0.05) then
					Bracket.withdraw(b, if rng:chance(0.5) then m.a :: string else m.b :: string)
				else
					Bracket.report(b, m.id, if rng:chance(0.5) then m.a :: string else m.b :: string, "win")
				end
			end
			return b, steps
		end
		for n = 4, 32 do
			for i = 1, 200 do
				local seed = n * 1000 + i
				local b = run(n, seed)
				local fought, byes = 0, 0
				local lost: { [string]: number } = {}
				for _, m in b.matches do
					T.expect(m.winner ~= nil).toBe(true)
					if m.reason == "bye" then
						byes += 1
					else
						fought += 1
						local loser = if m.winner == m.a then m.b else m.a
						lost[loser :: string] = (lost[loser :: string] or 0) + 1
					end
				end
				for key, count in lost do
					if count > 1 then
						error(`n={n} seed={seed}: {key} lost {count} times`)
					end
				end
				if fought ~= n - 1 or byes ~= b.size - n then
					error(`n={n} seed={seed}: {fought} fought, {byes} byes`)
				end
				local champion = Bracket.champion(b)
				local places: { [number]: number } = {}
				for _, key in keys(n) do
					local place = Bracket.placeOf(b, key)
					if place == nil then
						error(`n={n} seed={seed}: {key} has no place`)
					end
					places[place :: number] = (places[place :: number] or 0) + 1
				end
				if champion then
					if places[1] ~= 1 or places[2] ~= 1 or places[3] ~= 2 then
						error(`n={n} seed={seed}: places 1/2/3 = {places[1]}/{places[2]}/{places[3]}`)
					end
				elseif places[1] ~= nil or places[2] ~= 2 then
					error(`n={n} seed={seed}: no champion, places 1/2 = {places[1]}/{places[2]}`)
				end
			end
			-- determinism
			local a1 = run(n, n * 1000 + 7)
			local a2 = run(n, n * 1000 + 7)
			T.expect(Bracket.view(a1)).toEqual(Bracket.view(a2))
		end
	end)

	T.it("the view has no absent / eliminated maps and encodes to JSON", function()
		local b = Bracket.new(keys(11))
		Bracket.withdraw(b, "11_1")
		local view = Bracket.view(b)
		T.expect(view.absent).toBeNil()
		T.expect(view.eliminated).toBeNil()
		local ok = pcall(serde.encode, "json", view)
		T.expect(ok).toBe(true)
	end)
end)

T.describe("Tourney T2: the rules", function()
	local THURSDAY = 1760000000 -- 2025-10-09 08:53 UTC, a Thursday
	local start = Tourney.startAt(THURSDAY)
	local w = TOURNEY.window

	T.it("the start is Saturday 20:00 Polish time; phases on their exact seconds; the id is the date", function()
		T.expect(Schedule.weekday(start)).toBe(6)
		-- 2025-10-11 is Polish summer time (UTC+2): 18:00 UTC; in winter (UTC+1) 19:00 UTC
		T.expect(start % DAY).toBe(18 * 3600)
		local winter = Tourney.startAt(1765800000) -- 2025-12-15, a Monday
		T.expect(Schedule.weekday(winter)).toBe(6)
		T.expect(winter % DAY).toBe(19 * 3600)
		T.expect(Schedule.clockIn(start, DEF.tz :: any)).toBe("20:00")
		T.expect(Schedule.clockIn(winter, DEF.tz :: any)).toBe("20:00")
		T.expect(Schedule.weekday(THURSDAY)).toBe(4)
		local function phase(t: number): string
			local p = Tourney.phaseAt(t)
			return p
		end
		T.expect(phase(start + w.open - 1)).toBe("idle")
		T.expect(phase(start + w.open)).toBe("signup")
		T.expect(phase(start + w.close - 1)).toBe("signup")
		T.expect(phase(start + w.close)).toBe("confirm")
		T.expect(phase(start + w.organize - 1)).toBe("confirm")
		T.expect(phase(start + w.organize)).toBe("inviting")
		T.expect(phase(start - 1)).toBe("inviting")
		T.expect(phase(start)).toBe("running")
		local p, nextStart = Tourney.phaseAt(start + DEF.duration)
		T.expect(p).toBe("idle")
		T.expect(nextStart).toBe(start + 7 * DAY)
		-- 2026-12-15 turniej_wdr: a Tuesday at the same hour is in the week's signups
		T.expect(phase(start - 4 * DAY)).toBe("signup")
		T.expect(Tourney.idOf(start)).toBe(Schedule.dateKey(start))
		T.expect(string.match(Tourney.idOf(start), "^%d%d%d%d%d%d%d%d$") ~= nil).toBe(true)
	end)

	T.it("canSignup / canUnsign: level first, then the phase, then a signup of this tournament", function()
		local id = Tourney.idOf(start)
		T.expect({ Tourney.canSignup({ level = 19, phase = "signup", signed = nil, id = id }) }).toEqual({
			false,
			"tourney.error.level",
		})
		T.expect({ Tourney.canSignup({ level = 20, phase = "inviting", signed = nil, id = id }) }).toEqual({
			false,
			"tourney.error.closed",
		})
		-- 2026-12-15 turniej_wdr: a late signup in the confirmation is taken (and confirmed by the server)
		T.expect({ Tourney.canSignup({ level = 20, phase = "confirm", signed = nil, id = id }) }).toEqual({
			true,
			nil,
		})
		T.expect({ Tourney.canSignup({ level = 30, phase = "signup", signed = { id = id }, id = id }) }).toEqual({
			false,
			"tourney.error.already",
		})
		T.expect({ Tourney.canSignup({ level = 30, phase = "signup", signed = { id = "20000101" }, id = id }) })
			.toEqual({
				true,
				nil,
			})
		T.expect({ Tourney.canSignup({ level = 19, phase = "inviting", signed = nil, id = id }) }).toEqual({
			false,
			"tourney.error.level",
		})
		T.expect({ Tourney.canUnsign({ phase = "inviting", signed = { id = id }, id = id }) }).toEqual({
			false,
			"tourney.error.closed",
		})
		T.expect({ Tourney.canUnsign({ phase = "signup", signed = nil, id = id }) }).toEqual({
			false,
			"tourney.error.notSigned",
		})
		T.expect({ Tourney.canUnsign({ phase = "signup", signed = { id = id }, id = id }) }).toEqual({ true, nil })
		T.expect({ Tourney.canUnsign({ phase = "confirm", signed = { id = id }, id = id }) }).toEqual({ true, nil })
	end)

	T.it("brackets are the arena's", function()
		for _, level in { 20, 39, 40, 59, 60, 79, 80, 100 } do
			T.expect(Tourney.bracketOf(level)).toBe(ArenaRules.bracketOf(level))
		end
		T.expect(Tourney.bracketOf(19)).toBeNil()
		T.expect(Tourney.rangeOf("20_39")).toBe("20–39")
	end)

	T.it("the sort key: the higher rating first, then the earlier signup; clamped; a week of signups fits", function()
		T.expect(Tourney.sortKey(1500, 10) < Tourney.sortKey(1400, 0)).toBe(true)
		T.expect(Tourney.sortKey(1500, 5) < Tourney.sortKey(1500, 6)).toBe(true)
		T.expect(Tourney.sortKey(-50, -10)).toBe(Tourney.sortKey(0, 0))
		T.expect(Tourney.sortKey(20000, 2000000)).toBe(Tourney.sortKey(9999, 999999))
		-- the whole signup week keeps the order of the signups (Monday before Friday) and stays below the next rating
		local week = -TOURNEY.window.open
		T.expect(Tourney.sortKey(1500, DAY) < Tourney.sortKey(1500, 5 * DAY)).toBe(true)
		T.expect(Tourney.sortKey(1500, week) < Tourney.sortKey(1499, 0)).toBe(true)
	end)

	T.it("pick: all under the cap; above it the 32 best ratings, ties by the signup time", function()
		local small: { Tourney.Entry } = {}
		for i = 1, 10 do
			table.insert(small, { key = `{i}_1`, rating = 1000 + i, t = i, name = "x", class = "warrior" })
		end
		local picked, over, threshold = Tourney.pick(small, TOURNEY.cap)
		T.expect(#picked).toBe(10)
		T.expect(#over).toBe(0)
		T.expect(threshold).toBeNil()
		local many: { Tourney.Entry } = {}
		for i = 1, 40 do
			table.insert(many, { key = `{i}_1`, rating = 1000 + i * 10, t = 100 - i, name = "x", class = "warrior" })
		end
		-- a tie at the border: two with the 32nd rating, the earlier signup gets in
		table.insert(many, { key = "late_1", rating = 1000 + 9 * 10, t = 500, name = "x", class = "warrior" })
		local p2, o2, t2 = Tourney.pick(many, TOURNEY.cap)
		T.expect(#p2).toBe(32)
		T.expect(#o2).toBe(9)
		T.expect(p2[1].key).toBe("40_1")
		T.expect(t2).toBe(1000 + 9 * 10)
		T.expect(p2[32].key).toBe("9_1")
		T.expect(o2[1].key).toBe("late_1")
		T.expect(Tourney.seedOrder(many)[1]).toBe("40_1")
	end)

	T.it("rewards: the data and the contract 200 / 100 / 50 SO, 30 tokens, 7 days", function()
		local r1 = Tourney.rewardsFor(1, true)
		T.expect(r1).toEqual({
			shards = 200,
			tokens = 30,
			title = "tourney_champion",
			titleDays = 7,
			cosmetics = { "aura_champion" },
		})
		local r2 = Tourney.rewardsFor(2, true)
		T.expect({ r2.shards, r2.tokens, r2.cosmetics }).toEqual({ 100, 30, { "frame_tourney" } })
		local r3 = Tourney.rewardsFor(3, true)
		T.expect({ r3.shards, r3.tokens, r3.title }).toEqual({ 50, 30, nil })
		local r5 = Tourney.rewardsFor(5, true)
		T.expect({ r5.shards, r5.tokens, #r5.cosmetics }).toEqual({ 0, TOURNEY.participantTokens, 0 })
		local none = Tourney.rewardsFor(1, false)
		T.expect({ none.shards, none.tokens, none.title, #none.cosmetics }).toEqual({ 0, 0, nil, 0 })
		T.expect(TOURNEY.rewards[1].shards).toBe(200)
		T.expect(TOURNEY.rewards[2].shards).toBe(100)
		T.expect(TOURNEY.rewards[3].shards).toBe(50)
		T.expect(TOURNEY.participantTokens).toBe(30)
		T.expect(TOURNEY.rewards[1].titleDays).toBe(7)
		-- owner 2026-12-11: shards scale with the players at the start (full at 16, at least 25 %); the title stays
		T.expect(Tourney.rewardsFor(1, true, 4).shards).toBe(50)
		T.expect(Tourney.rewardsFor(1, true, 8).shards).toBe(100)
		T.expect(Tourney.rewardsFor(1, true, 16).shards).toBe(200)
		T.expect(Tourney.rewardsFor(1, true, 32).shards).toBe(200)
		T.expect(Tourney.rewardsFor(1, true, 4).title).toBe("tourney_champion")
		T.expect(Tourney.rewardsFor(3, true, 6).shards).toBe(19)
	end)

	T.it("a signup of last week is stale on Wednesday; this week's is not while inviting", function()
		local last = Tourney.idOf(start - 7 * DAY)
		T.expect(Tourney.isStale({ id = last }, start + 4 * DAY)).toBe(true)
		T.expect(Tourney.isStale({ id = Tourney.idOf(start) }, start + w.organize + 10)).toBe(false)
		T.expect(Tourney.isStale(nil, start)).toBe(false)
		T.expect(Tourney.placeArg(1)).toBe("@tourney.place.1")
		T.expect(Tourney.placeArg(5)).toEqual({ key = "tourney.place.range", args = { from = 5, to = 8 } })
		T.expect(Tourney.roundKey(5, 5)).toBe("tourney.round.final")
		T.expect(Tourney.roundKey(1, 5)).toBe("tourney.round.r16")
		T.expect(Tourney.clockUtc(start)).toBe("18:00")
	end)
end)

T.describe("Tourney T3: data", function()
	T.it("the Saturday slot, overlapping no other event", function()
		T.expect(DEF.slots).toEqual({ { weekday = 6, hour = 20, minute = 0 } })
		T.expect(DEF.tz).toEqual({ std = 1, dst = 2 })
		T.expect(DEF.enabled).toBe(true)
		T.expect(DEF.blocksWorldEvents).toBe(false)
		T.expect(#DEF.warn).toBe(0)
		-- [start + open, start + duration) of the tournament against every other event's [start - quietBefore, end)
		local week = 3000
		for _, slot in DEF.slots do
			local s = Schedule.startOf(slot, week, DEF.tz)
			-- 2026-12-15 turniej_wdr: the week's signups overlap everything by design; the players are needed from the
			-- confirmation on
			local from, to = s + TOURNEY.window.close, s + DEF.duration
			for _, other in ScheduledEvents.list do
				if other.key ~= DEF.key then
					for _, os in other.slots do
						for w = week - 1, week + 1 do
							local o = Schedule.startOf(os, w, other.tz)
							local oFrom, oTo = o - other.quietBefore, o + other.duration
							T.expect({ other.key, from < oTo and to > oFrom }).toEqual({ other.key, false })
						end
					end
				end
			end
		end
	end)

	T.it("TOURNEY: cap, minimum, the window, fields", function()
		T.expect(TOURNEY.cap).toBe(32)
		T.expect(TOURNEY.minPlayers).toBe(4)
		local w = TOURNEY.window
		T.expect(w.open < w.close and w.close < w.organize and w.organize < 0).toBe(true)
		-- 2026-12-15 turniej_wdr: signups from Sunday 00:00, "I'm here" 19:30-19:55, the organizer 19:55
		T.expect(w.open).toBe(-(6 * DAY + 20 * 3600))
		T.expect(w.close).toBe(-1800)
		T.expect(w.organize).toBe(-300)
		T.expect(TOURNEY.mergeBelow).toBe(8)
		T.expect(w.invite).toBe(120)
		T.expect(TOURNEY.fields).toBe(4)
		for i = 1, TOURNEY.fields do
			T.expect(Arena.venue(`pit_{i}`) ~= nil).toBe(true)
		end
	end)

	T.it("the aura, the frame and the timed title exist, with names", function()
		local aura = Cosmetics.get("aura_champion") :: Cosmetics.Def
		local frame = Cosmetics.get("frame_tourney") :: Cosmetics.Def
		T.expect(aura.kind).toBe("aura")
		T.expect(frame.kind).toBe("frame")
		for _, def in { aura, frame } do
			T.expect(def.obtain ~= nil).toBe(true)
			T.expect({ def.nameKey, pl[def.nameKey] ~= nil, en[def.nameKey] ~= nil })
				.toEqual({ def.nameKey, true, true })
		end
		local title = Titles.get("tourney_champion")
		T.expect(title ~= nil).toBe(true)
		T.expect((title :: any).req.kind).toBe("timed")
		T.expect(pl["title.tourney_champion"] ~= nil and en["title.tourney_champion"] ~= nil).toBe(true)
		T.expect(Titles.get("champion") ~= nil).toBe(true) -- the level 75 title stays
		for _, r in TOURNEY.rewards do
			if r.title then
				T.expect(Titles.get(r.title) ~= nil).toBe(true)
			end
			for _, id in r.cosmetics or {} do
				T.expect({ id, Cosmetics.get(id) ~= nil }).toEqual({ id, true })
			end
		end
	end)
end)

T.describe("Tourney T5: the server source", function()
	local function read(path: string): string
		return fs.readFile(path)
	end
	local SERVICE = "src/server/Services/TourneyService.luau"
	local function serverFiles(): { string }
		local out = { SERVICE }
		for _, name in fs.readDir("src/server/Tourney") do
			if string.match(name, "%.luau$") then
				table.insert(out, `src/server/Tourney/{name}`)
			end
		end
		return out
	end

	T.it("nothing reads purchases or VIP; no own registry of reserved servers", function()
		for _, path in serverFiles() do
			local source = read(path)
			for _, word in { "HasVip", "HasPass", "Data.Products", "Products.", "ps_" } do
				T.expect({ path, word, string.find(source, word, 1, true) ~= nil }).toEqual({ path, word, false })
			end
		end
	end)

	T.it("Roblox services in pcall with a fake; the registry, the claim and the elixir block are wired", function()
		for _, name in { "Store", "Bus" } do
			local source = read(`src/server/Tourney/{name}.luau`)
			T.expect({ name, string.find(source, "pcall(", 1, true) ~= nil }).toEqual({ name, true })
			T.expect({ name, string.find(source, "fake", 1, true) ~= nil }).toEqual({ name, true })
		end
		local hall = read("src/server/Tourney/Hall.luau")
		T.expect(string.find(hall, "KeyStore.new(", 1, true) ~= nil).toBe(true)
		local service = read(SERVICE)
		for _, needle in { "ServerMode.register(", 'ServerMode.claim("tournament"', 'UseGuards.register("tourney"' } do
			T.expect({ needle, string.find(service, needle, 1, true) ~= nil }).toEqual({ needle, true })
		end
		local runner = read("src/server/Tourney/Runner.luau")
		for _, needle in { "Bracket.report", "Bracket.withdraw(", "RunMatch(" } do
			T.expect({ needle, string.find(runner, needle, 1, true) ~= nil }).toEqual({ needle, true })
		end
		local logic = read("src/shared/Logic/Tourney.luau")
		T.expect(string.find(logic, "os.time", 1, true)).toBeNil()
		T.expect(string.find(logic, "os.date", 1, true)).toBeNil()
		local blocks = require("../src/shared/Logic/UseBlocks")
		T.expect(blocks.PENDING.tourney).toBeNil()
	end)
end)

T.describe("Tourney T6: the save", function()
	T.it("character.tourney from the template and reconcile, without a migration", function()
		T.expect(AccountSchema.CURRENT).toBe(15) -- S132: 9 = class outfits; S134g: 10 = item effects; S134k: 11 = contracts; S137: 12 = skill points
		local fresh = AccountSchema.characterTemplate()
		T.expect((fresh :: any).tourney).toEqual({ played = 0, won = 0, best = 0 })
		local old: any = AccountSchema.accountTemplate()
		old.characters["1"] = AccountSchema.characterTemplate()
		old.characters["1"].tourney = nil
		T.expect(AccountSchema.migrate(old)).toEqual({})
		T.expect(old.characters["1"].tourney).toEqual({ played = 0, won = 0, best = 0 })
		local kept: any = AccountSchema.accountTemplate()
		kept.characters["1"] = AccountSchema.characterTemplate()
		kept.characters["1"].tourney =
			{ signed = { id = "20261017", bracket = "40_59" }, played = 3, won = 1, best = 1 }
		AccountSchema.migrate(kept)
		T.expect(kept.characters["1"].tourney.played).toBe(3)
		T.expect(kept.characters["1"].tourney.signed).toEqual({ id = "20261017", bracket = "40_59" })
	end)
end)

-- S131 (admin /tourney force): a forced real tournament runs on the same phase rule as the scheduled one.
T.describe("S131 forced tournament", function()
	local NOW = 1792058400 + 37 -- 2026-10-15 10:00:37 UTC (a Thursday)

	T.it("starts on a whole minute, its id is the date, f and the time, without an underscore", function()
		local startAt = Tourney.forceStart(NOW, 20)
		T.expect(startAt % 60).toBe(0)
		T.expect(startAt - NOW > 19 * 60 and startAt - NOW <= 20 * 60).toBe(true)
		local id = Tourney.forcedId(startAt)
		T.expect(id).toBe("20261015f1020")
		T.expect(string.find(id, "_", 1, true)).toBeNil()
		T.expect(id ~= Tourney.idOf(startAt)).toBe(true)
		T.expect(string.sub(id, 1, 8)).toBe(Schedule.dateKey(startAt))
	end)

	T.it("its signups are open at once and close at the usual offset", function()
		-- 2026-12-15 turniej_wdr: "I'm here" starts 30 min before the start (the admin's default is 40)
		local startAt = Tourney.forceStart(NOW, 40)
		T.expect(Tourney.phaseFor(startAt, NOW)).toBe("signup")
		T.expect(Tourney.phaseFor(Tourney.forceStart(NOW, 20), NOW)).toBe("confirm")
		local t = Tourney.times(startAt)
		T.expect(Tourney.phaseFor(startAt, t.close)).toBe("confirm")
		T.expect(Tourney.phaseFor(startAt, t.organize)).toBe("inviting")
		T.expect(Tourney.phaseFor(startAt, t.start)).toBe("running")
		T.expect(Tourney.phaseFor(startAt, t.ends)).toBe("idle")
	end)

	T.it("accepts whole minutes after the signup close only, at most three hours", function()
		local closeMin = -Arena.TOURNEY.window.close / 60
		T.expect(Tourney.forceMinutesOk(closeMin)).toBe(false)
		T.expect(Tourney.forceMinutesOk(closeMin + 1)).toBe(true)
		T.expect(Tourney.forceMinutesOk(180)).toBe(true)
		T.expect(Tourney.forceMinutesOk(181)).toBe(false)
		T.expect(Tourney.forceMinutesOk(20.5)).toBe(false)
	end)

	T.it("a signup for the known forced tournament is not stale until it ends", function()
		local startAt = Tourney.forceStart(NOW, 20)
		local f = { id = Tourney.forcedId(startAt), startAt = startAt }
		local signed = { id = f.id }
		T.expect(Tourney.isStale(signed, NOW)).toBe(true)
		T.expect(Tourney.isStale(signed, NOW, f)).toBe(false)
		T.expect(Tourney.isStale(signed, Tourney.times(startAt).start + 60, f)).toBe(false)
		T.expect(Tourney.isStale(signed, Tourney.times(startAt).ends, f)).toBe(true)
		T.expect(Tourney.isStale({ id = "20261008f1020" }, NOW, f)).toBe(true)
	end)

	T.it("phaseAt is phaseFor of the scheduled start", function()
		for _, offset in { -7200, -3000, -400, -100, 60, 4000 } do
			local phase, startAt = Tourney.phaseAt(NOW + offset)
			T.expect(phase).toBe(Tourney.phaseFor(startAt, NOW + offset))
		end
	end)
end)

-- 2026-12-15 turniej_wdr (owner: the audit's P3-P7 accepted: signups all week, "I'm here" on Saturday, the brackets
-- with fewer than 8 merged automatically, announcements before the start, the whole Hall, the safety stop by seeding).
T.describe("Tourney T7: weekly signups and I'm here", function()
	local WINTER = Tourney.startAt(1765800000) -- Saturday 2025-12-20 19:00 UTC (20:00 PL)
	local SUMMER = Tourney.startAt(1760000000) -- Saturday 2025-10-11 18:00 UTC (20:00 PL)
	local w = TOURNEY.window

	T.it("signups run from Sunday 00:00 PL to Saturday 19:30 PL, then I'm here until 19:55", function()
		for _, start in { WINTER, SUMMER } do
			local tz = DEF.tz :: any
			local open = start + w.open
			T.expect(Schedule.weekday(open + Schedule.utcOffset(open, tz) * 3600)).toBe(7) -- Sunday in Poland
			T.expect(Schedule.clockIn(open, tz)).toBe("00:00")
			T.expect(Schedule.clockIn(start + w.close, tz)).toBe("19:30")
			T.expect(Schedule.clockIn(start + w.organize, tz)).toBe("19:55")
			-- Monday, Wednesday and Saturday afternoon: the signups of this Saturday
			for _, before in { 5 * DAY, 3 * DAY, 4 * 3600 } do
				local phase, at = Tourney.phaseAt(start - before)
				T.expect({ before, phase, at }).toEqual({ before, "signup", start })
			end
			T.expect((Tourney.phaseAt(start + w.close))).toBe("confirm")
			T.expect((Tourney.phaseAt(start + w.organize))).toBe("inviting")
			-- after the tournament: an hour with nothing, then the next week's signups
			local after = start + DEF.duration
			local p1, next1 = Tourney.phaseAt(after)
			T.expect({ p1, next1 }).toEqual({ "idle", start + 7 * DAY })
			local p2, next2 = Tourney.phaseAt(start + 7 * DAY + w.open)
			T.expect({ p2, next2 }).toEqual({ "signup", start + 7 * DAY })
			T.expect(Tourney.phaseEnds("confirm", start)).toBe(start + w.organize)
		end
	end)

	T.it("I'm here only in the confirmation, for this tournament's signup, once", function()
		local id = Tourney.idOf(WINTER)
		T.expect({ Tourney.canConfirm({ phase = "signup", signed = { id = id }, id = id }) }).toEqual({
			false,
			"tourney.error.notConfirm",
		})
		T.expect({ Tourney.canConfirm({ phase = "inviting", signed = { id = id }, id = id }) }).toEqual({
			false,
			"tourney.error.notConfirm",
		})
		T.expect({ Tourney.canConfirm({ phase = "confirm", signed = nil, id = id }) }).toEqual({
			false,
			"tourney.error.notSigned",
		})
		T.expect({ Tourney.canConfirm({ phase = "confirm", signed = { id = "20000101" }, id = id }) }).toEqual({
			false,
			"tourney.error.notSigned",
		})
		T.expect({ Tourney.canConfirm({ phase = "confirm", signed = { id = id, here = true }, id = id }) }).toEqual({
			false,
			"tourney.error.already",
		})
		T.expect({ Tourney.canConfirm({ phase = "confirm", signed = { id = id }, id = id }) }).toEqual({ true, nil })
		T.expect(Tourney.signable("signup") and Tourney.signable("confirm")).toBe(true)
		T.expect(Tourney.signable("inviting") or Tourney.signable("running") or Tourney.signable("idle")).toBe(false)
	end)

	T.it("a signup of Monday is not stale on Saturday; last week's is", function()
		local id = Tourney.idOf(WINTER)
		T.expect(Tourney.isStale({ id = id }, WINTER - 5 * DAY)).toBe(false)
		T.expect(Tourney.isStale({ id = id }, WINTER + w.close + 60)).toBe(false)
		T.expect(Tourney.isStale({ id = Tourney.idOf(WINTER - 7 * DAY) }, WINTER - 5 * DAY)).toBe(true)
	end)

	T.it("announcements: a day, an hour, the confirmation and its last 15 min, each crossed once", function()
		local list = Tourney.reminders(WINTER)
		local keys = {}
		for _, r in list do
			table.insert(keys, r.key)
		end
		T.expect(keys).toEqual({ "day", "hour", "confirm", "confirmEnds" })
		T.expect(list[1].at).toBe(WINTER - DAY)
		T.expect(list[2].at).toBe(WINTER - 3600)
		T.expect(list[3].at).toBe(WINTER + w.close)
		T.expect(list[4].at).toBe(WINTER - TOURNEY.confirmWarn)
		-- 15 minutes before the organizer
		T.expect(WINTER + w.organize - list[4].at).toBe(15 * 60)
		local seen = 0
		for t = WINTER - DAY - 5, WINTER, 1 do
			seen += #Tourney.crossed(WINTER, t - 1, t)
		end
		T.expect(seen).toBe(4)
		T.expect(#Tourney.crossed(WINTER, WINTER - 2 * DAY, WINTER)).toBe(4)
		T.expect(#Tourney.crossed(WINTER, WINTER - DAY, WINTER - DAY)).toBe(0)
	end)
end)

T.describe("Tourney T8: merging the small brackets", function()
	local function counts(a: number, b: number, c: number, d: number): { [string]: number }
		return { ["20_39"] = a, ["40_59"] = b, ["60_79"] = c, ["80_100"] = d }
	end

	T.it("full brackets stay apart; empty ones are left out", function()
		T.expect(Tourney.groups(counts(8, 12, 20, 32))).toEqual({ { "20_39" }, { "40_59" }, { "60_79" }, { "80_100" } })
		T.expect(Tourney.groups(counts(0, 0, 0, 0))).toEqual({})
		T.expect(Tourney.groups(counts(0, 9, 0, 0))).toEqual({ { "40_59" } })
		-- alone and small: nothing to merge with (the caller cancels it under 4)
		T.expect(Tourney.groups(counts(3, 0, 0, 0))).toEqual({ { "20_39" } })
	end)

	T.it(
		"from the lowest bracket up a group under 8 takes the next one; a last small group joins the one before",
		function()
			-- 20-39 with 3 takes 40-59
			T.expect(Tourney.groups(counts(3, 10, 10, 10))).toEqual({ { "20_39", "40_59" }, { "60_79" }, { "80_100" } })
			-- 60-79 with 5 takes 80-100
			T.expect(Tourney.groups(counts(10, 9, 5, 20))).toEqual({ { "20_39" }, { "40_59" }, { "60_79", "80_100" } })
			-- the last one small: it joins the group before it
			T.expect(Tourney.groups(counts(10, 9, 12, 5))).toEqual({ { "20_39" }, { "40_59" }, { "60_79", "80_100" } })
			-- a group of 8 takes nothing more
			T.expect(Tourney.groups(counts(3, 5, 4, 4))).toEqual({ { "20_39", "40_59" }, { "60_79", "80_100" } })
			-- the audit's example: 20-59 and 60-100
			T.expect(Tourney.groups(counts(4, 5, 3, 6))).toEqual({ { "20_39", "40_59" }, { "60_79", "80_100" } })
			-- everything small: one bracket of all
			T.expect(Tourney.groups(counts(2, 1, 1, 2))).toEqual({ { "20_39", "40_59", "60_79", "80_100" } })
			-- an empty bracket in between is skipped: 20-39 meets 60-79
			T.expect(Tourney.groups(counts(5, 0, 6, 0))).toEqual({ { "20_39", "60_79" } })
		end
	)

	T.it("a merge never goes over the cap (nobody confirmed is left out by it)", function()
		T.expect(Tourney.groups(counts(5, 30, 0, 0))).toEqual({ { "20_39" }, { "40_59" } })
		T.expect(Tourney.groups(counts(5, 30, 6, 0))).toEqual({ { "20_39" }, { "40_59" }, { "60_79" } })
		T.expect(Tourney.groups(counts(5, 27, 0, 0))).toEqual({ { "20_39", "40_59" } })
		for a = 0, 12 do
			for b = 0, 12, 3 do
				for c = 0, 33, 11 do
					local cs = counts(a, b, c, 7)
					local total, seen = 0, 0
					for _, g in Tourney.groups(cs) do
						local n = 0
						for _, id in g do
							n += cs[id]
							seen += 1
						end
						T.expect(n <= TOURNEY.cap or #g == 1).toBe(true)
						total += n
					end
					T.expect(total).toBe(a + b + c + 7)
				end
			end
		end
	end)

	T.it("the range of a group, and the group of a bracket", function()
		T.expect(Tourney.groupRange({ "20_39", "40_59" })).toBe("20–59")
		T.expect(Tourney.groupRange({ "60_79", "80_100" })).toBe("60–100")
		T.expect(Tourney.groupRange({ "40_59" })).toBe("40–59")
		local groups = Tourney.groups(counts(4, 5, 3, 6))
		T.expect(Tourney.groupOf(groups, "80_100")).toEqual({ "60_79", "80_100" })
		T.expect(Tourney.groupOf({ { "20_39" } }, "40_59")).toBeNil()
	end)

	T.it("a cancelled bracket's confirmed get the participation tokens (rewardsFor nil place)", function()
		local r = Tourney.rewardsFor(nil, true, nil)
		T.expect({ r.shards, r.tokens, r.title }).toEqual({ 0, TOURNEY.participantTokens, nil })
	end)
end)

T.describe("Tourney T9: the Hall and the safety stop", function()
	T.it("titleCount: distinct tournaments of the same character, a merged group counted once", function()
		local hall = {
			["20_39"] = {
				{ id = "20261205", key = "1_1", userId = 1, name = "Ania" },
				{ id = "20261128", key = "1_1", userId = 1, name = "Ania" },
			},
			["40_59"] = { { id = "20261205", key = "1_1", userId = 1, name = "Ania" } }, -- the same merged final
			["60_79"] = { { id = "20261121", key = "1_2", userId = 1, name = "Zbyszek" } },
			["80_100"] = { { id = "20261114", userId = 2, name = "Bartek" } }, -- an old row without a key
		}
		T.expect(Tourney.titleCount(hall, { id = "20261212", key = "1_1", userId = 1, name = "Ania" })).toBe(3)
		T.expect(Tourney.titleCount(hall, { id = "20261205", key = "1_1", userId = 1, name = "Ania" })).toBe(2)
		T.expect(Tourney.titleCount(hall, { id = "20261212", key = "1_2", userId = 1, name = "Zbyszek" })).toBe(2)
		T.expect(Tourney.titleCount(hall, { id = "20261212", userId = 2, name = "Bartek" })).toBe(2)
		T.expect(Tourney.titleCount({}, { id = "20261212", key = "9_1", userId = 9, name = "Nowy" })).toBe(1)
		T.expect(TOURNEY.hallKeep >= 52 * 4).toBe(true)
	end)

	T.it("settleBySeed: every open match to the higher seed, a champion and every place", function()
		for n = 4, 32 do
			local b = Bracket.new(keys(n))
			-- a few fought results first: the lower seed wins the first ready match
			local first = Bracket.ready(b)[1]
			if first then
				Bracket.report(b, first.id, first.b :: string, "win")
			end
			Bracket.settleBySeed(b)
			T.expect({ n, Bracket.done(b) }).toEqual({ n, true })
			T.expect({ n, Bracket.champion(b) ~= nil }).toEqual({ n, true })
			for _, key in b.seeds do
				T.expect({ n, key, Bracket.placeOf(b, key) ~= nil }).toEqual({ n, key, true })
			end
			for _, m in b.matches do
				T.expect({ n, m.id, m.winner ~= nil }).toEqual({ n, m.id, true })
			end
		end
		-- no result at all: the top seed is the champion
		local b = Bracket.new(keys(8))
		Bracket.settleBySeed(b)
		T.expect(Bracket.champion(b)).toBe("1_1")
		T.expect(Bracket.placeOf(b, "2_1")).toBe(2)
		T.expect(b.matches[#b.matches].reason).toBe("seed")
		-- an absent player still loses to a present one
		local c = Bracket.new(keys(4))
		Bracket.withdraw(c, "1_1")
		Bracket.settleBySeed(c)
		T.expect(Bracket.champion(c)).toBe("2_1")
	end)
end)

T.describe("Tourney T10: the server wiring (2026-12-15)", function()
	T.it(
		"the organizer keeps the confirmed and merges; the handlers, the live bus and the seeding stop exist",
		function()
			local service = fs.readFile("src/server/Services/TourneyService.luau")
			for _, needle in
				{
					"Tourney.groups(",
					"e.here",
					'Net.Handle("TourneyHere"',
					'Net.Handle("TourneyWatch"',
					'Net.Handle("TourneyHall"',
					'op = "live"',
					"r.Finish()",
					"handle.Finish()",
					"Tourney.crossed(",
					"sendConsolation(",
				}
			do
				T.expect({ needle, string.find(service, needle, 1, true) ~= nil }).toEqual({ needle, true })
			end
			local bus = fs.readFile("src/server/Tourney/Bus.luau")
			T.expect(string.find(bus, '"live"', 1, true) ~= nil).toBe(true)
			local defs = fs.readFile("src/shared/Net/Definitions.luau")
			for _, name in { "TourneyHere", "TourneyWatch", "TourneyHall" } do
				T.expect({ name, string.find(defs, `{name} = `, 1, true) ~= nil }).toEqual({ name, true })
			end
			for _, key in
				{
					"tourney.here",
					"tourney.watch",
					"tourney.notConfirmed",
					"tourney.confirmNow",
					"tourney.phase.confirm",
					"tourney.announce.day",
					"tourney.announce.hour",
					"tourney.announce.confirm",
					"tourney.announce.confirmEnds",
					"tourney.hall.times",
					"mail.subject.tourneyCancelled",
				}
			do
				T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
			end
		end
	)
end)

return nil
