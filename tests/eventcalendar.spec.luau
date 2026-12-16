--!strict
-- The event calendar (audit R01 world events P1/P2/P8, Logic/EventCalendar): the fixed world event starts at :40, the
-- kind drawn from the hour, the skipped starts (the Blood Moon with its quiet time, the world boss until it ends) and
-- the merged list of every wall-clock event.
local Data = require("../src/shared/Data/WorldEvents")
local EventCalendar = require("../src/shared/Logic/EventCalendar")
local T = require("./Test")
local Time = require("../src/shared/Logic/Time")
local WorldBoss = require("../src/shared/Logic/WorldBoss")

local DAY = 86400
local HOUR = 3600
-- Tuesday 2026-12-15 00:00 UTC (winter: Polish time = UTC + 1); the Blood Moon at 19:00 UTC, the world boss (90 min)
-- at 17:00 and 21:00 UTC (18:00 and 22:00 Polish time; 10:00 only at the weekend)
local TUESDAY = Time.fromCivil(2026, 12, 15) * DAY

local function at(hour: number, minute: number): number
	return TUESDAY + hour * HOUR + minute * 60
end

local function slotOf(hour: number): number
	return EventCalendar.slotAt(at(hour, Data.schedule.minute))
end

T.describe("EventCalendar: world event slots", function()
	T.it("starts every hour at :40, the same slot for every moment of its hour", function()
		local index = slotOf(14)
		T.expect(EventCalendar.slotStart(index)).toBe(at(14, 40))
		T.expect(EventCalendar.slotAt(at(15, 39))).toBe(index)
		T.expect(EventCalendar.slotAt(at(15, 40))).toBe(index + 1)
		T.expect(EventCalendar.slotStart(index + 1) - EventCalendar.slotStart(index)).toBe(HOUR)
	end)

	T.it("draws the kind from the hour: the same everywhere, both kinds about half the time", function()
		local invasions = 0
		local base = slotOf(0)
		for i = 0, 1999 do
			local kind = EventCalendar.kindOf(base + i)
			T.expect(kind).toBe(EventCalendar.kindOf(base + i))
			if kind == "invasion" then
				invasions += 1
			end
		end
		T.expect(invasions / 2000).toBeNear(0.5, 0.05)
	end)

	T.it("skips the starts over the Blood Moon's quiet time and the world boss's window", function()
		-- no morning boss on a Tuesday
		T.expect(EventCalendar.slotBlocked(slotOf(9))).toBe(false)
		-- the boss 17:00 UTC (its last warning 16:58) stays up to 18:30: 16:40 (warned 16:35, up to 16:55) runs, 17:40 not
		T.expect(EventCalendar.slotBlocked(slotOf(16))).toBe(false)
		T.expect(EventCalendar.slotBlocked(slotOf(17))).toBe(true)
		-- Blood Moon 19:00-19:30 UTC, quiet from 18:50: 18:40 (up to 18:55) is skipped, 19:40 runs
		T.expect(EventCalendar.slotBlocked(slotOf(18))).toBe(true)
		T.expect(EventCalendar.slotBlocked(slotOf(19))).toBe(false)
		-- the evening boss (21:00-22:30 UTC): 20:40 ends by 20:55, before its warning; 21:40 not; 22:40 runs
		T.expect(EventCalendar.slotBlocked(slotOf(20))).toBe(false)
		T.expect(EventCalendar.slotBlocked(slotOf(21))).toBe(true)
		T.expect(EventCalendar.slotBlocked(slotOf(22))).toBe(false)
	end)

	T.it("frees the rest of the boss's window once it ended on the server (audit R01 P8)", function()
		local occ = WorldBoss.list(at(16, 0), at(18, 0))[1]
		T.expect(occ.startsAt).toBe(at(17, 0))
		local done = { [occ.id] = true }
		T.expect(EventCalendar.slotBlocked(slotOf(17), done)).toBe(false)
		T.expect(EventCalendar.slotBlocked(slotOf(18), done)).toBe(true) -- the Blood Moon still
		T.expect(EventCalendar.bossBlocks(at(17, 35), at(17, 55), done)).toBe(false)
		T.expect(EventCalendar.bossBlocks(at(17, 35), at(17, 55), nil)).toBe(true)
	end)

	T.it("gives the next start not passed and not skipped", function()
		T.expect(EventCalendar.slotStart(EventCalendar.nextSlot(at(14, 0)))).toBe(at(14, 40))
		T.expect(EventCalendar.slotStart(EventCalendar.nextSlot(at(14, 40)))).toBe(at(14, 40))
		T.expect(EventCalendar.slotStart(EventCalendar.nextSlot(at(14, 41)))).toBe(at(15, 40))
		-- after 16:40 the boss skips 17:40 and the Blood Moon 18:40
		T.expect(EventCalendar.slotStart(EventCalendar.nextSlot(at(16, 41)))).toBe(at(19, 40))
		-- after 20:40 the evening boss skips 21:40
		T.expect(EventCalendar.slotStart(EventCalendar.nextSlot(at(20, 41)))).toBe(at(22, 40))
	end)
end)

T.describe("EventCalendar: the list", function()
	T.it("merges every event by its start, with the running ones", function()
		local from = at(18, 45)
		local list = EventCalendar.list(from, 3 * HOUR + 15 * 60)
		local keys: { string } = {}
		for i, e in list do
			if i > 1 then
				T.expect(e.startsAt >= list[i - 1].startsAt).toBe(true)
			end
			T.expect(e.endsAt > from).toBe(true)
			table.insert(keys, `{e.key}@{(e.startsAt - TUESDAY) // 60}`)
		end
		local kind19 = EventCalendar.kindOf(slotOf(19))
		local kind20 = EventCalendar.kindOf(slotOf(20))
		-- the boss ended at 18:30 and 18:40 is skipped; the Blood Moon 19:00, the merchant 19:30, events 19:40 and
		-- 20:40, the boss 21:00 (nothing at 21:40)
		T.expect(keys).toEqual({
			`bloodmoon@{19 * 60}`,
			`merchant@{19 * 60 + 30}`,
			`{kind19}@{19 * 60 + 40}`,
			`{kind20}@{20 * 60 + 40}`,
			`worldboss@{21 * 60}`,
		})
		local boss = list[5]
		T.expect(boss.map).toBe(WorldBoss.Data.map)
		T.expect(boss.placeKey).toBe(WorldBoss.spot().nameKey)
		T.expect(list[2].map ~= nil and list[2].placeKey ~= nil).toBe(true)
		-- a running event stays on the list
		local running = EventCalendar.list(at(17, 30), HOUR)
		T.expect(running[1].key).toBe("worldboss")
		T.expect(running[1].startsAt).toBe(at(17, 0))
	end)

	T.it("gives the nearest n and the week's big events", function()
		local next4 = EventCalendar.upcoming(at(12, 0), 4)
		T.expect(#next4).toBe(4)
		T.expect(next4[1].startsAt).toBe(at(12, 40))
		local week = EventCalendar.week(at(12, 0))
		local moons, bosses = 0, 0
		for _, e in week do
			T.expect(e.key == "worldboss" or e.key == "bloodmoon" or e.key == "tourney").toBe(true)
			if e.key == "bloodmoon" then
				moons += 1
			elseif e.key == "worldboss" then
				bosses += 1
			end
		end
		T.expect(moons).toBe(2) -- Tuesday and Thursday
		T.expect(bosses).toBe(16) -- twice a day, three times on Saturday and Sunday
	end)
end)
