--!strict
-- Getting around and the clock (2026-12-28): travel.json (the wagon stops with the quest that opens each, the ride's
-- fare range, the teleport stones), calendar.json (the Wanderer's Calendar: the 7-day rhythm, the milestones, the
-- flame), clock.json (the starts of the world events and of the world boss, for the wiki's "next at" lines) and
-- bounty.json (the killer's brand and the wanted poster). Never: a price in Dragon Shards, the item weights of the
-- calendar's chest, the reward formulas of the world events.

local Areas = require("../../src/shared/Data/Areas")
local Bounty = require("../../src/shared/Data/Bounty")
local Cosmetics = require("../../src/shared/Data/Cosmetics")
local EventCalendar = require("../../src/shared/Logic/EventCalendar")
local LoginData = require("../../src/shared/Data/LoginReward")
local LoginReward = require("../../src/shared/Logic/LoginReward")
local Names = require("./Names")
local Outposts = require("../../src/shared/Data/Outposts")
local PortalShop = require("../../src/shared/Data/PortalShop")
local Rarities = require("../../src/shared/Data/Rarities")
local Schema = require("./Schema")
local Wagon = require("../../src/shared/Data/Quests/Wagon")
local WorldBoss = require("../../src/shared/Data/WorldBoss")
local WorldEvents = require("../../src/shared/Data/WorldEvents")

local S = Schema
local arr, rec = S.arr, S.rec

local Travel = {}

Schema.file(
	"travel",
	rec("TravelFile", {
		stops = arr(rec("WagonStop", {
			id = "string",
			map = "ref:maps",
			name = "name",
			npc = "ref:npcs",
			["quest?"] = rec("WagonQuest", {
				name = "name",
				level = "int",
				area = "ref:areas",
				n = "int",
				["from?"] = "name", -- the stop the cleared road comes from
			}),
		})),
		ride = rec("WagonRide", { goldMin = "int", goldMax = "int", seconds = "int" }),
		stones = arr(rec("TravelStone", { id = "ref:items", everlasting = "ref:items", gold = "int", restMin = "int" })),
	})
)

function Travel.travel(ctx: any): any
	local stops = {}
	for _, o in Outposts.list do
		if ctx.hidden[o.map] then
			continue
		end
		local quest = if o.quest then Wagon.byId[o.quest] else nil
		local goal = if quest then quest.objectives[1] :: any else nil
		if goal then
			assert(goal.type == "kill" and Areas.areaById(goal.area), `travel: {o.id} asks for something new`)
		end
		table.insert(stops, {
			id = o.id,
			map = o.map,
			name = Names.of(o.nameKey),
			npc = o.npc,
			quest = if quest
				then {
					name = Names.of(`quest.{quest.id}.title`),
					level = quest.level,
					area = goal.area,
					n = goal.n,
					from = if o.from then Names.of(Outposts.byId[o.from].nameKey) else nil,
				}
				else nil,
		})
	end
	local stones = {}
	for _, e in PortalShop.list do
		table.insert(stones, {
			id = e.itemId,
			everlasting = e.permId,
			gold = e.gold,
			restMin = PortalShop.COOLDOWN / 60,
		})
	end
	return {
		stops = stops,
		ride = { goldMin = Outposts.PRICE.min, goldMax = Outposts.PRICE.max, seconds = Outposts.FADE_SECONDS },
		stones = stones,
	}
end

Schema.file(
	"calendar",
	rec("CalendarFile", {
		fields = "int",
		weeks = "int",
		levels = arr("int"), -- the character levels of `gold` and of the potions and essences
		days = arr(rec("CalendarDay", {
			day = "int",
			gold = arr("int"), -- by level, empty when the day gives none
			["potions?"] = arr("int"), -- of each kind: the fewest and the most, by character level
			["essence?"] = arr("int"), -- the fewest and the most, by character level
			["stones?"] = "int",
			["blessing?"] = "name", -- rarity of the class blessing
			["chest?"] = "name", -- rarity of the item in the class chest
		})),
		milestones = arr(rec("CalendarMilestone", { day = "int", tag = "string", cosmetics = arr(rec("CalendarLook", { id = "string", name = "name" })) })),
		flame = arr(rec("CalendarFlame", { days = "int", pct = "int" })),
	})
)

-- Fewest and most pieces over the level bands (LoginReward.contents: n x the multiple of the day, at least 1).
local function range(bands: { any }, mul: number): { number }
	local lo, hi = math.huge, 0
	for _, band in bands do
		local n = math.max(1, math.floor(band.n * mul + 0.5))
		lo, hi = math.min(lo, n), math.max(hi, n)
	end
	return { lo, hi }
end

function Travel.calendar(_ctx: any): any
	local levels = { 1, 25, 50, 75, 100 }
	local rarities = 0
	for _ in LoginData.chest.rarity :: { [number]: number } do
		rarities += 1
	end
	assert(rarities == 1, "calendar: the chest has more than one rarity, tell the wiki")
	local chest = next(LoginData.chest.rarity :: { [number]: number }) :: number
	local days = {}
	for day, def in LoginData.days :: { LoginData.DayDef } do
		local gold = {}
		if def.gold then
			for _, level in levels do
				table.insert(gold, LoginReward.goldAt(day, level))
			end
		end
		table.insert(days, {
			day = day,
			gold = gold,
			potions = if def.potions then range(LoginData.potionBands, def.potions) else nil,
			essence = if def.essence then range(LoginData.essenceBands, def.essence) else nil,
			stones = def.stones,
			blessing = if def.blessing then Names.of(Rarities.get(def.blessing).nameKey) else nil,
			chest = if def.chest then Names.of(Rarities.get(chest).nameKey) else nil,
		})
	end
	local milestones = {}
	for field = 1, LoginData.FIELDS do
		local m = LoginReward.milestone(field)
		if m then
			local list = {}
			for _, id in m.pool or { (assert(m.cosmetic)) } do
				local c: any = assert(Cosmetics.get(id), id)
				table.insert(list, { id = id, name = Names.of(c.nameKey) })
			end
			table.insert(milestones, { day = field, tag = m.tag, cosmetics = list })
		end
	end
	local flame = {}
	for _, step in LoginData.flame :: { LoginData.FlameStep } do
		table.insert(flame, { days = step.from, pct = step.pct })
	end
	return {
		fields = LoginData.FIELDS,
		weeks = LoginData.FIELDS // LoginData.DAYS,
		levels = levels,
		days = days,
		milestones = milestones,
		flame = flame,
	}
end

-- Local starts of the day; the zone is Polish time (EU summer rule), like the game counts them.
Schema.file(
	"clock",
	rec("ClockFile", {
		tz = rec("ClockZone", { winter = "int", summer = "int" }),
		minute = "int",
		events = arr(rec("ClockEvent", { id = "string", name = "name", hours = arr("int") })),
		skips = arr(rec("ClockSkip", { weekday = "int", hourUtc = "int" })), -- starts lost to the Blood Moon (0 = Sunday)
		boss = rec("ClockBoss", { hour = "int", minute = "int", everyDays = "int", fromDay = "int" }),
	})
)

function Travel.clock(_ctx: any): any
	local w, b = WorldEvents.schedule, WorldBoss.schedule
	assert(w.tz.std == b.tz.std and w.tz.dst == b.tz.dst and #b.times == 1, "clock: the wiki shows one zone and one boss start")
	local events = {}
	for _, id in WorldEvents.order do
		local h = (w.hours :: any)[id]
		local hours = {}
		for hour = 0, 23 do
			if h and hour % h.every == h.from then
				table.insert(hours, hour)
			end
		end
		table.insert(events, { id = id, name = Names.of(WorldEvents.kinds[id].nameKey), hours = hours })
	end
	-- a year of starts from a fixed day: which ones never happen (they repeat every week)
	local first = EventCalendar.slotAt(b.fromDay * 86400)
	local lost: { [number]: boolean } = {}
	for index = first, first + 24 * 366 do
		if EventCalendar.kindOf(index) and EventCalendar.slotBlocked(index) then
			local t = EventCalendar.slotStart(index)
			lost[((t // 86400 + 4) % 7) * 100 + t % 86400 // 3600] = true
		end
	end
	local skips = {}
	for key in lost do
		table.insert(skips, { weekday = key // 100, hourUtc = key % 100 })
	end
	table.sort(skips, function(x, y)
		return x.weekday * 100 + x.hourUtc < y.weekday * 100 + y.hourUtc
	end)
	return {
		tz = { winter = w.tz.std, summer = w.tz.dst },
		minute = w.minute,
		events = events,
		skips = skips,
		boss = { hour = b.times[1].h, minute = b.times[1].m, everyDays = b.everyDays, fromDay = b.fromDay },
	}
end

Schema.file(
	"bounty",
	rec("BountyFile", {
		fightSeconds = "int",
		brandSeconds = "int",
		victims = "int",
		wantedSeconds = "int",
		goldPerLevel = "int",
		goldMaxMul = "int",
		payEverySeconds = "int",
		rememberSeconds = "int",
	})
)

function Travel.bounty(_ctx: any): any
	return {
		fightSeconds = Bounty.provokedWindow,
		brandSeconds = Bounty.markSeconds,
		victims = Bounty.threshold,
		wantedSeconds = Bounty.wantedSeconds,
		goldPerLevel = Bounty.rewardPerLevel,
		goldMaxMul = Bounty.rewardMaxMul,
		payEverySeconds = Bounty.rewardCooldown,
		rememberSeconds = Bounty.rememberSeconds,
	}
end

return Travel
