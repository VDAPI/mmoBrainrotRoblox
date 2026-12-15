--!strict
-- Audit R01 P1: Logic/GuildBonus, the sources of a member's guild bonus for the HUD badge, the Timers panel and the
-- guild Overview (skills, running feasts, the rally), split like the server's stat sources.

local Guild = require("../src/shared/Logic/Guild")
local GuildBonus = require("../src/shared/Logic/GuildBonus")
local GuildProgressData = require("../src/shared/Data/GuildProgress")
local GuildSkills = require("../src/shared/Data/GuildSkills")
local T = require("./Test")
local Time = require("../src/shared/Logic/Time")

local NOW = 1_800_000_000

T.describe("GuildBonus", function()
	T.it("no guild branch: no parts, no feasts", function()
		T.expect(#GuildBonus.parts(nil, NOW)).toBe(0)
		T.expect(#GuildBonus.feasts(nil, NOW)).toBe(0)
		T.expect(GuildBonus.soonest(nil, NOW)).toBe(0)
	end)

	T.it("skills with a stat give a part each; expansion and level 0 give none", function()
		local parts = GuildBonus.parts({ skills = { wisdom = 3, expansion = 2, fortune = 0 } }, NOW)
		T.expect(#parts).toBe(1)
		T.expect(parts[1].kind).toBe("skill")
		T.expect(parts[1].id).toBe("wisdom")
		T.expect(parts[1].level).toBe(3)
		T.expect(parts[1].stats.expBonus).toBe(Guild.skillEffect("wisdom", 3))
	end)

	T.it("running feasts only, with their time left; the soonest end counts down the badge", function()
		local a, b = GuildSkills.feasts[1], GuildSkills.feasts[2]
		local g = { feasts = { [a.id] = NOW + 600, [b.id] = NOW + 4000, [GuildSkills.feasts[3].id] = NOW - 5 } }
		local feasts = GuildBonus.feasts(g, NOW)
		T.expect(#feasts).toBe(2)
		T.expect(feasts[1].def.id).toBe(a.id)
		T.expect(feasts[1].left).toBe(600)
		T.expect(GuildBonus.soonest(g, NOW)).toBe(600)
		local parts = GuildBonus.parts(g, NOW)
		T.expect(#parts).toBe(2)
		T.expect(parts[2].kind).toBe("feast")
		T.expect(parts[2].stats[b.stat]).toBe(b.value)
	end)

	T.it("the rally runs to the end of its last week", function()
		local week = Time.weekNumber(NOW)
		T.expect(GuildBonus.rallyOn({ rally = week }, NOW)).toBe(true)
		T.expect(GuildBonus.rallyOn({ rally = week - 1 }, NOW)).toBe(false)
		local parts = GuildBonus.parts({ rally = week }, NOW)
		T.expect(#parts).toBe(1)
		T.expect(parts[1].stats.expBonus).toBe(GuildProgressData.Rules.rallyExp)
		T.expect(parts[1].stats.goldBonus).toBe(GuildProgressData.Rules.rallyGold)
	end)

	T.it("hours and minutes of a feast round up to the minute", function()
		local h, m = GuildBonus.hm(4320)
		T.expect(h).toBe(1)
		T.expect(m).toBe(12)
		h, m = GuildBonus.hm(61)
		T.expect(h).toBe(0)
		T.expect(m).toBe(2)
	end)
end)
