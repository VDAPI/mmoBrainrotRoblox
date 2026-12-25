--!strict
-- S149: the world boss (Data/WorldBoss, Logic/WorldBoss, Logic/Contribution): the UTC schedule (02..23 every 3 h,
-- ids wbYYYYMMDDHH, warnings, linger), the block by the Blood Moon, the phase, the reward rule (level, share, one per
-- account and occurrence, admin occurrences apart), the reward and its item, the public branch and the arena spot.
-- S149b: the view (map marker, map card, HUD panel, safe-zone note), the arena as a reserved place, the search.
-- S149c: Polish time all year (Europe/Warsaw, EU summer time), the HUD line through the fight, the contribution factor,
-- the named items with their pity, the rarity table and the parcel part of an absent winner.
-- Audit lochy R01: 18:00 and 22:00, 10:00 at the weekend, 90 min, warnings from 30 min (P7, P3); the crowd colours (P2);
-- the gathering across servers (P1, Logic/WorldBossGather); the card's named items and luck (P4); no duplicate named
-- item; the boss heals in an empty circle.
-- Audit lochy R01 round 2: P3 the HP of the crowd and the consolation by phase, P4 EXP and gold by the factor and the 1 %
-- threshold, P2 the own line (place, factor, the way to the threshold) and the tank's taken blows, P5 the seal and
-- the second items of the Hunter and the Mage, P7 the card's threats, P8 no PvP in the linger after the kill, P1 the
-- top bar's reach.

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Bosses = require("../src/shared/Data/Bosses")
local Contribution = require("../src/shared/Logic/Contribution")
local Data = require("../src/shared/Data/WorldBoss")
local ItemRoll = require("../src/shared/Logic/ItemRoll")
local ItemScore = require("../src/shared/Logic/ItemScore")
local Items = require("../src/shared/Data/Items")
local Mail = require("../src/shared/Logic/Mail")
local LootRules = require("../src/shared/Data/LootRules")
local MapSearch = require("../src/shared/Logic/MapSearch")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Maps = require("../src/shared/Data/Maps")
local MonsterStats = require("../src/shared/Logic/MonsterStats")
local Portals = require("../src/shared/Data/Portals")
local Rarities = require("../src/shared/Data/Rarities")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Rng = require("../src/shared/Logic/Rng")
local Schedule = require("../src/shared/Logic/Schedule")
local T = require("./Test")
local Time = require("../src/shared/Logic/Time")
local WorldBoss = require("../src/shared/Logic/WorldBoss")
local WorldModels = require("../src/shared/Logic/WorldModels")
local Gather = require("../src/shared/Logic/WorldBossGather")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local DAY = 86400
local SPACING = 120 -- the arena centre from portals, cave mouths and hideouts; the road edge from the centre

-- The first UTC Tuesday on or after 2026-10-12.
local function tuesday(): number
	local t = Time.fromCivil(2026, 10, 12) * DAY -- a day number
	while Schedule.weekday(t) ~= 2 do
		t += DAY
	end
	return t
end

local function dist(ax: number, az: number, bx: number, bz: number): number
	return math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2)
end

-- Distance from the point to the nearest road's edge (the S134i hideout helper).
-- (2026-12-23: without the roads that lead into the barrow, Data/WorldModels hrimvald_barrow `throughRoads`)
local WAYS_IN = { 8, 13, 14 }
local function roadEdge(mapId: string, x: number, z: number): number
	local best = math.huge
	for i, road in Areas.byMap[mapId].roads do
		if table.find(WAYS_IN, i) then
			continue
		end
		local p = road.points
		for i = 1, #p - 3, 2 do
			local ax, az, bx, bz = p[i], p[i + 1], p[i + 2], p[i + 3]
			local dx, dz = bx - ax, bz - az
			local l2 = dx * dx + dz * dz
			local t = if l2 > 0 then math.clamp(((x - ax) * dx + (z - az) * dz) / l2, 0, 1) else 0
			best = math.min(best, math.sqrt((x - ax - dx * t) ^ 2 + (z - az - dz * t) ^ 2) - road.width / 2)
		end
	end
	return best
end

T.describe("World boss: data (S149)", function()
	T.it("names a world boss on an open late map with a reward level, texts in both languages", function()
		local def = WorldBoss.def()
		T.expect(def.id).toBe(Data.boss)
		T.expect(def.world).toBe(true)
		T.expect(def.region).toBe(Data.map)
		T.expect(WorldBoss.minLevel()).toBe(70)
		local map = assert(Maps.get(Data.map), Data.map)
		T.expect(def.level <= map.maxLevel and WorldBoss.minLevel() >= map.minLevel).toBe(true)
		for _, key in
			{
				def.nameKey,
				"worldboss.name",
				"worldboss.warn",
				"worldboss.spawn",
				"worldboss.slain",
				"worldboss.left",
				"worldboss.reward",
				"worldboss.mailed",
				"worldboss.noReward.level",
				"worldboss.noReward.share",
				"worldboss.noReward.claimed",
				"fight.kind.worldboss",
				"mail.subject.worldBoss",
				"pvp.deny.worldBoss",
				"admin.usage.worldboss",
				`boss.{def.id}.phase1`,
				`boss.{def.id}.phase2`,
				`boss.{def.id}.phase3`,
				`boss.{def.id}.enrage`,
			}
		do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
			-- the tone of the boss and event texts: no exclamation marks
			T.expect({ key, string.find(pl[key] or "", "!", 1, true) }).toEqual({ key, nil })
		end
		-- the rarity table is Heroic / Legendary / Mythic only
		for rarity, w in Data.reward.rarity :: { [number]: number } do
			T.expect(rarity >= Rarities.HEROIC and rarity <= Rarities.MYTHIC and w > 0).toBe(true)
		end
		for _, m in Data.reward.materials do
			T.expect({ m.id, Items.get(m.id) ~= nil, m.min <= m.max }).toEqual({ m.id, true, true })
		end
		-- no party scaling, no shield: an open-world boss is never invulnerable
		for _, summon in def.summons do
			T.expect({ summon.monster, summon.shield, summon.every }).toEqual({ summon.monster, nil, nil })
		end
	end)
end)

T.describe("World boss: schedule (S149, S149c)", function()
	T.it("starts at 18:00 and 22:00 Polish time, 10:00 at the weekend too (audit R01 P7)", function()
		T.expect(WorldBoss.timesText()).toBe("18:00, 22:00")
		T.expect(WorldBoss.timesText(true)).toBe("10:00")
		-- the EU switches: 2026-03-29 and 2026-10-25 at 01:00 UTC, 2027-03-28 and 2027-10-31
		local function at(y: number, m: number, d: number, h: number): number
			return Time.fromCivil(y, m, d) * DAY + h * 3600
		end
		T.expect(WorldBoss.utcOffset(at(2026, 3, 29, 0) + 3599)).toBe(1)
		T.expect(WorldBoss.utcOffset(at(2026, 3, 29, 1))).toBe(2)
		T.expect(WorldBoss.utcOffset(at(2026, 10, 25, 0) + 3599)).toBe(2)
		T.expect(WorldBoss.utcOffset(at(2026, 10, 25, 1))).toBe(1)
		T.expect(WorldBoss.utcOffset(at(2027, 3, 28, 1))).toBe(2)
		T.expect(WorldBoss.utcOffset(at(2027, 10, 31, 1))).toBe(1)
		T.expect(WorldBoss.utcOffset(at(2026, 1, 15, 12))).toBe(1)
		T.expect(WorldBoss.utcOffset(at(2026, 7, 15, 12))).toBe(2)
		-- { y, m, d, UTC hours of the starts }
		for _, case in
			{
				{ 2026, 10, 24, { 8, 16, 20 } }, -- the last summer day, a Saturday
				{ 2026, 10, 25, { 9, 17, 21 } }, -- the switch day (Sunday): all after 01:00 UTC
				{ 2026, 10, 26, { 17, 21 } }, -- the first winter Monday
				{ 2026, 12, 24, { 17, 21 } }, -- a Thursday
				{ 2027, 3, 27, { 9, 17, 21 } }, -- Saturday, winter
				{ 2027, 3, 28, { 8, 16, 20 } }, -- Sunday, summer
				{ 2027, 7, 1, { 16, 20 } }, -- a Thursday in summer
			}
		do
			local day = Time.fromCivil(case[1], case[2], case[3])
			local hours = case[4] :: { number }
			local want = {}
			for _, h in hours do
				table.insert(want, day * DAY + h * 3600)
			end
			T.expect({ case[3], WorldBoss.startsOn(day) }).toEqual({ case[3], want })
			local list = WorldBoss.list(day * DAY, (day + 1) * DAY)
			T.expect(#list).toBe(#hours)
			for i, occ in list do
				T.expect(occ.id).toBe(`wb{Schedule.dateKey(occ.startsAt)}{string.format("%02d", hours[i])}`)
				T.expect(occ.endsAt - occ.startsAt).toBe(WorldBoss.def().timeLimit)
				-- the next one starts long after this one's marker is gone (its first warning too)
				local nextOcc = list[i + 1]
				if nextOcc then
					T.expect(occ.endsAt + Data.schedule.linger < nextOcc.startsAt - Data.schedule.warn[1]).toBe(true)
				end
			end
		end
		-- every day of two years: two starts, three at the weekend, ids unique, always on the Polish clock
		local seen: { [string]: boolean } = {}
		local perDay: { [number]: number } = {}
		local d0 = Time.fromCivil(2026, 1, 1)
		for _, occ in WorldBoss.list(d0 * DAY, (d0 + 730) * DAY) do
			T.expect(seen[occ.id]).toBeNil()
			seen[occ.id] = true
			local localT = occ.startsAt + WorldBoss.utcOffset(occ.startsAt) * 3600
			local localHour = (localT % DAY) / 3600
			local weekend = Schedule.weekday(localT) >= 6
			T.expect({ occ.id, localHour == 18 or localHour == 22 or (weekend and localHour == 10) }).toEqual({
				occ.id,
				true,
			})
			local day = Time.dayNumber(localT)
			perDay[day] = (perDay[day] or 0) + 1
		end
		for day = d0 + 1, d0 + 728 do
			T.expect({ day, perDay[day] }).toEqual({ day, if WorldBoss.isWeekend(day) then 3 else 2 })
		end
		local occ = WorldBoss.list(tuesday(), tuesday() + DAY)[1]
		T.expect(occ.id).toBe(`wb{Schedule.dateKey(tuesday())}16`)
	end)

	T.it("an occurrence runs from the 30 min warning to the end of the marker; next and phase", function()
		local occ = WorldBoss.list(tuesday(), tuesday() + DAY)[1] -- 18:00 Polish time
		local s = Data.schedule
		T.expect(s.warn).toEqual({ 1800, 600, 120 })
		T.expect((WorldBoss.occurrenceAt(occ.startsAt - 1800) :: any).id).toBe(occ.id)
		T.expect(WorldBoss.occurrenceAt(occ.startsAt - 1801)).toBeNil()
		T.expect((WorldBoss.occurrenceAt(occ.endsAt + s.linger) :: any).id).toBe(occ.id)
		T.expect(WorldBoss.occurrenceAt(occ.endsAt + s.linger + 1)).toBeNil()
		T.expect(WorldBoss.next(occ.startsAt - 1)).toEqual({ id = occ.id, startsAt = occ.startsAt })
		T.expect(WorldBoss.next(occ.startsAt).startsAt).toBe(occ.startsAt + 4 * 3600)
		-- 22:00 on a Tuesday -> 18:00 on Wednesday (10:00 only at the weekend)
		local late = WorldBoss.list(tuesday(), tuesday() + DAY)[2]
		T.expect(WorldBoss.next(late.startsAt).startsAt).toBe(tuesday() + DAY + 16 * 3600)
		T.expect(WorldBoss.phase(occ, occ.startsAt - 1)).toBe("warn")
		T.expect(WorldBoss.phase(occ, occ.startsAt)).toBe("active")
		T.expect(WorldBoss.phase(occ, occ.endsAt - 1)).toBe("active")
		T.expect(WorldBoss.phase(occ, occ.endsAt)).toBe("gone")
	end)

	T.it("never meets the Blood Moon (with its quiet time) nor the tournament start, summer and winter", function()
		local blocked = 0
		for _, from in { tuesday(), Time.fromCivil(2026, 11, 2) * DAY, Time.fromCivil(2027, 3, 1) * DAY } do
			for day = Time.dayNumber(from), Time.dayNumber(from) + 41 do
				for _, start in WorldBoss.startsOn(day) do
					local occ = { id = "x", startsAt = start, endsAt = start + WorldBoss.def().timeLimit }
					-- the whole window, warnings to the leave, is clear of the Blood Moon and its quiet time
					local early = { id = "x", startsAt = start - Data.schedule.warn[1], endsAt = occ.endsAt }
					T.expect({ start, WorldBoss.blocked(occ), WorldBoss.blocked(early) }).toEqual({ start, nil, nil })
					if WorldBoss.blocked(occ) then
						blocked += 1
					end
					-- the tournament (Saturday 19:00 UTC) does not block world events: its start is never inside
					local weekday = Schedule.weekday(start)
					local cup = day * DAY + 19 * 3600
					if weekday == 6 then
						T.expect(occ.endsAt <= cup or start - Data.schedule.warn[1] > cup).toBe(true)
					end
				end
			end
		end
		T.expect(blocked).toBe(0)
		local moon = tuesday() + 19 * 3600
		T.expect(WorldBoss.blocked({ id = "x", startsAt = moon, endsAt = moon + 900 })).toBe("bloodmoon.name")
		T.expect(WorldBoss.blocked({ id = "x", startsAt = moon + 3600, endsAt = moon + 3600 + 900 })).toBeNil()
		T.expect(WorldBoss.blocked({ id = "x", startsAt = moon - 900, endsAt = moon })).toBe("bloodmoon.name")
	end)

	T.it("an admin occurrence has its own id and never counts as a real one", function()
		local occ = WorldBoss.forced(3, 1000)
		T.expect(occ).toEqual({ id = "wbforce3", startsAt = 1000, endsAt = 1000 + WorldBoss.def().timeLimit })
		T.expect(WorldBoss.isForced(occ.id)).toBe(true)
		T.expect(WorldBoss.isForced(`wb{Schedule.dateKey(tuesday())}02`)).toBe(false)
	end)
end)

T.describe("World boss: reward (S149)", function()
	local occId = `wb{Schedule.dateKey(tuesday())}14`
	local total = 1e7
	local need = Contribution.threshold(total, WorldBoss.hpEquivalent(), Data.share)

	T.it("uses the shared contribution rule with the world boss's share", function()
		-- audit lochy R01 P4: 1 % of all points, no HP equivalent any more
		T.expect((Data.share :: any).hpEquivalent).toBeNil()
		T.expect(WorldBoss.hpEquivalent()).toBe(math.huge)
		T.expect(Data.share.min).toBe(0.01)
		T.expect(need).toBe(Data.share.min * total)
		T.expect(MonsterStats.baseHp(100) > 0).toBe(true)
		local c = { dmg = 1000, heal = 200, shield = 50, intercept = 10 }
		T.expect(WorldBoss.points(c)).toBe(Contribution.points(c, Data.share))
	end)

	T.it("canReward: level, share and one reward per account and occurrence; admin occurrences apart", function()
		local fresh = { worldBoss = { last = "" } }
		T.expect({ WorldBoss.canReward(fresh, 69, need, total, occId) }).toEqual({ false, "level" })
		T.expect({ WorldBoss.canReward(fresh, 70, need, total, occId) }).toEqual({ true })
		T.expect({ WorldBoss.canReward(fresh, 100, need - 1, total, occId) }).toEqual({ false, "share" })
		T.expect({ WorldBoss.canReward(fresh, 100, 0, 0, occId) }).toEqual({ false, "share" })
		-- an old account without the field (reconcile adds it) and no account at all
		T.expect({ WorldBoss.canReward({}, 90, need, total, occId) }).toEqual({ true })
		T.expect({ WorldBoss.canReward(nil, 90, need, total, occId) }).toEqual({ true })
		local claimed = { worldBoss = { last = occId } }
		T.expect({ WorldBoss.canReward(claimed, 90, need, total, occId) }).toEqual({ false, "claimed" })
		-- the next occurrence is free again
		T.expect({ WorldBoss.canReward(claimed, 90, need, total, `wb{Schedule.dateKey(tuesday())}17`) })
			.toEqual({ true })
		-- an admin occurrence never blocks a real one, nor is it ever claimed
		local forced = WorldBoss.forced(1, 0).id
		T.expect({ WorldBoss.canReward({ worldBoss = { last = forced } }, 90, need, total, occId) }).toEqual({ true })
		T.expect({ WorldBoss.canReward({ worldBoss = { last = forced } }, 90, need, total, forced) }).toEqual({ true })
		T.expect({ WorldBoss.canReward(claimed, 90, need, total, forced) }).toEqual({ true })
	end)

	T.it(
		"pays EXP and gold from the character's level; the boss left: by the phase reached (audit lochy R01 P3)",
		function()
			for _, level in { 80, 90, 99, 100 } do
				local r = WorldBoss.reward(level, true)
				T.expect(r.exp > 0 and r.gold > 0).toBe(true)
				T.expect(WorldBoss.reward(level, false)).toEqual({ exp = 0, gold = 0 })
				T.expect(WorldBoss.reward(level, false, 1)).toEqual({ exp = 0, gold = 0 })
				local two, three = WorldBoss.reward(level, false, 2), WorldBoss.reward(level, false, 3)
				T.expect(two.exp).toBeNear(r.exp * 0.25, 1)
				T.expect(three.exp).toBeNear(r.exp * 0.5, 1)
				T.expect(three.gold).toBeNear(r.gold * 0.5, 1)
			end
			T.expect({ WorldBoss.failMul(1), WorldBoss.failMul(2), WorldBoss.failMul(3), WorldBoss.failMul(9) })
				.toEqual({ 0, 0.25, 0.5, 0.5 })
			T.expect(WorldBoss.reward(99).gold > WorldBoss.reward(80).gold).toBe(true)
		end
	)

	T.it("rolls one Heroic+ item of the clamped level from the table, the same item for the same seed", function()
		local Classes = require("../src/shared/Data/Classes")
		local seen: { [number]: number } = {}
		for _, classId in Classes.order do
			for _, level in { 60, 80, 87, 99, 100 } do
				for seed = 1, 60 do
					local drop = WorldBoss.rollItem(level, classId, Rng.new(seed * 101 + level))
					local again = WorldBoss.rollItem(level, classId, Rng.new(seed * 101 + level))
					T.expect(drop).toEqual(again)
					local item = assert(drop, "an item")
					local top = math.clamp(level, WorldBoss.minLevel(), WorldBoss.def().level)
					T.expect({ level, item.ilvl >= top - LootRules.dropLevelBelow and item.ilvl <= top })
						.toEqual({ level, true })
					T.expect((Data.reward.rarity :: any)[item.rarity] ~= nil).toBe(true)
					T.expect(Items.get(item.defId) ~= nil).toBe(true)
					seen[item.rarity] = (seen[item.rarity] or 0) + 1
					if item.rarity == Rarities.MYTHIC then
						-- a Mythic always fits the class (Loot.pickUsable)
						local def = Items.get(item.defId) :: any
						T.expect(def.classes == nil or table.find(def.classes, classId) ~= nil).toBe(true)
					end
				end
			end
		end
		T.expect((seen[Rarities.HEROIC] or 0) > (seen[Rarities.LEGENDARY] or 0)).toBe(true)
		T.expect((seen[Rarities.LEGENDARY] or 0) > 0).toBe(true)
		T.expect(seen[Rarities.UNIQUE]).toBeNil()
		local materials = WorldBoss.rollMaterials(Rng.new(7))
		T.expect(#materials >= 1).toBe(true)
		T.expect(materials[1].id).toBe("essence_crystal")
	end)
end)

T.describe("World boss: client state (S149)", function()
	T.it("publicOf carries the spot, the times, the rounded HP and the levels; mineOf the own line", function()
		local occ = WorldBoss.list(tuesday(), tuesday() + DAY)[2]
		local p = WorldBoss.publicOf(occ, { phase = "active", hp = 0.4567, bossPhase = 2 })
		local spot = WorldBoss.spot()
		T.expect(p.id).toBe(occ.id)
		T.expect({ p.boss, p.nameKey, p.map }).toEqual({ Data.boss, WorldBoss.def().nameKey, Data.map })
		T.expect({ p.x, p.z, p.r }).toEqual({ spot.x, spot.z, spot.r })
		T.expect({ p.startsAt, p.endsAt }).toEqual({ occ.startsAt, occ.endsAt })
		T.expect(p.hp).toBeNear(0.46, 1e-9)
		T.expect({ p.phase, p.bossPhase, p.level, p.minLevel }).toEqual({ "active", 2, 100, 70 })
		T.expect(p.mine).toBeNil()
		T.expect(WorldBoss.mineOf(250, 1000, false, "share")).toEqual({
			points = 250,
			pct = 0.25,
			ok = false,
			reason = "share",
			need = 1,
		})
		T.expect(WorldBoss.mineOf(0, 0, false, "level").pct).toBe(0)
		T.expect(WorldBoss.mineOf(10, 100, true, nil).reason).toBeNil()
		T.expect(WorldBoss.idleOf(occ.startsAt - 1)).toEqual({ next = { id = occ.id, startsAt = occ.startsAt } })
	end)

	T.it("no PvP in the fighters' circle while the boss lives", function()
		local spot = WorldBoss.spot()
		local edge = spot.r + Data.fighterReach
		T.expect(Data.pvpSafe).toBe(true)
		T.expect(WorldBoss.pvpSafe(spot, spot.x, spot.z, true)).toBe(true)
		T.expect(WorldBoss.pvpSafe(spot, spot.x + edge, spot.z, true)).toBe(true)
		T.expect(WorldBoss.pvpSafe(spot, spot.x + edge + 1, spot.z, true)).toBe(false)
		T.expect(WorldBoss.pvpSafe(spot, spot.x, spot.z, false)).toBe(false)
		-- S156: the vestibule in front of the opening is safe at every hour (kurhan R07: towards the main entrance)
		local a = Data.antechamber
		local vx, vz = WorldBoss.antechamberAt(spot)
		T.expect(math.abs(math.sqrt(a.dirX ^ 2 + a.dirZ ^ 2) - 1) < 1e-3).toBe(true)
		T.expect(math.sqrt((vx - 532) ^ 2 + (vz - 364) ^ 2) < 1).toBe(true)
		T.expect(WorldBoss.pvpSafe(spot, vx, vz, false)).toBe(true)
		T.expect(WorldBoss.pvpSafe(spot, vx + a.r - 1, vz, false)).toBe(true)
		T.expect(WorldBoss.pvpSafe(spot, vx + a.r + 1, vz, false)).toBe(false)
		T.expect(WorldBoss.inArena(spot, spot.x - edge + 1, spot.z)).toBe(true)
	end)
end)

T.describe("World boss: the spot (S149)", function()
	T.it("stands on dry, gentle ground in the whole circle, inside a late area and the map", function()
		local map = assert(Maps.get(Data.map), Data.map)
		local region = assert(RegionTerrain.get(Data.map), Data.map)
		T.expect(#Data.spots).toBe(1)
		for _, spot in Data.spots do
			T.expect(spot.r).toBe(135) -- 2026-12-23: Hrimvald's barrow (S149: 70)
			T.expect(MapTerrain.walkable(Data.map, spot.x, spot.z, spot.r)).toBe(true)
			T.expect(region.dryAround(spot.x, spot.z, spot.r)).toBe(true)
			for dx = -spot.r, spot.r, 7 do
				for dz = -spot.r, spot.r, 7 do
					if dx * dx + dz * dz <= spot.r * spot.r then
						local ok = MapTerrain.walkable(Data.map, spot.x + dx, spot.z + dz)
						T.expect(`{dx} {dz} {ok}`).toBe(`{dx} {dz} true`)
					end
				end
			end
			-- 2026-12-23: the floor reaches 15 past the old square, at the mountains' foot: well inside the map's free edge
			-- (its unseen wall, Logic/MapRim), 40 studs off it all round
			local inside = assert((region :: any).inside, "the free edge")
			for k = 0, 35 do
				local a = k * math.pi / 18
				local x, z = spot.x + math.cos(a) * spot.r, spot.z + math.sin(a) * spot.r
				T.expect(`{k} {inside(x, z, 40)}`).toBe(`{k} true`)
			end
			T.expect(math.abs(spot.x) <= map.size.x / 2 and math.abs(spot.z) <= map.size.z / 2).toBe(true)
			local area: Areas.Area? = nil
			for _, a in Areas.byMap[Data.map].areas do
				local rect = a.rect
				if spot.x >= rect[1] and spot.x <= rect[3] and spot.z >= rect[2] and spot.z <= rect[4] then
					area = a
				end
			end
			local found = assert(area, "the spot's area")
			-- 2026-12-23: its middle lies in the temple's ground (85-95), beside the Ice Watch's (88-100; S149: in it)
			T.expect(found.lv[1] >= 85 and found.lv[2] >= 95).toBe(true)
		end
	end)

	T.it("keeps away from portals, cave mouths, hideouts, roads, water and landmarks", function()
		local data = Areas.byMap[Data.map]
		for _, spot in Data.spots do
			for _, portal in Portals.onMap(Data.map) do
				T.expect(`{portal.id} {dist(spot.x, spot.z, portal.x, portal.z) >= SPACING}`).toBe(`{portal.id} true`)
			end
			for _, cave in data.caves do
				T.expect(`{cave.cave} {dist(spot.x, spot.z, cave.x, cave.z) >= SPACING}`).toBe(`{cave.cave} true`)
			end
			for _, lair in data.lairs or {} do
				T.expect(`{lair.id} {dist(spot.x, spot.z, lair.x, lair.z) >= SPACING}`).toBe(`{lair.id} true`)
			end
			T.expect(roadEdge(Data.map, spot.x, spot.z) >= SPACING).toBe(true)
			for _, lake in data.lakes do
				T.expect(dist(spot.x, spot.z, lake.x, lake.z) >= lake.r + spot.r).toBe(true)
			end
			T.expect(AreaSpawns.nearStream(data.streams, spot.x, spot.z, AreaSpawns.STREAM_CLEARANCE + spot.r))
				.toBe(false)
			-- (2026-12-23: but the barrow's own two circles, Data/WorldModels hrimvald_barrow `keep`)
			local own = WorldModels.keepOff("hrimvald_barrow")
			T.expect(#own).toBe(2)
			for _, c in data.avoid do
				local mine = false
				for _, k in own do
					mine = mine or (math.abs(k.x - c.x) < 0.01 and math.abs(k.z - c.z) < 0.01 and k.r == c.r)
				end
				T.expect(mine or dist(spot.x, spot.z, c.x, c.z) >= c.r + spot.r).toBe(true)
			end
		end
	end)
end)

T.describe("World boss: the boss (S149)", function()
	T.it("is no dungeon boss: not in the dungeon list, its map's dungeon keeps Vaelgrath", function()
		T.expect(table.find(Bosses.list, WorldBoss.def())).toBeNil()
		T.expect(table.find(Bosses.world, WorldBoss.def()) ~= nil).toBe(true)
		T.expect((Bosses.forRegion(Data.map) :: any).id).toBe("vaelgrath")
		local def = WorldBoss.def()
		T.expect(def.enrageAfter).toBe(3600) -- owner 2026-10-20: 60 min (S149: 13 min)
		T.expect(def.timeLimit).toBe(5400) -- audit R01 P7 (owner 2026-12-15): 90 min (2026-10-20: 2 h)
		-- three brands at once
		local brands = 0
		for _, attack in def.attacks do
			if attack.mechanic == "mark" and attack.mark then
				brands = math.max(brands, attack.mark.count or 1)
			end
		end
		T.expect(brands).toBe(3)
	end)
end)

T.describe("World boss: the view (S149b)", function()
	local occ = WorldBoss.list(tuesday(), tuesday() + DAY)[2]
	local function public(phase: string, hp: number?, mine: any?): any
		local p: any = WorldBoss.publicOf(occ, { phase = phase :: any, hp = hp or 1, bossPhase = 1 })
		p.mine = mine
		return p
	end

	T.it("markerOf: the barrow with the next start between occurrences, the phase and its time during one", function()
		local spot = WorldBoss.spot()
		local idle = WorldBoss.markerOf(WorldBoss.idleOf(occ.startsAt - 5000), occ.startsAt - 5000)
		T.expect({ idle.state, idle.map, idle.x, idle.z, idle.at }).toEqual({
			"idle",
			Data.map,
			spot.x,
			spot.z,
			occ.startsAt,
		})
		T.expect(WorldBoss.markerLive(idle)).toBe(false)
		-- before the first send: the next start from the clock
		T.expect(WorldBoss.markerOf(nil, occ.startsAt - 5000).at).toBe(occ.startsAt)
		local warn = WorldBoss.markerOf(public("warn"), occ.startsAt - 60)
		T.expect({ warn.state, warn.at }).toEqual({ "warn", occ.startsAt })
		T.expect(WorldBoss.markerLive(warn)).toBe(true)
		local active = WorldBoss.markerOf(public("active", 0.63), occ.startsAt + 60)
		T.expect({ active.state, active.at, active.hp }).toEqual({ "active", occ.endsAt, 0.63 })
		for _, phase in { "slain", "left" } do
			local m = WorldBoss.markerOf(public(phase), occ.endsAt)
			T.expect({ m.state, m.at == nil, WorldBoss.markerLive(m) }).toEqual({ phase, true, true })
		end
	end)

	T.it("cardOf: asleep / wakes / fights / slain / gone, the reward level, claimed, blows and loot", function()
		local states: { { any } } = {
			{ WorldBoss.idleOf(occ.startsAt - 5000), "sleeps", occ.startsAt },
			{ public("warn"), "wakes", occ.startsAt },
			{ public("active", 0.5), "fights", occ.endsAt },
			{ public("slain"), "slain", -1 },
			{ public("left"), "left", -1 },
		}
		for _, case in states do
			local card = WorldBoss.cardOf(case[1], { level = 90, now = occ.startsAt - 5000 })
			T.expect({ card.state, card.at or -1 }).toEqual({ case[2], case[3] })
		end
		local card = WorldBoss.cardOf(public("active", 0.5), { level = 90, now = occ.startsAt })
		T.expect(card.hp).toBe(0.5)
		T.expect({ card.boss, card.map, card.level, card.minLevel }).toEqual({ Data.boss, Data.map, 100, 70 })
		T.expect(card.placeKey).toBe(WorldBoss.spot().nameKey)
		T.expect(card.players).toEqual({ 10, 20 })
		T.expect(card.belowLevel).toBe(false)
		T.expect(card.claimed).toBe(false)
		T.expect(WorldBoss.cardOf(public("active"), { level = 69, now = 0 }).belowLevel).toBe(true)
		T.expect(WorldBoss.cardOf(public("active"), { level = 70, now = 0 }).belowLevel).toBe(false)
		local claimed = public("active", 1, WorldBoss.mineOf(10, 100, false, "claimed"))
		T.expect(WorldBoss.cardOf(claimed, { level = 90, now = 0 }).claimed).toBe(true)
		local share = public("active", 1, WorldBoss.mineOf(1, 100, false, "share"))
		T.expect(WorldBoss.cardOf(share, { level = 90, now = 0 }).claimed).toBe(false)
		-- the blows to know: the dodges and the three mechanics, never the plain blows
		local kinds: { [string]: string } = {}
		for _, attack in card.attacks do
			kinds[attack.id] = attack.kind
			T.expect({ attack.nameKey, pl[attack.nameKey] ~= nil, en[attack.nameKey] ~= nil }).toEqual({
				attack.nameKey,
				true,
				true,
			})
			local kindKey = `worldboss.card.kind.{attack.kind}`
			T.expect({ kindKey, pl[kindKey] ~= nil, en[kindKey] ~= nil }).toEqual({ kindKey, true, true })
		end
		T.expect(kinds).toEqual({
			glacierStomp = "avoid",
			iceSpikes = "avoid",
			avalanche = "avoid",
			shatterStone = "split",
			frostBrand = "mark",
			endlessWinter = "channel",
		})
		T.expect(card.rarities).toEqual({ Rarities.HEROIC, Rarities.LEGENDARY, Rarities.MYTHIC })
		-- owner 2026-12-11: the rare materials of the Legendary / Mythic smith recipes
		T.expect(card.materials).toEqual({ "essence_crystal", "legend_core", "rare_frostcore", "rare_starmetal" })
	end)

	T.it("panelOf: full on the boss's map, one line elsewhere during the warning and the fight", function()
		T.expect(WorldBoss.panelOf(nil, Data.map)).toBeNil()
		T.expect(WorldBoss.panelOf(WorldBoss.idleOf(occ.startsAt - 5000), Data.map)).toBeNil()
		for _, phase in { "warn", "active", "slain", "left" } do
			T.expect(WorldBoss.panelOf(public(phase), Data.map)).toBe("full")
		end
		T.expect(WorldBoss.panelOf(public("warn"), "meadows")).toBe("line")
		T.expect(WorldBoss.panelOf(public("warn"), nil)).toBe("line")
		-- S149c: the line stays through the fight (the owner: it vanished too fast)
		T.expect(WorldBoss.panelOf(public("active"), "meadows")).toBe("line")
		T.expect(WorldBoss.panelOf(public("left"), "meadows")).toBeNil()
		T.expect(WorldBoss.panelOf(public("slain"), "city")).toBeNil()
	end)

	T.it("UI plan phase 2: the line on other maps only from the reward's level, the boss's map always", function()
		local min = WorldBoss.minLevel()
		T.expect(WorldBoss.panelOf(public("warn"), "meadows", min - 1)).toBeNil()
		T.expect(WorldBoss.panelOf(public("active"), "meadows", min - 1)).toBeNil()
		T.expect(WorldBoss.panelOf(public("warn"), "meadows", min)).toBe("line")
		T.expect(WorldBoss.panelOf(public("active"), "meadows", min + 10)).toBe("line")
		T.expect(WorldBoss.panelOf(public("warn"), Data.map, 1)).toBe("full")
	end)

	T.it(
		"UI plan phase 2: the announcements name the boss's map as a place, in its case (Studio 2026-10-31)",
		function()
			-- WorldBossService's `at`: the map's name key with .at for .name ("na Lodowych Szczytach", not "na Lodowe Szczyty")
			local nameKey = `map.{Data.map}.name`
			local at = string.gsub(nameKey, "%.name$", "") .. ".at"
			for lang, strings in { pl = pl, en = en } do
				local s = strings :: any
				T.expect({ lang, type(s[nameKey]) == "string", type(s[at]) == "string" }).toEqual({ lang, true, true })
				for _, key in { "worldboss.warn", "worldboss.spawn" } do
					T.expect({ lang, key, string.find(s[key], "{at}", 1, true) ~= nil }).toEqual({ lang, key, true })
					T.expect({ lang, key, string.find(s[key], "{map}", 1, true) ~= nil }).toEqual({ lang, key, false })
				end
			end
			T.expect(string.sub((pl :: any)[at], 1, 3)).toBe("na ")
		end
	)

	T.it("lineOf: the countdown to the start, then the time left of the fight (S149c)", function()
		T.expect({ WorldBoss.lineOf(public("warn"), occ.startsAt - 125) }).toEqual({ "hud.worldboss.line", 125 })
		T.expect({ WorldBoss.lineOf(public("active"), occ.startsAt + 60) }).toEqual({
			"hud.worldboss.lineActive",
			occ.endsAt - occ.startsAt - 60,
		})
		T.expect({ WorldBoss.lineOf(public("slain"), occ.endsAt) }).toEqual({})
		T.expect({ WorldBoss.lineOf(WorldBoss.idleOf(0), 0) }).toEqual({})
		for _, key in { "hud.worldboss.line", "hud.worldboss.lineActive" } do
			for _, lang in { pl, en } do
				local text = assert(lang[key], key)
				for _, arg in { "{boss}", "{time}", "{place}" } do
					T.expect({ key, string.find(text, arg, 1, true) ~= nil }).toEqual({ key, true })
				end
			end
		end
	end)

	T.it("zoneNote: the safe circle of a living boss on its map only", function()
		local spot = WorldBoss.spot()
		local edge = spot.r + Data.fighterReach
		T.expect(WorldBoss.zoneNote(public("active"), Data.map, spot.x, spot.z)).toBe("worldboss.safeZone")
		T.expect(WorldBoss.zoneNote(public("active"), Data.map, spot.x + edge, spot.z)).toBe("worldboss.safeZone")
		T.expect(WorldBoss.zoneNote(public("active"), Data.map, spot.x + edge + 1, spot.z)).toBeNil()
		T.expect(WorldBoss.zoneNote(public("active"), "meadows", spot.x, spot.z)).toBeNil()
		for _, phase in { "warn", "left" } do
			T.expect(WorldBoss.zoneNote(public(phase), Data.map, spot.x, spot.z)).toBeNil()
		end
		-- audit lochy R01 P8: the linger after the kill stays safe
		T.expect(WorldBoss.zoneNote(public("slain"), Data.map, spot.x, spot.z)).toBe("worldboss.safeZone")
		T.expect(WorldBoss.zoneNote(WorldBoss.idleOf(0), Data.map, spot.x, spot.z)).toBeNil()
		T.expect(pl["worldboss.safeZone"] ~= nil and en["worldboss.safeZone"] ~= nil).toBe(true)
		T.expect(pl[spot.nameKey] ~= nil and en[spot.nameKey] ~= nil).toBe(true)
	end)
end)

T.describe("World boss: the arena is a reserved place (S149b)", function()
	T.it("the area groups, the arrival points and Auto Hunt keep out of r + LAIR_CLEARANCE", function()
		local spot = WorldBoss.spot()
		local def = Areas.byMap[Data.map]
		local reach = spot.r + AreaSpawns.LAIR_CLEARANCE
		local circles = AreaSpawns.reservedCircles(def)
		-- (2026-12-23: and the Elites' own places in the monster camps' models)
		local function elites(d: any): number
			return #AreaSpawns.placeElites(d)
		end
		local function courtyards(d: any): number
			local n = 0
			for _, area in d.areas do
				n += if area.party then #area.party.courtyards else 0
			end
			return n
		end
		T.expect(#circles).toBe(#AreaSpawns.lairCircles(def) + 1 + elites(def) + courtyards(def))
		local found = false
		for _, c in circles do
			if c.x == spot.x and c.z == spot.z then
				found = true
				T.expect(c.r).toBe(reach)
			end
		end
		T.expect(found).toBe(true)
		-- other maps: only their hideouts, Elites and (2026-12-25) the courtyards of their party grounds
		for _, mapId in { "meadows", "duskwood", "ashen" } do
			local other = Areas.byMap[mapId]
			T.expect(#AreaSpawns.reservedCircles(other))
				.toBe(#AreaSpawns.lairCircles(other) + elites(other) + courtyards(other))
			T.expect(AreaSpawns.reservedAt(other, spot.x, spot.z)).toBe(AreaSpawns.lairAt(other, spot.x, spot.z) ~= nil)
		end
		local map = assert(Maps.get(Data.map), Data.map)
		for _, s in AreaSpawns.region(def, { x = map.size.x, z = map.size.z }) do
			if dist(s.position.x, s.position.z, spot.x, spot.z) < reach then
				error(`group {s.id} stands in the world boss's arena`)
			end
		end
		for _, area in def.areas do
			local arrive = (area :: any).arrive
			if arrive then
				T.expect({ area.id, dist(arrive.x, arrive.z, spot.x, spot.z) >= reach }).toEqual({ area.id, true })
			end
		end
		T.expect(AreaSpawns.reservedAt(def, spot.x, spot.z)).toBe(true)
		T.expect(AreaSpawns.reservedAt(def, spot.x + spot.r + 1, spot.z)).toBe(true)
		T.expect(AreaSpawns.reservedAt(def, spot.x + reach - 1, spot.z)).toBe(true)
		T.expect(AreaSpawns.reservedAt(def, spot.x + reach + 1, spot.z)).toBe(false)
	end)

	T.it("the map search leads to the barrow by the boss, the place and the words 'world boss'", function()
		local index = MapSearch.build(function(key: string): string
			return pl[key] or key
		end)
		for _, query in { "Hrimvald", "kurhan", "boss swiata" } do
			local found = false
			for _, result in MapSearch.search(index, query) do
				if result.kind == "worldboss" then
					found = true
					T.expect({ result.map, result.x, result.z }).toEqual({
						Data.map,
						WorldBoss.spot().x,
						WorldBoss.spot().z,
					})
				end
			end
			T.expect({ query, found }).toEqual({ query, true })
		end
	end)
end)

T.describe("World boss: contribution factor, named items and pity (S149c)", function()
	T.it("the factor: 0.5 for a token share, 1 for an even one, 2 at most", function()
		T.expect(WorldBoss.factor(100, 1000, 10)).toBeNear(1, 1e-9)
		T.expect(WorldBoss.factor(0, 1000, 10)).toBeNear(0.5, 1e-9)
		T.expect(WorldBoss.factor(10, 1000, 10)).toBeNear(0.55, 1e-9)
		T.expect(WorldBoss.factor(200, 1000, 10)).toBeNear(1.5, 1e-9)
		T.expect(WorldBoss.factor(300, 1000, 10)).toBeNear(2, 1e-9)
		T.expect(WorldBoss.factor(900, 1000, 10)).toBeNear(2, 1e-9)
		T.expect(WorldBoss.factor(0, 0, 0)).toBe(1)
	end)

	T.it("the rarity table is Heroic 60 / Legendary 34 / Mythic 6, the Legendary and Mythic weights times f", function()
		T.expect(Data.reward.rarity).toEqual({ [3] = 60, [4] = 34, [5] = 6 })
		T.expect(WorldBoss.rarityWeights(1)).toEqual({ [3] = 60, [4] = 34, [5] = 6 })
		T.expect(WorldBoss.rarityWeights(2)).toEqual({ [3] = 60, [4] = 68, [5] = 12 })
		T.expect(WorldBoss.rarityWeights(0.5)).toEqual({ [3] = 60, [4] = 17, [5] = 3 })
		-- a bigger factor gives more Mythics over many rolls
		local function mythics(f: number): number
			local n = 0
			for seed = 1, 3000 do
				local drop = WorldBoss.rollItem(100, "Warrior", Rng.new(seed), f)
				if drop and drop.rarity == Rarities.MYTHIC then
					n += 1
				end
			end
			return n
		end
		T.expect(mythics(2) > mythics(1) * 1.25).toBe(true) -- 12 / 140 next to 6 / 100
		T.expect(mythics(0.5) < mythics(1)).toBe(true)
	end)

	T.it("named chance: 4 % x f, +1 % per fight without one, certain after 30", function()
		local n = Data.reward.named
		T.expect({ n.chance, n.step, n.pityAt }).toEqual({ 0.04, 0.01, 30 })
		T.expect(WorldBoss.namedChance(1, 0)).toBeNear(0.04, 1e-9)
		T.expect(WorldBoss.namedChance(2, 0)).toBeNear(0.08, 1e-9)
		T.expect(WorldBoss.namedChance(0.5, 10)).toBeNear(0.12, 1e-9)
		T.expect(WorldBoss.namedChance(1, 29)).toBeNear(0.33, 1e-9)
		T.expect(WorldBoss.namedChance(0.5, 30)).toBe(1)
		-- the roll: a hit resets the count, a miss adds one; never 31 fights in a row without one
		local rng = Rng.new(7)
		local dry, longest, hits = 0, 0, 0
		for _ = 1, 3000 do
			local id, nextDry = WorldBoss.rollNamed("Mage", 0.5, dry, rng)
			if id then
				T.expect(table.find(WorldBoss.namedOf("Mage"), id) ~= nil).toBe(true)
				T.expect(nextDry).toBe(0)
				hits += 1
			else
				T.expect(nextDry).toBe(dry + 1)
			end
			dry = nextDry
			longest = math.max(longest, dry)
		end
		T.expect(longest <= n.pityAt).toBe(true)
		T.expect(hits > 0).toBe(true)
		-- rare: about one in 13 fights of an even share
		local even, fights = 0, 0
		dry = 0
		local r = Rng.new(11)
		for _ = 1, 20000 do
			local id, nextDry = WorldBoss.rollNamed("Hunter", 1, dry, r)
			fights += 1
			even += if id then 1 else 0
			dry = nextDry
		end
		T.expect(even / fights > 1 / 18 and even / fights < 1 / 9).toBe(true)
		T.expect({ WorldBoss.rollNamed("Nobody", 1, 3, Rng.new(1)) }).toEqual({ nil, 3 })
	end)

	T.it("ten named items, two to drop per class: Mythic, bound, the class wears them, localized", function()
		local all: { [string]: boolean } = {}
		for _, classId in { "Warrior", "Hunter", "Mage", "Cleric" } do
			-- owner 2026-12-11: the two named chest armours (Hunter, Mage) are crafted, the drop list keeps the rest;
			-- audit lochy R01 P5: so those classes have a ring / an amulet as their second one to drop
			local list = Data.reward.named.byClass[classId]
			local crafted = if classId == "Hunter" or classId == "Mage" then 1 else 0
			T.expect(#list).toBe(2 + crafted)
			T.expect(#WorldBoss.namedOf(classId)).toBe(2)
			for _, id in list do
				T.expect({ id, table.find(WorldBoss.namedOf(classId), id) ~= nil })
					.toEqual({ id, (Items.get(id) :: any).slot ~= "armor" })
			end
			local weapon = 0
			for _, id in list do
				local def = Items.get(id) :: any
				T.expect({ id, def ~= nil }).toEqual({ id, true })
				all[id] = true
				T.expect({ id, def.rarity, def.bossId, def.bind, def.level })
					.toEqual({ id, Rarities.MYTHIC, Data.boss, "pickup", 100 })
				T.expect({ id, def.classes == nil or table.find(def.classes, classId) ~= nil }).toEqual({ id, true })
				T.expect({
					id,
					pl[def.nameKey] ~= nil,
					en[def.nameKey] ~= nil,
					pl[def.descKey] ~= nil,
					en[def.descKey] ~= nil,
				}).toEqual({ id, true, true, true, true })
				if def.slot == "weapon" then
					weapon += 1
				end
			end
			T.expect({ classId, weapon }).toEqual({ classId, 1 })
		end
		local n = 0
		for _, def in Items.uniques do
			if def.bossId == Data.boss then
				n += 1
				T.expect({ def.id, all[def.id] }).toEqual({ def.id, true })
			end
		end
		T.expect(n).toBe(10)
		-- the Mage staff is an ice weapon (its fixed effects are ice ones)
		local staff = Items.get("unique_hrimvald_staff") :: any
		T.expect({ staff.elemental, staff.element, Data.reward.named.element }).toEqual({ true, "ice", "ice" })
	end)

	-- the owner: rare and better than the dungeon bosses' named items
	T.it("named items: about 15 % above a rolled Mythic of the base, above the dungeon bosses' named ones", function()
		local mythic = Rarities.get(Rarities.MYTHIC).baseMul
		local function baseOf(def: any): any
			for _, other in Items.byId do
				local o: any = other
				if o.type == def.type and o.level == def.level and o.fixedBonuses == nil then
					return o
				end
			end
			return nil
		end
		for classId, list in Data.reward.named.byClass do
			for _, id in list do
				local def = Items.get(id) :: any
				local base = assert(baseOf(def), id)
				-- base stats: 1.13-1.17 x a rolled Mythic's (Rarities baseMul), above the dungeon named items' 1.26
				local rolled: any =
					ItemRoll.itemStats(ItemRoll.rollItem(base.id, 100, Rarities.MYTHIC, Rng.new(1), "r"))
				local mine: any = ItemRoll.itemStats(ItemRoll.rollItem(id, 100, Rarities.MYTHIC, Rng.new(1), "n"))
				local rows: { { any } } = {}
				for stat, v in rolled.base do
					table.insert(rows, { stat, v, mine.base[stat] or 0 })
				end
				if rolled.weapon then
					table.insert(rows, { "dmg", rolled.weapon.dmg, mine.weapon.dmg })
					table.insert(rows, { "mdmg", rolled.weapon.mdmg, mine.weapon.mdmg })
				end
				T.expect({ id, #rows > 0 }).toEqual({ id, true })
				for _, p in rows do
					if p[2] >= 20 then
						local ratio = p[3] / p[2]
						T.expect({ id, p[1], ratio >= 1.12 and ratio <= 1.18 }).toEqual({ id, p[1], true })
					end
				end
				T.expect(1.40 / mythic > 1.26 / mythic * 1.1).toBe(true)
				-- the whole item (ItemScore): >= 1.15 x the mean rolled Mythic of its base for the class
				local named = ItemRoll.rollItem(id, 100, Rarities.MYTHIC, Rng.new(1), "n")
				if def.elemental then
					named.el = Data.reward.named.element
				end
				local score = ItemScore.score(named, classId)
				local sum = 0
				for seed = 1, 40 do
					local item = ItemRoll.rollItem(base.id, 100, Rarities.MYTHIC, Rng.new(seed), "r", classId)
					if def.elemental then
						item.el = Data.reward.named.element
					end
					sum += ItemScore.score(item, classId)
				end
				T.expect({ id, classId, score >= 1.15 * sum / 40 }).toEqual({ id, classId, true })
				-- above every dungeon boss named item of the same slot the class wears
				for _, other in Items.uniques do
					local o: any = other
					if
						o.bossId ~= Data.boss
						and o.slot == def.slot
						and table.find(o.classes or { classId }, classId)
					then
						local theirs =
							ItemScore.score(ItemRoll.rollItem(o.id, o.level, Rarities.MYTHIC, Rng.new(1), "d"), classId)
						T.expect({ id, o.id, score > theirs }).toEqual({ id, o.id, true })
					end
				end
			end
		end
	end)

	T.it("an absent winner's parcel part: pending for its character until applied", function()
		local box = Mail.newBox()
		local function parcel(id: string, charId: string, part: any?): any
			return {
				id = id,
				from = "system",
				subjectKey = "mail.subject.worldBossAbsent",
				args = { pct = "12.5", f = "1.12" },
				gold = 10,
				items = {},
				createdAt = 0,
				expiresAt = 1e12,
				charId = charId,
				worldBoss = part,
			}
		end
		box.parcels.a = parcel("a", "c1", { occ = "wb2026101308", exp = 500, named = false })
		box.parcels.b = parcel("b", "c2", { occ = "wb2026101308", exp = 400, named = true })
		box.parcels.c = parcel("c", "c1", nil)
		box.parcels.d = parcel("d", "c1", { occ = "wb2026101220", exp = 300, named = true, applied = true })
		local pending = Mail.pendingWorldBoss(box, "c1")
		T.expect(pending).toEqual({ a = box.parcels.a.worldBoss })
		T.expect(Mail.pendingWorldBoss(box, "c3")).toEqual({})
		for _, key in { "mail.subject.worldBossAbsent", "mail.subject.worldBossShare", "worldboss.rewardCard.share" } do
			for _, lang in { pl, en } do
				local text = lang[key]
				T.expect({ key, text ~= nil and string.find(text, "{pct}", 1, true) ~= nil }).toEqual({ key, true })
				T.expect({ key, string.find(text, "{f}", 1, true) ~= nil }).toEqual({ key, true })
			end
		end
		T.expect({ pl["worldboss.pending"] ~= nil, en["worldboss.pending"] ~= nil }).toEqual({ true, true })
	end)
end)

T.describe("World boss: audit lochy R01", function()
	T.it("P1 gathering: fresh messages of other servers, the fullest under the cap, ties to the lower JobId", function()
		local G = Gather.Data
		local occ = { id = "wb2026121516", startsAt = 100000, endsAt = 100000 + WorldBoss.def().timeLimit }
		T.expect(G.before).toBe(900)
		T.expect(Gather.open(occ, occ.startsAt - 901)).toBe(false)
		T.expect(Gather.open(occ, occ.startsAt - 900)).toBe(true)
		T.expect(Gather.open(occ, occ.endsAt - 1)).toBe(true)
		T.expect(Gather.open(occ, occ.endsAt)).toBe(false)
		local now = 5000
		local book: Gather.Book = {}
		-- malformed, own, old and foreign-typed messages are dropped
		T.expect(Gather.accept(book, nil, "me", now)).toBe(false)
		T.expect(Gather.accept(book, { j = "me", o = occ.id, n = 5, f = 3, t = now }, "me", now)).toBe(false)
		T.expect(Gather.accept(book, { j = "a", o = occ.id, n = "5", f = 3, t = now }, "me", now)).toBe(false)
		T.expect(Gather.accept(book, { j = "a", o = occ.id, n = 5, f = 3, t = now - G.stale - 1 }, "me", now))
			.toBe(false)
		T.expect(Gather.accept(book, { j = "b", o = occ.id, n = 12, f = 4, t = now }, "me", now)).toBe(true)
		T.expect(Gather.accept(book, { j = "c", o = occ.id, n = G.cap, f = 10, t = now }, "me", now)).toBe(true)
		T.expect(Gather.accept(book, { j = "d", o = occ.id, n = 20, f = 0, t = now }, "me", now)).toBe(true)
		T.expect(Gather.accept(book, { j = "e", o = "wbother", n = 22, f = 9, t = now }, "me", now)).toBe(true)
		-- an older message never replaces a newer one
		T.expect(Gather.accept(book, { j = "b", o = occ.id, n = 1, f = 4, t = now - 5 }, "me", now)).toBe(false)
		-- c is full (cap), d has no free place, e is another occurrence: b
		T.expect((Gather.best(book, occ.id, now) :: any).j).toBe("b")
		T.expect((Gather.pick(book, occ.id, 3, now, "me") :: any).j).toBe("b")
		T.expect(Gather.pick(book, occ.id, 12, now, "a")).toBeNil() -- equal, and "b" > "a": stay
		T.expect((Gather.pick(book, occ.id, 12, now, "z") :: any).j).toBe("b") -- equal, "b" < "z": go
		T.expect(Gather.pick(book, occ.id, 15, now, "me")).toBeNil()
		-- a sent player counts there at once
		local b = book.b
		Gather.sent(b)
		T.expect({ b.n, b.f }).toEqual({ 13, 3 })
		-- stale entries go
		Gather.prune(book, now + G.stale + 1)
		T.expect(next(book)).toBeNil()
		T.expect(Gather.worth(0, nil)).toBe(false)
		T.expect(Gather.worth(5, 0)).toBe(false)
		T.expect(Gather.message("j", "o", 3.7, -2, 9)).toEqual({ j = "j", o = "o", n = 3, f = 0, t = 9 })
	end)

	T.it("P2 crowd: orange up to 7, yellow 8-9, green from 10; publicOf carries it", function()
		T.expect({ WorldBoss.crowdLevel(0), WorldBoss.crowdLevel(7) }).toEqual({ "low", "low" })
		T.expect({ WorldBoss.crowdLevel(8), WorldBoss.crowdLevel(9) }).toEqual({ "near", "near" })
		T.expect({ WorldBoss.crowdLevel(10), WorldBoss.crowdLevel(25) }).toEqual({ "ok", "ok" })
		local occ = WorldBoss.list(tuesday(), tuesday() + DAY)[1]
		local p = WorldBoss.publicOf(occ, { phase = "active", hp = 1, bossPhase = 1, crowd = 8 })
		T.expect({ p.crowd, p.gather }).toEqual({ 8, nil })
		T.expect(WorldBoss.publicOf(occ, { phase = "warn", hp = 1, bossPhase = 1 }).crowd).toBe(0)
		for _, key in { "hud.worldboss.crowd" } do
			for _, lang in { pl, en } do
				local text = lang[key] or ""
				T.expect({ key, string.find(text, "{n}", 1, true) ~= nil, string.find(text, "{need}", 1, true) ~= nil })
					.toEqual({ key, true, true })
			end
		end
	end)

	T.it("P4 card: the class's droppable named items, the luck and the gathering for the reward's level", function()
		local occ = WorldBoss.list(tuesday(), tuesday() + DAY)[1]
		local p: any = WorldBoss.publicOf(occ, { phase = "warn", hp = 1, bossPhase = 1 })
		p.gather = 14
		local card = WorldBoss.cardOf(p, { level = 90, now = occ.startsAt - 60, class = "Warrior", pity = 12 })
		T.expect(card.named).toEqual({ "unique_hrimvald_axe", "unique_hrimvald_helm" })
		T.expect({ card.luck, card.pityAt, card.gather }).toEqual({ 12, 30, 14 })
		-- Hunter and Mage: the weapon and (audit lochy R01 P5) the ring / the amulet (the mantle and the robe are the
		-- smith's)
		T.expect(WorldBoss.cardOf(p, { level = 90, now = 0, class = "Hunter" }).named)
			.toEqual({ "unique_hrimvald_bow", "unique_hrimvald_ring" })
		T.expect(WorldBoss.cardOf(p, { level = 90, now = 0, class = "Mage" }).named)
			.toEqual({ "unique_hrimvald_staff", "unique_hrimvald_amulet" })
		-- below the reward's level: no gathering; the luck is clamped
		T.expect(WorldBoss.cardOf(p, { level = 60, now = 0 }).gather).toBeNil()
		T.expect(WorldBoss.cardOf(p, { level = 90, now = 0, pity = 99 }).luck).toBe(30)
		T.expect(WorldBoss.cardOf(WorldBoss.idleOf(0), { level = 90, now = 0 }).gather).toBeNil()
	end)

	T.it("no duplicate named item while the class's other one is missing", function()
		T.expect(WorldBoss.namedLeft("Warrior", nil)).toEqual({ "unique_hrimvald_axe", "unique_hrimvald_helm" })
		T.expect(WorldBoss.namedLeft("Warrior", { "unique_hrimvald_axe" })).toEqual({ "unique_hrimvald_helm" })
		local both = { "unique_hrimvald_axe", "unique_hrimvald_helm" }
		T.expect(WorldBoss.namedLeft("Warrior", both)).toEqual(both)
		for seed = 1, 40 do
			local id = WorldBoss.rollNamed("Cleric", 1, 30, Rng.new(seed), { "unique_hrimvald_crozier" })
			T.expect(id).toBe("unique_hrimvald_shield")
		end
		T.expect(WorldBoss.withGot(nil, "x")).toEqual({ "x" })
		T.expect(WorldBoss.withGot({ "x" }, "x")).toEqual({ "x" })
		T.expect(WorldBoss.withGot({ "x" }, "y")).toEqual({ "x", "y" })
	end)

	T.it("heals only after his circle stood empty a while", function()
		local e = Data.emptyHeal
		T.expect(WorldBoss.emptyHeal(e.after - 1, 1)).toBe(0)
		T.expect(WorldBoss.emptyHeal(e.after, 0.5)).toBeNear(e.rate * 0.5, 1e-12)
		T.expect(WorldBoss.emptyHeal(e.after + 100, 0)).toBe(0)
	end)

	T.it("texts of the gathering, the card and the timers exist in both languages", function()
		for _, key in
			{
				"worldboss.join.button",
				"worldboss.join.going",
				"worldboss.join.here",
				"worldboss.join.level",
				"worldboss.join.closed",
				"worldboss.join.studio",
				"worldboss.join.busy",
				"worldboss.join.full",
				"worldboss.join.gone",
				"worldboss.join.failed",
				"worldboss.join.arrived",
				"worldboss.card.gather",
				"worldboss.card.named",
				"worldboss.card.luck",
				"worldboss.card.noDup",
				"worldboss.timer.luck",
				"worldboss.timer.now",
			}
		do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
		for _, key in { "worldboss.card.every", "worldboss.card.every.short" } do
			for _, lang in { pl, en } do
				T.expect({ key, string.find(lang[key], "{weekend}", 1, true) ~= nil }).toEqual({ key, true })
			end
		end
	end)
end)

T.describe("World boss: audit lochy R01 round 2", function()
	T.it("P3 the HP of the crowd: 5 = 45 %, 20 = 100 %, a line between, never under the floor", function()
		local c = Data.crowdHp
		T.expect(WorldBoss.hpScale(5)).toBeNear(0.45, 1e-9)
		T.expect(WorldBoss.hpScale(20)).toBe(1)
		T.expect(WorldBoss.hpScale(40)).toBe(1)
		T.expect(WorldBoss.hpScale(10)).toBeNear(0.45 + 5 * 0.55 / 15, 1e-9)
		T.expect(WorldBoss.hpScale(0)).toBe(c.floor)
		T.expect(WorldBoss.hpScale(1) >= c.floor).toBe(true)
		-- more fighters: never less HP each, never more per fighter (the fight gets shorter with more)
		for n = 1, 25 do
			T.expect(WorldBoss.hpScale(n + 1) >= WorldBoss.hpScale(n)).toBe(true)
			T.expect(WorldBoss.hpScale(n + 1) / (n + 1) <= WorldBoss.hpScale(n) / n + 1e-12).toBe(true)
		end
	end)

	T.it("P4 EXP and gold times the factor x0.5..x1; the chances keep it up to x2", function()
		T.expect(WorldBoss.expMul(nil)).toBe(1)
		T.expect(WorldBoss.expMul(0.5)).toBe(0.5)
		T.expect(WorldBoss.expMul(0.2)).toBe(0.5)
		T.expect(WorldBoss.expMul(1.7)).toBe(1)
		local full = WorldBoss.reward(90, true)
		local token = WorldBoss.reward(90, true, nil, WorldBoss.factor(0, 100, 10))
		T.expect(token.exp).toBeNear(full.exp * 0.5, 1)
		T.expect(WorldBoss.reward(90, true, nil, 2).exp).toBe(full.exp)
		-- a consolation and a token share multiply
		T.expect(WorldBoss.reward(90, false, 3, 0.5).exp).toBeNear(full.exp * 0.25, 1)
		-- the threshold is 1 % of the points: one blow of a crowd's fight is not enough
		local total = 1e6
		T.expect({ WorldBoss.canReward(nil, 90, total * 0.0099, total, "wb1") }).toEqual({ false, "share" })
		T.expect({ WorldBoss.canReward(nil, 90, total * 0.01, total, "wb1") }).toEqual({ true })
	end)

	T.it(
		"P2 the own line: place of the participants, the factor, the way to the threshold; the tank's blows",
		function()
			local places, n = WorldBoss.places({ a = 50, b = 300, c = 0, d = 120 })
			T.expect(n).toBe(3)
			T.expect({ places.b, places.d, places.a, places.c }).toEqual({ 1, 2, 3, nil })
			local m = WorldBoss.mineOf(32, 1000, false, "share", 7, 18)
			T.expect({ m.place, m.of, m.need }).toEqual({ 7, 18, 1 })
			T.expect(m.f).toBeNear(WorldBoss.factor(32, 1000, 18), 0.05)
			T.expect(WorldBoss.mineOf(5, 1000, false, "share", 9, 18).need).toBe(0.5)
			T.expect(WorldBoss.mineOf(0, 1000, false, "share", nil, 18).place).toBeNil()
			T.expect(WorldBoss.thresholdProgress(0, 0)).toBe(0)
			-- the boss's blows on his target count at takenMul (Logic/WorldBoss.points `taken`)
			local c = Contribution.empty()
			c.taken = 1000
			T.expect(WorldBoss.points(c)).toBe(1000 * Data.share.takenMul)
			T.expect(Data.share.takenMul > 0 and Data.share.takenMul < 1).toBe(true)
			for _, key in { "hud.worldboss.mine", "hud.worldboss.threshold", "hud.worldboss.rewardOkF", "boss.crowd" } do
				T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
			end
			for _, arg in { "{pct}", "{rank}", "{total}" } do
				for _, lang in { pl, en } do
					T.expect({ arg, string.find(lang["hud.worldboss.mine"], arg, 1, true) ~= nil })
						.toEqual({ arg, true })
				end
			end
		end
	)

	T.it("P5 the seal: under the items' level in the named item's place, used from it", function()
		T.expect(WorldBoss.namedLevel()).toBe(100)
		for _, list in Data.reward.named.byClass do
			for _, id in list do
				T.expect({ id, (Items.get(id) :: any).level }).toEqual({ id, WorldBoss.namedLevel() })
			end
		end
		T.expect({ WorldBoss.namedDrop("unique_hrimvald_axe", 70) }).toEqual({ Data.reward.named.seal, true })
		T.expect({ WorldBoss.namedDrop("unique_hrimvald_axe", 99) }).toEqual({ Data.reward.named.seal, true })
		T.expect({ WorldBoss.namedDrop("unique_hrimvald_axe", 100) }).toEqual({ "unique_hrimvald_axe", false })
		local seal = Items.get(Data.reward.named.seal) :: any
		T.expect(seal ~= nil).toBe(true)
		T.expect({ seal.use.kind, seal.bind, seal.noSell, seal.stackable }).toEqual({ "seal", "pickup", true, true })
		for _, key in
			{ seal.nameKey, seal.descKey, "worldboss.seal.level", "worldboss.seal.done", "worldboss.card.seal" }
		do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
		-- the "from level 100" text says the items' level
		for _, lang in { pl, en } do
			T.expect(string.find(lang["worldboss.seal.level"], tostring(WorldBoss.namedLevel()), 1, true) ~= nil)
				.toBe(true)
		end
		-- the card tells a character under it
		local card = WorldBoss.cardOf(WorldBoss.idleOf(0), { level = 80, now = 0, class = "Warrior" })
		T.expect({ card.sealed, card.namedLevel }).toEqual({ true, 100 })
		T.expect(WorldBoss.cardOf(WorldBoss.idleOf(0), { level = 100, now = 0, class = "Warrior" }).sealed).toBe(false)
	end)

	T.it("P7 the card lists the five threats besides the blows, each with an icon and texts", function()
		local card = WorldBoss.cardOf(WorldBoss.idleOf(0), { level = 90, now = 0 })
		T.expect(#card.threats).toBe(5)
		local HazardPatterns = require("../src/shared/Data/HazardPatterns")
		for _, t in Data.threats do
			T.expect({ t.id, HazardPatterns.get(t.pattern) ~= nil }).toEqual({ t.id, true })
		end
		for _, threat in card.threats do
			T.expect(threat.icon ~= "").toBe(true)
			for _, key in { threat.nameKey, threat.shortKey, threat.infoKey } do
				T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
			end
			-- three words or so on top (GUST: little text, the rest under the "i")
			for _, lang in { pl, en } do
				local words = 0
				for _ in string.gmatch(lang[threat.shortKey], "%S+") do
					words += 1
				end
				T.expect({ threat.shortKey, words <= 4 }).toEqual({ threat.shortKey, true })
			end
		end
	end)

	T.it("P8 no PvP in the circle for the linger after the kill; P1 the top bar's reach", function()
		local spot = WorldBoss.spot()
		-- WorldBossService passes true for the living boss and the linger after the kill
		T.expect(WorldBoss.pvpSafe(spot, spot.x, spot.z, true)).toBe(true)
		T.expect(WorldBoss.pvpSafe(spot, spot.x, spot.z, false)).toBe(false)
		T.expect(Data.schedule.linger).toBe(60)
		local reach = spot.r + Data.fighterReach + Data.barReach
		T.expect(WorldBoss.barNear(spot, spot.x + reach, spot.z)).toBe(true)
		T.expect(WorldBoss.barNear(spot, spot.x + reach + 1, spot.z)).toBe(false)
		for _, key in { "worldboss.rewardCard.consolation", "worldboss.rewardCard.leftTitle" } do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
	end)
end)

return nil
