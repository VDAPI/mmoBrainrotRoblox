--!strict
-- The event calendar (audit R01 world events P1/P2/P8, Logic/EventCalendar): the fixed world event starts at :40, each
-- kind at its own hours, the skipped starts (the Blood Moon with its quiet time, the world boss until it ends) and
-- the merged list of every wall-clock event.
local Data = require("../src/shared/Data/WorldEvents")
local EventCalendar = require("../src/shared/Logic/EventCalendar")
local T = require("./Test")
local Time = require("../src/shared/Logic/Time")
local WorldBoss = require("../src/shared/Logic/WorldBoss")

local DAY = 86400
local HOUR = 3600
-- Tuesday 2026-12-15 00:00 UTC (winter: Polish time = UTC + 1); the Blood Moon at 19:00 UTC, the world boss (45 min)
-- at 18:00 UTC (19:00 Polish time), every other day: this Tuesday, not Wednesday
local TUESDAY = Time.fromCivil(2026, 12, 15) * DAY

local function at(hour: number, minute: number): number
	return TUESDAY + hour * HOUR + minute * 60
end

local function slotOf(hour: number): number
	return EventCalendar.slotAt(at(hour, Data.schedule.minute))
end

T.describe("EventCalendar: world event slots", function()
	T.it("has a slot every hour at :40, the same slot for every moment of its hour", function()
		local index = slotOf(14)
		T.expect(EventCalendar.slotStart(index)).toBe(at(14, 40))
		T.expect(EventCalendar.slotAt(at(15, 39))).toBe(index)
		T.expect(EventCalendar.slotAt(at(15, 40))).toBe(index + 1)
		T.expect(EventCalendar.slotStart(index + 1) - EventCalendar.slotStart(index)).toBe(HOUR)
	end)

	T.it("starts the Invasion and the Champion every 4 hours each, at the owner's Polish hours", function()
		for _, day in { TUESDAY, Time.fromCivil(2027, 7, 14) * DAY } do -- winter, summer
			local hours: { [string]: { number } } = { invasion = {}, champion = {} }
			local offset = if day == TUESDAY then 1 else 2
			for h = 0, 23 do
				local index = EventCalendar.slotAt(day + (h - offset) * HOUR + 40 * 60)
				local kind = EventCalendar.kindOf(index)
				if kind then
					table.insert(hours[kind], h)
				end
			end
			T.expect(hours.invasion).toEqual({ 0, 4, 8, 12, 16, 20 })
			T.expect(hours.champion).toEqual({ 1, 5, 9, 13, 17, 21 })
		end
	end)

	T.it("loses none of them to the world boss or the Blood Moon in winter", function()
		local base = slotOf(0)
		for i = base, base + 24 * 14 do
			if EventCalendar.kindOf(i) then
				T.expect(EventCalendar.slotBlocked(i)).toBe(false)
			end
		end
	end)

	T.it("skips the starts over the Blood Moon's quiet time and the world boss's window", function()
		-- the boss 18:00 UTC (its last warning 17:58): 17:40 (warned 17:35, up to 17:55) runs
		T.expect(EventCalendar.slotBlocked(slotOf(17))).toBe(false)
		-- Blood Moon 19:00-19:30 UTC, quiet from 18:50: 18:40 (up to 18:55) is skipped, 19:40 runs
		T.expect(EventCalendar.slotBlocked(slotOf(18))).toBe(true)
		T.expect(EventCalendar.slotBlocked(slotOf(19))).toBe(false)
		-- Saturday has no Blood Moon: the boss alone (up to 18:45) skips 18:40
		T.expect(EventCalendar.slotBlocked(slotOf(4 * 24 + 18))).toBe(true)
		T.expect(EventCalendar.slotBlocked(slotOf(4 * 24 + 19))).toBe(false)
	end)

	T.it("frees the rest of the boss's window once it ended on the server (audit R01 P8)", function()
		local occ = WorldBoss.list(at(4 * 24 + 17, 0), at(4 * 24 + 19, 0))[1] -- Saturday
		T.expect(occ.startsAt).toBe(at(4 * 24 + 18, 0))
		local done = { [occ.id] = true }
		T.expect(EventCalendar.slotBlocked(slotOf(4 * 24 + 18), done)).toBe(false)
		T.expect(EventCalendar.bossBlocks(at(4 * 24 + 18, 35), at(4 * 24 + 18, 55), done)).toBe(false)
		T.expect(EventCalendar.bossBlocks(at(4 * 24 + 18, 35), at(4 * 24 + 18, 55), nil)).toBe(true)
	end)

	T.it("gives the next start not passed and not skipped", function()
		-- 15:40 UTC = 16:40 in Poland, then the Champion 16:40 UTC and the Invasion 19:40 UTC
		T.expect(EventCalendar.slotStart(EventCalendar.nextSlot(at(14, 0)))).toBe(at(15, 40))
		T.expect(EventCalendar.slotStart(EventCalendar.nextSlot(at(15, 40)))).toBe(at(15, 40))
		T.expect(EventCalendar.slotStart(EventCalendar.nextSlot(at(15, 41)))).toBe(at(16, 40))
		T.expect(EventCalendar.slotStart(EventCalendar.nextSlot(at(16, 41)))).toBe(at(19, 40))
		T.expect(EventCalendar.withKind(slotOf(17))).toBe(slotOf(19))
		T.expect(EventCalendar.withKind(slotOf(19))).toBe(slotOf(19))
	end)
end)

T.describe("EventCalendar: the list", function()
	T.it("merges every event by its start, with the running ones", function()
		local from = at(17, 50)
		local list = EventCalendar.list(from, 4 * HOUR)
		local keys: { string } = {}
		for i, e in list do
			if i > 1 then
				T.expect(e.startsAt >= list[i - 1].startsAt).toBe(true)
			end
			T.expect(e.endsAt > from).toBe(true)
			table.insert(keys, `{e.key}@{(e.startsAt - TUESDAY) // 60}`)
		end
		-- the boss 18:00, the Blood Moon 19:00, the merchant 19:30, the Invasion 19:40, the Champion 20:40
		T.expect(keys).toEqual({
			`worldboss@{18 * 60}`,
			`bloodmoon@{19 * 60}`,
			`merchant@{19 * 60 + 30}`,
			`invasion@{19 * 60 + 40}`,
			`champion@{20 * 60 + 40}`,
		})
		local boss = list[1]
		T.expect(boss.map).toBe(WorldBoss.Data.map)
		T.expect(boss.placeKey).toBe(WorldBoss.spot().nameKey)
		T.expect(list[3].map ~= nil and list[3].placeKey ~= nil).toBe(true)
		-- a running event stays on the list
		local running = EventCalendar.list(at(18, 30), HOUR)
		T.expect(running[1].key).toBe("worldboss")
		T.expect(running[1].startsAt).toBe(at(18, 0))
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
		T.expect(bosses).toBe(4) -- every other day
	end)
end)
