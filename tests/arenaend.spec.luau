--!strict
-- The end of an arena match (audit arena_mecz 2026-12-15, owner: "akceptuję wszystkie zmiany"): Logic/ArenaEnd (the
-- "Match over" card's view, the surrender rule) and Logic/ArenaWait (the queue's "usually about N min"), plus the
-- server's wiring they rely on (the match waits returnDelay s on every server, the remotes, the texts).

local fs = require("@lune/fs")

local Arena = require("../src/shared/Data/Arena")
local ArenaEnd = require("../src/shared/Logic/ArenaEnd")
local ArenaWait = require("../src/shared/Logic/ArenaWait")
local Config = require("../src/shared/Config")
local Defs = require("../src/shared/Net/Definitions")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local function done(over: { [string]: any }?): { [string]: any }
	local m: { [string]: any } = {
		id = "m1",
		mode = "1v1",
		phase = "done",
		side = 1,
		score = { 2, 1 },
		names = { { "Aria" }, { "Borg" } },
		roundWins = { 1, 2, 1 },
		winner = 1,
		again = true,
		rating = { before = 1200, after = 1214, delta = 14, rated = true },
		tokens = 20,
		tokensReason = "arena.tokens.bonus",
	}
	for k, v in over or {} do
		m[k] = v
	end
	return m
end

T.describe("ArenaEnd: the Match over card", function()
	T.it("shows the outcome, the round dots, the rival and the score from the own side", function()
		local v = ArenaEnd.view(done()) :: ArenaEnd.View
		T.expect(v.outcome).toBe("win")
		T.expect(v.dots).toEqual({ "win", "loss", "win" })
		T.expect(v.mine).toBe(2)
		T.expect(v.theirs).toBe(1)
		T.expect(v.rival).toBe("Borg")
		local other = ArenaEnd.view(done({ side = 2 })) :: ArenaEnd.View
		T.expect(other.outcome).toBe("loss")
		T.expect(other.dots).toEqual({ "loss", "win", "loss" })
		T.expect(other.rival).toBe("Aria")
		T.expect(other.mine).toBe(1)
	end)

	T.it("reads the decided winner (a forfeit at 0:0 is no draw), a draw and a surrender", function()
		local forfeit = ArenaEnd.view(done({ score = { 0, 0 }, roundWins = {}, winner = 1 })) :: ArenaEnd.View
		T.expect(forfeit.outcome).toBe("win")
		T.expect(forfeit.dots).toEqual({})
		local draw = ArenaEnd.view(done({ score = { 1, 1 }, roundWins = { 1, 2, 0 }, winner = 0 })) :: ArenaEnd.View
		T.expect(draw.outcome).toBe("draw")
		T.expect(draw.dots).toEqual({ "win", "loss", "draw" })
		local quit = ArenaEnd.view(done({ quit = true, winner = 1 })) :: ArenaEnd.View
		T.expect(quit.outcome).toBe("loss")
		-- no winner field yet: the score decides
		T.expect((ArenaEnd.view(done({ winner = nil })) :: ArenaEnd.View).outcome).toBe("win")
	end)

	T.it("shows the rating with the tier and the way to the next one", function()
		local v = ArenaEnd.view(done()) :: ArenaEnd.View
		local r = v.rating :: ArenaEnd.Rating
		T.expect(r.before).toBe(1200)
		T.expect(r.after).toBe(1214)
		T.expect(r.delta).toBe(14)
		T.expect(r.tier).toBe("silver")
		T.expect(r.nextTier).toBe("gold")
		T.expect(r.missing).toBe(1300 - 1214)
		T.expect(math.abs(r.share - (1214 - 1100) / (1300 - 1100)) < 1e-9).toBe(true)
		local top = ArenaEnd.view(done({ rating = { before = 1790, after = 1800, delta = 10, rated = true } }))
		local tr = (top :: ArenaEnd.View).rating :: ArenaEnd.Rating
		T.expect(tr.tier).toBe("master")
		T.expect(tr.nextTier).toBeNil()
		T.expect(tr.share).toBe(1)
		-- before the server wrote the rating, the card waits without the row
		T.expect((ArenaEnd.view(done({ rating = false })) :: ArenaEnd.View).rating).toBeNil()
	end)

	T.it("shows the tokens with the day's bonus, or the reason there are none", function()
		local v = ArenaEnd.view(done()) :: ArenaEnd.View
		T.expect(v.tokens).toBe(20)
		T.expect(v.bonus).toBe(Arena.TOKENS.firstMul)
		T.expect(v.reason).toBeNil()
		local left = ArenaEnd.view(done({ tokens = 0, tokensReason = "arena.tokens.left" })) :: ArenaEnd.View
		T.expect(left.tokens).toBe(0)
		T.expect(left.bonus).toBeNil()
		T.expect(left.reason).toBe("arena.tokens.left")
	end)

	T.it("is no card while the match runs, for a spectator or after a tournament match", function()
		T.expect(ArenaEnd.view(done({ phase = "fight" }))).toBeNil()
		T.expect(ArenaEnd.view(done({ side = 0 }))).toBeNil()
		T.expect(ArenaEnd.view(done({ again = false }))).toBeNil()
		T.expect(ArenaEnd.view(nil)).toBeNil()
	end)
end)

T.describe("ArenaEnd: surrender (P4)", function()
	T.it("opens at SURRENDER.after s of a round's fight, once", function()
		local after = Arena.SURRENDER.after
		T.expect(after).toBe(30)
		T.expect(ArenaEnd.canSurrender("fight", 100, 100 + after - 0.5, false)).toBe("arena.surrender.early")
		T.expect(ArenaEnd.canSurrender("fight", 100, 100 + after, false)).toBeNil()
		T.expect(ArenaEnd.canSurrender("fight", 100, 100 + after + 60, true)).toBe("arena.surrender.notNow")
		for _, phase in { "countdown", "between", "done", "waiting" } do
			T.expect(ArenaEnd.canSurrender(phase, 100, 1000, false)).toBe("arena.surrender.notNow")
		end
		T.expect(ArenaEnd.canSurrender("fight", nil, 1000, false)).toBe("arena.surrender.notNow")
		T.expect(ArenaEnd.surrenderAt(100)).toBe(100 + after)
		T.expect(ArenaEnd.surrenderAt(nil)).toBeNil()
	end)
end)

T.describe("ArenaWait: the queue's usual time (P5)", function()
	T.it("uses the mode's typical wait until enough fresh samples exist", function()
		local w = ArenaWait.new()
		T.expect(ArenaWait.estimate(w, "1v1", 0)).toBe(Arena.WAIT.typical1v1)
		T.expect(ArenaWait.estimate(w, "3v3", 0)).toBe(Arena.WAIT.typical3v3)
		T.expect(ArenaWait.typical("nope")).toBe(Arena.WAIT.typical1v1)
		for i = 1, Arena.WAIT.minSamples - 1 do
			ArenaWait.record(w, "1v1", 10, i)
		end
		T.expect(ArenaWait.estimate(w, "1v1", 10)).toBe(Arena.WAIT.typical1v1)
		ArenaWait.record(w, "1v1", 40, 10)
		local mean = (10 * (Arena.WAIT.minSamples - 1) + 40) / Arena.WAIT.minSamples
		T.expect(ArenaWait.estimate(w, "1v1", 10)).toBe(mean)
		-- the other mode keeps its own
		T.expect(ArenaWait.estimate(w, "3v3", 10)).toBe(Arena.WAIT.typical3v3)
	end)

	T.it("keeps the newest samples and forgets old ones", function()
		local w = ArenaWait.new()
		for i = 1, Arena.WAIT.samples + 5 do
			ArenaWait.record(w, "1v1", i, 0)
		end
		T.expect(#w["1v1"]).toBe(Arena.WAIT.samples)
		T.expect(w["1v1"][1].wait).toBe(6)
		T.expect(ArenaWait.estimate(w, "1v1", Arena.WAIT.maxAge + 1)).toBe(Arena.WAIT.typical1v1)
		ArenaWait.record(w, "1v1", -5, 0) -- nonsense is ignored
		ArenaWait.record(w, "1v1", 0 / 0, 0)
		T.expect(#w["1v1"]).toBe(Arena.WAIT.samples)
	end)

	T.it("rounds to whole minutes, at least 1, and searches wider after wideAfter s", function()
		T.expect(ArenaWait.minutes(0)).toBe(1)
		T.expect(ArenaWait.minutes(60)).toBe(1)
		T.expect(ArenaWait.minutes(89)).toBe(1)
		T.expect(ArenaWait.minutes(90)).toBe(2)
		T.expect(ArenaWait.minutes(180)).toBe(3)
		T.expect(ArenaWait.wide(Arena.WAIT.wideAfter - 1)).toBe(false)
		T.expect(ArenaWait.wide(Arena.WAIT.wideAfter)).toBe(true)
	end)
end)

T.describe("Match end wiring (audit arena_mecz 2026-12-15)", function()
	T.it("waits returnDelay s on every server and offers the card's remotes", function()
		T.expect(Config.ArenaNet.returnDelay).toBe(8)
		local match = fs.readFile("src/server/Arena/Match.luau")
		T.expect(string.find(match, "local BACK_DELAY = Config.ArenaNet.returnDelay", 1, true) ~= nil).toBe(true)
		local defs: any = Defs
		for _, name in { "ArenaAgain", "ArenaSurrender", "ArenaReturnNow" } do
			local d = defs[name]
			T.expect({ name, type(d) == "table" and d.dir }).toEqual({ name, "c2s" })
		end
		local service = fs.readFile("src/server/Services/ArenaService.luau")
		for _, literal in
			{
				'Net.Handle("ArenaAgain", again)',
				'Net.Handle("ArenaSurrender", surrender)',
				"return releaseNow(player)",
				"arenaAgain",
			}
		do
			T.expect({ literal, string.find(service, literal, 1, true) ~= nil }).toEqual({ literal, true })
		end
	end)

	T.it("has every new text in both languages with the same placeholders", function()
		local keys = {
			"arena.end.win",
			"arena.end.loss",
			"arena.end.draw",
			"arena.end.rating",
			"arena.end.unrated",
			"arena.end.bonus",
			"arena.end.again",
			"arena.end.back",
			"arena.end.info",
			"arena.again.notNow",
			"arena.surrender.title",
			"arena.surrender.body",
			"arena.surrender.confirm",
			"arena.surrender.early",
			"arena.surrender.notNow",
			"arena.surrender.mate",
			"arena.surrender.done",
			"arena.queue.typical",
			"arena.queue.wide",
			"arena.panel.typical",
		}
		local function holes(text: string): string
			local list = {}
			for name in string.gmatch(text, "{(%w+)}") do
				table.insert(list, name)
			end
			table.sort(list)
			return table.concat(list, ",")
		end
		for _, key in keys do
			local a, b = (pl :: any)[key], (en :: any)[key]
			T.expect({ key, type(a), type(b) }).toEqual({ key, "string", "string" })
			T.expect({ key, holes(a) }).toEqual({ key, holes(b) })
		end
	end)
end)
