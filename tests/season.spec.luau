--!strict
-- S152: the season pass rules (Logic/Season) on the data of Data/Seasons: the state, the season clock, points with the
-- daily monster limit, the growing weekly cap and the catch-up, claiming both tracks, buying the premium track.

local Market = require("../src/shared/Data/Market")
local Season = require("../src/shared/Logic/Season")
local Seasons = require("../src/shared/Data/Seasons")
local T = require("./Test")
local Time = require("../src/shared/Logic/Time")

local def = Seasons.get("s1") :: Seasons.SeasonDef
local DAY = 86400
local WEEK = Seasons.WEEK
local START = def.start
local TP = Seasons.TIER_POINTS

-- A state of season 1 with `points` (and `premium`); every weekly challenge done, so the base rules show alone.
local function at(points: number, premium: boolean?): any
	local s = Season.fresh("s1")
	s.points = points
	s.premium = premium == true
	for week = 1, def.weeks do
		local row = {}
		for _, c in Season.challenges(def, week) do
			row[c.id] = c.goal
		end
		s.ch[tostring(week)] = row
	end
	return s
end

-- The points gained and the reason of an add.
local function cut(_: any, gained: number, why: string?): { any }
	return { gained, why }
end

T.describe("Season data (S152)", function()
	T.it("season 1: Monday 2 November 2026 00:00 UTC, 12 weeks, 50 tiers; season 2 starts when it ends", function()
		T.expect({ def.weeks, def.tiers, def.nameKey }).toEqual({ 12, 50, "season.s1.name" })
		local s2 = Seasons.get("s2") :: Seasons.SeasonDef
		T.expect({ s2.start, s2.weeks, s2.tiers }).toEqual({ Season.ends(def), 8, 50 })
		T.expect({ Time.civil(s2.start) }).toEqual({ 2027, 1, 25 })
		-- no day without a season from the first one on
		for i = 1, #Seasons.list - 1 do
			T.expect(Seasons.list[i + 1].start).toBe(Season.ends(Seasons.list[i]))
		end
		T.expect({ Time.civil(START) }).toEqual({ 2026, 11, 2 })
		T.expect(Time.weekStart(Time.weekNumber(START))).toBe(START)
		for _, d in Seasons.list do
			T.expect({ d.id, Time.weekStart(Time.weekNumber(d.start)) == d.start }).toEqual({ d.id, true })
		end
	end)

	T.it("a reward on every tier of both tracks, a look on the last; the Cloak of Luring never on premium", function()
		for _, d in Seasons.list do
			for tier = 1, d.tiers do
				T.expect({ d.id, tier, d.rewards.free[tier] ~= nil, d.rewards.premium[tier] ~= nil }).toEqual({
					d.id,
					tier,
					true,
					true,
				})
				T.expect({ d.id, tier, (d.rewards.premium[tier] :: Seasons.Reward).kind ~= "lure" }).toEqual({
					d.id,
					tier,
					true,
				})
			end
			T.expect({ d.id, (d.rewards.premium[d.tiers] :: Seasons.Reward).kind }).toEqual({ d.id, "cosmetic" })
			T.expect({ d.id, (d.rewards.free[d.tiers] :: Seasons.Reward).kind }).toEqual({ d.id, "cosmetic" })
			T.expect({ d.id, d.star ~= nil }).toEqual({ d.id, true })
		end
	end)

	T.it("season 1 keeps what its players claimed: the first pass's looks on their tiers", function()
		local free: { [number]: string } = {
			[6] = "emote_s1_breath",
			[12] = "dye_s1_glacier",
			[20] = "frame_s1_rime",
			[30] = "levelup_s1_hoarfrost",
			[40] = "title_s1_veteran",
		}
		local premium: { [number]: string } = {
			[1] = "frame_s1_hoarfrost",
			[5] = "emote_s1_brushfrost",
			[11] = "dye_s1_midnight",
			[14] = "trail_s1_snowdrift",
			[17] = "title_s1_frostwarden",
			[20] = "outfit_s1_frostwarden",
			[23] = "weapon_s1_rime",
			[27] = "mountskin_s1_frost",
			[31] = "pet_s1_snowfox",
			[35] = "levelup_s1_aurora",
			[40] = "aura_s1_winterheart",
		}
		for tier, id in free do
			T.expect({ tier, def.rewards.free[tier] }).toEqual({ tier, { kind = "cosmetic", id = id } })
		end
		for tier, id in premium do
			T.expect({ tier, def.rewards.premium[tier] }).toEqual({ tier, { kind = "cosmetic", id = id } })
		end
		-- the even free fillers of the first pass: Stones x3 and an hour of the Cloak in turn
		T.expect(def.rewards.free[2]).toEqual({ kind = "item", id = "stone_return", n = 3 })
		T.expect(def.rewards.free[4]).toEqual({ kind = "lure", seconds = 3600 })
		T.expect(def.rewards.free[8]).toEqual({ kind = "item", id = "stone_return", n = 3 })
		T.expect(def.rewards.free[38]).toEqual({ kind = "item", id = "stone_return", n = 3 })
		-- an old saved claim of tier 40 is kept (tiers up to 50 now)
		T.expect(Season.sanitize({ id = "s1", free = { ["40"] = true, ["50"] = true } }).free).toEqual({
			["40"] = true,
			["50"] = true,
		})
	end)

	T.it("at, next and lastEnded", function()
		T.expect(Seasons.at(START - 1)).toBeNil()
		T.expect((Seasons.at(START) :: any).id).toBe("s1")
		T.expect((Seasons.at(Season.ends(def) - 1) :: any).id).toBe("s1")
		T.expect((Seasons.at(Season.ends(def)) :: any).id).toBe("s2")
		local last = Seasons.list[#Seasons.list]
		T.expect(Seasons.at(Season.ends(last))).toBeNil()
		T.expect((Seasons.next(START - 1) :: any).id).toBe("s1")
		T.expect((Seasons.next(START) :: any).id).toBe("s2")
		T.expect(Seasons.lastEnded(Season.ends(def) - 1)).toBeNil()
		T.expect((Seasons.lastEnded(Season.ends(def)) :: any).id).toBe("s1")
	end)
end)

T.describe("Season state (S152)", function()
	T.it("sanitize repairs rubbish", function()
		local s = Season.sanitize({
			id = "s1",
			points = -5.5,
			day = "x",
			dayKill = 0 / 0,
			premium = "yes",
			free = { [2] = true, ["4"] = true, [0] = true, [51] = true, ["x"] = true, [6] = false, [1.5] = true },
			prem = "nope",
			mailed = { s0 = true, [3] = true, bad = 1 },
		})
		T.expect(s).toEqual({
			id = "s1",
			points = 0,
			day = 0,
			dayKill = 0,
			dayPts = 0,
			win = 0,
			over = 0,
			star = false,
			premium = false,
			free = { ["2"] = true, ["4"] = true },
			prem = {},
			mailed = { s0 = true },
			ch = {},
		})
		T.expect(Season.sanitize(nil)).toEqual(Season.fresh(""))
		T.expect(Season.sanitize({ points = 1234.9 }).points).toBe(1234)
	end)

	T.it("roll keeps the running season and starts a clean one otherwise (mailed stays)", function()
		local mid = START + 3 * DAY
		local same = Season.roll(at(5000), mid)
		T.expect(same.points).toBe(5000)
		local old = Season.sanitize({ id = "s0", points = 9000, premium = true, mailed = { s0 = true } })
		local new = Season.roll(old, mid)
		T.expect(new).toEqual({
			id = "s1",
			points = 0,
			day = 0,
			dayKill = 0,
			dayPts = 0,
			win = 0,
			over = 0,
			star = false,
			premium = false,
			free = {},
			prem = {},
			mailed = { s0 = true },
			ch = {},
		})
		T.expect(old.points).toBe(9000)
		T.expect(Season.roll(at(5000), Season.ends(def)).id).toBe("s2")
		T.expect(Season.roll(at(5000), Season.ends(Seasons.list[#Seasons.list])).id).toBe("")
		T.expect(Season.roll(nil, START - 1).id).toBe("")
	end)
end)

T.describe("Season clock (S152)", function()
	T.it("week, tierOf, capAt and the line at the edges", function()
		T.expect(Season.week(def, START - 1)).toBe(0)
		T.expect(Season.week(def, START)).toBe(1)
		T.expect(Season.week(def, START + WEEK - 1)).toBe(1)
		T.expect(Season.week(def, START + WEEK)).toBe(2)
		T.expect(Season.week(def, Season.ends(def) - 1)).toBe(12)
		T.expect(Season.week(def, Season.ends(def) + WEEK)).toBe(12)
		T.expect(Season.ends(def)).toBe(START + 12 * WEEK)
		T.expect({ Season.tierOf(0, def), Season.tierOf(999, def), Season.tierOf(1000, def) }).toEqual({ 0, 0, 1 })
		T.expect(Season.tierOf(10 ^ 9, def)).toBe(50)
		T.expect(Season.progress(12345)).toBe(345)
		T.expect(Season.capAt(def, START)).toBe(7000)
		T.expect(Season.capAt(def, START + 2 * WEEK)).toBe(21000)
		T.expect(Season.capAt(def, Season.ends(def) - 1)).toBe(50 * TP)
		T.expect(Season.lineAt(def, START)).toBe(0)
		T.expect(Season.lineAt(def, START + 6 * WEEK)).toBe(math.floor(0.6 * 50 * TP * 0.5))
	end)
end)

T.describe("Season points (S152)", function()
	local day3 = START + 2 * DAY + 3600

	T.it("a source gives its points, n times, never changing the input", function()
		local s = at(0)
		-- at the very start the catch-up line is 0
		local out, gained, why = Season.add(s, def, "quest", START)
		T.expect({ out.points, gained, why }).toEqual({ Seasons.POINTS.quest, Seasons.POINTS.quest, nil })
		T.expect(s.points).toBe(0)
		local more, n = Season.add(out, def, "daily", START, 3)
		T.expect(n).toBe(3 * Seasons.POINTS.daily)
		T.expect(more.points).toBe(Seasons.POINTS.quest + 3 * Seasons.POINTS.daily)
	end)

	T.it("unknown source and no season", function()
		T.expect(cut(Season.add(at(0), def, "robux", day3))).toEqual({ 0, "unknown" })
		T.expect(cut(Season.add(at(0), nil, "quest", day3))).toEqual({ 0, "noSeason" })
		T.expect(cut(Season.add(at(0), def, "quest", START - 1))).toEqual({ 0, "noSeason" })
		T.expect(cut(Season.add(at(0), def, "quest", Season.ends(def)))).toEqual({ 0, "noSeason" })
		T.expect(cut(Season.add(Season.fresh("s0"), def, "quest", day3))).toEqual({ 0, "noSeason" })
	end)

	T.it("the daily monster limit, reset at UTC midnight; Elite II and the rest are not limited", function()
		local limit = Seasons.LIMITS.killPerDay
		local s = at(5000) -- above the line: no catch-up
		local now = START + 3 * DAY + 3600
		local out, gained, why = Season.add(s, def, "kill", now, limit) -- 2 x limit points asked
		T.expect({ gained, why, out.dayKill }).toEqual({ limit, "killCap", limit })
		local again, g2, why2 = Season.add(out, def, "elite", now + 60)
		T.expect({ g2, why2 }).toEqual({ 0, "killCap" })
		local e2, g3 = Season.add(again, def, "elite2", now + 60)
		T.expect(g3).toBe(Seasons.POINTS.elite2)
		local midnight = Time.nextDayAt(now)
		local _, g4, why4 = Season.add(e2, def, "kill", midnight - 1)
		T.expect({ g4, why4 }).toEqual({ 0, "killCap" })
		local next, g5, why5 = Season.add(e2, def, "kill", midnight)
		T.expect({ g5, why5, next.dayKill }).toEqual({ Seasons.POINTS.kill, nil, Seasons.POINTS.kill })
	end)

	T.it("the growing cap: 7000 in week 1, 21 000 in week 3; the rest becomes season stars", function()
		local cap = Seasons.LIMITS.weekCap
		local nearly = at(cap - 10)
		local out, gained, why, info = Season.add(nearly, def, "weekly", START + 5 * DAY)
		T.expect({ out.points, gained, why, info.over, out.over }).toEqual({
			cap,
			10,
			"cap",
			Seasons.POINTS.weekly - 10,
			Seasons.POINTS.weekly - 10,
		})
		-- the first win of the day at the cap: all of it into stars
		local more, none, why2, info2 = Season.add(out, def, "worldBoss", START + WEEK - 1)
		T.expect({ none, why2, info2.firstWin }).toEqual({ 0, "cap", true })
		T.expect(more.over).toBe(out.over + Seasons.POINTS.worldBoss + Seasons.POINTS.firstWin)
		local week2, g = Season.add(out, def, "weekly", START + WEEK)
		T.expect(g).toBe(Seasons.POINTS.weekly)
		T.expect(week2.points).toBe(cap + Seasons.POINTS.weekly)
		-- a player who did not play the first two weeks may hold 21 000 in week 3 (catch-up of missed weeks)
		local late = at(3 * cap - 100)
		local full, g3, why3 = Season.add(late, def, "weekly", START + 2 * WEEK + DAY)
		T.expect({ full.points, g3, why3 }).toEqual({ 3 * cap, 100, "cap" })
		-- never above the last tier: after it every point is a star point ("stars", no cap message)
		local last, g4, why4 = Season.add(at(50 * TP - 5), def, "weekly", Season.ends(def) - 1)
		T.expect({ last.points, g4, why4, last.over }).toEqual({ 50 * TP, 5, "cap", Seasons.POINTS.weekly - 5 })
		local after, g5, why5 = Season.add(last, def, "quest", Season.ends(def) - 1)
		T.expect({ after.points, g5, why5, after.over }).toEqual({
			50 * TP,
			0,
			"stars",
			last.over + Seasons.POINTS.quest,
		})
	end)

	T.it("catch-up x1.5 below the line, up to the line, nothing above it", function()
		local now = START + 6 * WEEK -- half of season 1: line 0.6 x 50 000 x 0.5
		local line = Season.lineAt(def, now)
		T.expect(line).toBe(15000)
		local _, g1 = Season.add(at(0), def, "weekly", now)
		T.expect(g1).toBe(math.floor(Seasons.POINTS.weekly * Seasons.CATCHUP.mul))
		local _, g2 = Season.add(at(line - 50), def, "weekly", now)
		T.expect(g2).toBe(Seasons.POINTS.weekly + 50)
		local _, g3 = Season.add(at(line), def, "weekly", now)
		T.expect(g3).toBe(Seasons.POINTS.weekly)
		local _, g4 = Season.add(at(line + 1), def, "weekly", now)
		T.expect(g4).toBe(Seasons.POINTS.weekly)
		-- the catch-up counts against the daily monster limit like any point
		local s, g5 = Season.add(at(0), def, "kill", now, Seasons.LIMITS.killPerDay)
		T.expect({ g5, s.dayKill }).toEqual({ Seasons.LIMITS.killPerDay, Seasons.LIMITS.killPerDay })
		-- the flat bonuses are never multiplied
		local _, g6 = Season.add(at(0), def, "boss", now)
		T.expect(g6).toBe(math.floor(Seasons.POINTS.boss * Seasons.CATCHUP.mul) + Seasons.POINTS.firstWin)
	end)

	T.it("the first win of the day: once a UTC day, from a won fight only", function()
		local now = START + 3 * DAY + 3600
		local s = at(5000)
		local a, g1, _, i1 = Season.add(s, def, "boss", now)
		T.expect({ g1, i1.firstWin, a.win }).toEqual({
			Seasons.POINTS.boss + Seasons.POINTS.firstWin,
			true,
			Time.dayNumber(now),
		})
		local b, g2, _, i2 = Season.add(a, def, "worldEvent", now + 60)
		T.expect({ g2, i2.firstWin }).toEqual({ Seasons.POINTS.worldEvent, false })
		local _, g3, _, i3 = Season.add(b, def, "arenaWin", Time.nextDayAt(now))
		T.expect({ g3, i3.firstWin }).toEqual({ Seasons.POINTS.firstWin, true })
		local _, g4, _, i4 = Season.add(b, def, "quest", Time.nextDayAt(now))
		T.expect({ g4, i4.firstWin }).toEqual({ Seasons.POINTS.quest, false })
		-- an event without points of its own gives nothing more
		local _, g5 = Season.add(a, def, "arenaWin", now + 120)
		T.expect(g5).toBe(0)
	end)

	T.it(
		"weekly challenges: a rotation of 7, counted by their sources, done once, open until the season ends",
		function()
			for week = 1, def.weeks do
				local list = Season.challenges(def, week)
				T.expect(#list).toBe(Seasons.CHALLENGES_PER_WEEK)
				local seen: { [string]: boolean } = {}
				for _, c in list do
					T.expect({ week, c.id, seen[c.id] }).toEqual({ week, c.id, nil })
					seen[c.id] = true
				end
			end
			T.expect(Season.challenges(def, 0)).toEqual({})
			T.expect(Season.challenges(def, def.weeks + 1)).toEqual({})
			-- a challenge of week 1 that counts dailies
			local daily: Seasons.Challenge? = nil
			for _, c in Season.challenges(def, 1) do
				if table.find(c.sources, "daily") then
					daily = c
				end
			end
			T.expect(daily ~= nil).toBe(true)
			local c = daily :: Seasons.Challenge
			local s = at(25000) -- above the line of week 5, every other challenge done
			s.ch["1"][c.id] = nil
			local t = START + 4 * WEEK + DAY
			local a, g1, _, i1 = Season.add(s, def, "daily", t, c.goal - 1)
			T.expect({ g1, #i1.done, a.ch["1"][c.id] }).toEqual({ (c.goal - 1) * Seasons.POINTS.daily, 0, c.goal - 1 })
			-- finished in week 6: still counts (never expires before the end), once
			local t3 = START + 5 * WEEK + DAY
			local b, g2, _, i2 = Season.add(a, def, "daily", t3, 5)
			T.expect(table.find(i2.done, c.id) ~= nil).toBe(true)
			T.expect(b.ch["1"][c.id]).toBe(c.goal)
			T.expect(g2 >= 5 * Seasons.POINTS.daily + Seasons.POINTS.challenge).toBe(true)
			local _, _, _, i3 = Season.add(b, def, "daily", t3 + 60)
			T.expect(table.find(i3.done, c.id)).toBeNil()
			-- rows and the open ones of the earlier weeks
			local rows = Season.challengeRows(b, def, 1)
			T.expect(#rows).toBe(Seasons.CHALLENGES_PER_WEEK)
			T.expect(#Season.openEarlier(a, def, 6)).toBe(1)
			T.expect(Season.openEarlier(b, def, 6)).toEqual({})
			local open = Season.openEarlier(Season.fresh("s1"), def, 3)
			T.expect(#open).toBe(2 * Seasons.CHALLENGES_PER_WEEK)
			T.expect({ open[1].week, open[#open].week }).toEqual({ 1, 2 })
			-- sanitize keeps only the week's challenges, at most their goal
			local dirty =
				Season.sanitize({ id = "s1", ch = { ["1"] = { [c.id] = 999, nope = 3 }, ["99"] = { x = 1 } } })
			T.expect(dirty.ch).toEqual({ ["1"] = { [c.id] = c.goal } })
		end
	)

	T.it("season stars: STARS.points each, the star cosmetic once at STARS.reward", function()
		local s = at(50 * TP)
		s.over = Seasons.STARS.points * Seasons.STARS.reward - 10
		T.expect({ Season.stars(s) }).toEqual({ Seasons.STARS.reward - 1, Seasons.STARS.points - 10 })
		T.expect(Season.starDue(s, def)).toBe(false)
		local out = Season.add(s, def, "quest", START + DAY)
		T.expect((Season.stars(out))).toBe(Seasons.STARS.reward)
		T.expect(Season.starDue(out, def)).toBe(true)
		T.expect(Season.starDue(Season.markStar(out), def)).toBe(false)
		T.expect(Season.sanitize({ over = -5 }).over).toBe(0)
	end)

	T.it("today's points: tiers and stars of the UTC day", function()
		local now = START + 3 * DAY + 3600
		local a = Season.add(at(5000), def, "quest", now)
		local b = Season.add(a, def, "daily", now + 60, 2)
		T.expect(Season.today(b, now)).toBe(Seasons.POINTS.quest + 2 * Seasons.POINTS.daily)
		T.expect(Season.today(b, Time.nextDayAt(now))).toBe(0)
		local c = Season.add(b, def, "quest", Time.nextDayAt(now))
		T.expect(Season.today(c, Time.nextDayAt(now))).toBe(Seasons.POINTS.quest)
	end)

	T.it("the premium track never changes the points", function()
		for source in Seasons.POINTS do
			for _, points in { 0, 3000, 20000 } do
				local now = START + 3 * WEEK + 3600
				local _, a = Season.add(at(points, false), def, source, now, 3)
				local _, b = Season.add(at(points, true), def, source, now, 3)
				T.expect({ source, points, a }).toEqual({ source, points, b })
			end
		end
	end)
end)

T.describe("Season rewards (S152)", function()
	local now = START + 3 * WEEK

	T.it("canClaim: every refusal", function()
		local s = at(10 * TP)
		T.expect({ Season.canClaim(s, def, 2, "free", now) }).toEqual({ true, nil })
		T.expect({ Season.canClaim(s, def, 12, "free", now) }).toEqual({ false, "season.error.tier" })
		T.expect({ Season.canClaim(s, def, 3, "free", now) }).toEqual({ true, nil })
		T.expect({ Season.canClaim(s, def, 51, "premium", now) }).toEqual({ false, "season.error.noReward" })
		T.expect({ Season.canClaim(s, def, 2, "gold", now) }).toEqual({ false, "season.error.noReward" })
		T.expect({ Season.canClaim(s, def, 1, "premium", now) }).toEqual({ false, "season.error.noPremium" })
		local claimed = Season.claim(s, 2, "free")
		T.expect({ Season.canClaim(claimed, def, 2, "free", now) }).toEqual({ false, "season.error.claimed" })
		T.expect({ Season.canClaim(Season.fresh("s0"), def, 2, "free", now) }).toEqual({
			false,
			"season.error.noSeason",
		})
		local after = Season.claimUntil(def)
		T.expect({ Season.canClaim(s, def, 2, "free", after) }).toEqual({ true, nil })
		T.expect({ Season.canClaim(s, def, 2, "free", after + 1) }).toEqual({ false, "season.error.ended" })
		T.expect(after).toBe(Season.ends(def) + Seasons.GRACE_DAYS * 86400)
	end)

	T.it("premium tiers reached before the purchase are claimed afterwards", function()
		local s = at(25 * TP)
		T.expect({ Season.canClaim(s, def, 1, "premium", now) }).toEqual({ false, "season.error.noPremium" })
		local bought = Season.buy(s)
		for tier = 1, 25 do
			T.expect({ tier, Season.canClaim(bought, def, tier, "premium", now) }).toEqual({ tier, true })
		end
		T.expect({ Season.canClaim(bought, def, 26, "premium", now) }).toEqual({ false, "season.error.tier" })
	end)

	T.it("claimable and unclaimed", function()
		local s = at(3 * TP)
		T.expect(Season.claimable(s, def)).toEqual({
			{ tier = 1, track = "free" },
			{ tier = 2, track = "free" },
			{ tier = 3, track = "free" },
		})
		local bought = Season.claim(Season.buy(s), 2, "free")
		local list = Season.claimable(bought, def)
		T.expect(#list).toBe(2 + 3)
		T.expect(list[1]).toEqual({ tier = 1, track = "free" })
		T.expect(list[2]).toEqual({ tier = 1, track = "premium" })
		local rewards = Season.unclaimed(bought, def)
		T.expect(#rewards).toBe(5)
		T.expect(rewards[2]).toEqual(def.rewards.premium[1])
		T.expect(Season.claimable(Season.fresh("s0"), def)).toEqual({})
		T.expect(Season.unclaimed(at(0), def)).toEqual({})
	end)

	T.it("pack: a full premium season's items fit one parcel; merged, split at the stack size, chunked", function()
		local full = at(def.tiers * TP, true)
		local counts: { Season.ItemCount } = {}
		for _, reward in Season.unclaimed(full, def) do
			if reward.kind == "item" and reward.id then
				table.insert(counts, { id = reward.id, n = reward.n or 1 })
			end
		end
		T.expect(#counts > Market.Mail.maxItemsPerParcel).toBe(true)
		local parcels = Season.pack(counts)
		T.expect(#parcels).toBe(1)
		T.expect(#parcels[1] <= Market.Mail.maxItemsPerParcel).toBe(true)
		T.expect(Season.pack({ { id = "stone_return", n = 3 }, { id = "stone_return", n = 5 } })).toEqual({
			{ { id = "stone_return", n = 8 } },
		})
		T.expect(Season.pack({ { id = "stone_return", n = 2000 } })).toEqual({
			{ { id = "stone_return", n = 999 }, { id = "stone_return", n = 999 }, { id = "stone_return", n = 2 } },
		})
		local bags = Season.pack({ { id = "backpack_20", n = 3 }, { id = "stone_return", n = 1 } }, 2)
		T.expect(bags).toEqual({
			{ { id = "backpack_20", n = 1 }, { id = "backpack_20", n = 1 } },
			{ { id = "backpack_20", n = 1 }, { id = "stone_return", n = 1 } },
		})
		T.expect(Season.pack({ { id = "stone_return", n = 0 } })).toEqual({})
	end)

	T.it("canBuy: a running season, once", function()
		local s = at(0)
		T.expect({ Season.canBuy(s, def, START) }).toEqual({ true, nil })
		T.expect({ Season.canBuy(s, def, Season.ends(def) - 1) }).toEqual({ true, nil })
		T.expect({ Season.canBuy(s, def, Season.ends(def)) }).toEqual({ false, "season.error.noSeason" })
		T.expect({ Season.canBuy(s, nil, START) }).toEqual({ false, "season.error.noSeason" })
		T.expect({ Season.canBuy(Season.buy(s), def, START) }).toEqual({ false, "season.error.owned" })
		T.expect({ Season.canBuy(Season.fresh("s0"), def, START) }).toEqual({ false, "season.error.noSeason" })
	end)
end)
