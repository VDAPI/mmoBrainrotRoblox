--!strict
-- powroty/bestiariusz 2026-12-15: the statistics book's records (Logic/Records): the kill streak since the last death,
-- today's kills, the strongest blow, the quickest dungeon boss fight, the deaths by creature and the last death; a
-- broken save is repaired.
local Records = require("../src/shared/Logic/Records")
local T = require("./Test")

local DAY = 86400

T.describe("Records (powroty/bestiariusz)", function()
	T.it("a missing or broken table is repaired in place", function()
		local branch: any = {}
		local rec = Records.of(branch)
		T.expect(branch.rec).toBe(rec)
		T.expect({ rec.streak, rec.best, rec.hit, rec.today }).toEqual({ 0, 0, 0, 0 })
		local bad: any =
			{ rec = { streak = -3, best = "x", fast = 5, deathsBy = "y", lastDeath = { map = 4 }, hitMap = 7 } }
		local fixed = Records.of(bad)
		T.expect({ fixed.streak, fixed.best, fixed.fast, fixed.deathsBy, fixed.lastDeath, fixed.hitMap })
			.toEqual({ 0, 0, {}, {}, nil, nil })
	end)

	T.it("kills grow the streak and today's count; a death ends the streak, the best stays", function()
		local rec = Records.of({})
		local now = 100 * DAY + 10
		T.expect(Records.kill(rec, now)).toEqual({ "streak", "best", "day", "today" })
		T.expect(Records.kill(rec, now)).toEqual({ "streak", "best", "today" })
		T.expect({ rec.streak, rec.best, Records.today(rec, now) }).toEqual({ 2, 2, 2 })
		T.expect(Records.death(rec, "meadows", now, "wolf")).toEqual({ "streak", "lastDeath", "deathsBy" })
		T.expect({ rec.streak, rec.best }).toEqual({ 0, 2 })
		Records.kill(rec, now)
		T.expect({ rec.streak, rec.best }).toEqual({ 1, 2 })
		-- a new day starts today's count again
		Records.kill(rec, now + DAY)
		T.expect(Records.today(rec, now + DAY)).toBe(1)
		T.expect(Records.today(rec, now + 2 * DAY)).toBe(0)
		-- the last Elite II slain
		T.expect(table.find(Records.kill(rec, now, "elite2", "lynx"), "lastElite2") ~= nil).toBe(true)
		T.expect(rec.lastElite2).toBe("lynx")
	end)

	T.it("the strongest blow and the quickest fight keep only a better value", function()
		local rec = Records.of({})
		T.expect(Records.hit(rec, 120.7, "meadows")).toBe(true)
		T.expect(Records.hit(rec, 100, "duskwood")).toBe(false)
		T.expect({ rec.hit, rec.hitMap }).toEqual({ 120, "meadows" })
		T.expect(Records.bossWin(rec, "grimrok", 200, 3)).toBe(true)
		T.expect(Records.bossWin(rec, "grimrok", 250, 5)).toBe(false)
		T.expect(Records.bossWin(rec, "grimrok", 150.9, 2)).toBe(true)
		T.expect(Records.bossWin(rec, "morvane", 0, 2)).toBe(false)
		Records.bossWin(rec, "morvane", 400, 5)
		T.expect({ Records.fastest(rec) }).toEqual({ "grimrok", 150, 2 })
		T.expect({ Records.fastest({}) }).toEqual({ nil, 0, 0 })
	end)

	T.it("the creature that kills most often (never the players), the last death", function()
		local rec = Records.of({})
		Records.death(rec, "meadows", 50, "pvp")
		Records.death(rec, "meadows", 60, "pvp")
		Records.death(rec, "meadows", 70, "wolf")
		Records.death(rec, "duskwood", 80, "boar")
		Records.death(rec, "duskwood", 90, nil)
		T.expect({ Records.topKiller(rec) }).toEqual({ "boar", 1 })
		Records.death(rec, "duskwood", 95, "wolf")
		T.expect({ Records.topKiller(rec) }).toEqual({ "wolf", 2 })
		T.expect(rec.lastDeath).toEqual({ map = "duskwood", at = 95, by = "wolf" })
		T.expect({ Records.topKiller(nil) }).toEqual({ nil, 0 })
	end)
end)
