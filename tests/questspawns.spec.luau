--!strict
-- Q-typy-zadan (2026-12-15, docs/zespol/questy/R01/zabij.md): quest monsters by rule (Logic/QuestSpawns,
-- Data/QuestSpawnRules), the encounter objective types and the kill credit by share of the damage.

local Areas = require("../src/shared/Data/Areas")
local Locale = require("../src/shared/Util/Locale")
local QuestLogic = require("../src/shared/Logic/QuestLogic")
local QuestSpawnRules = require("../src/shared/Data/QuestSpawnRules")
local QuestSpawns = require("../src/shared/Logic/QuestSpawns")
local Quests = require("../src/shared/Data/Quests")
local Rng = require("../src/shared/Logic/Rng")
local SideQuests = require("../src/shared/Logic/SideQuests")
local Test = require("./Test")
local WorldModels = require("../src/shared/Logic/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function hasText(key: string): boolean
	return Locale.has(key, "pl") and Locale.has(key, "en")
end

-- Three real anchors of one map (trails and objects in the synthetic objectives).
local ANCHORS: { string } = {}
do
	local list: { any } = Areas.byMap.meadows.questAnchors or {}
	for i = 1, 3 do
		table.insert(ANCHORS, list[i].id)
	end
end

local function lookupPl(key: string, args: { [string]: any }?): string
	return Locale.T(key, args, "pl")
end

describe("QuestSpawns levels (the level rule)", function()
	it("never puts a quest monster below its quest: normal +1..+3, Elites +2..+3 with their variant", function()
		for questLevel = 1, 100 do
			for step = 0, 10 do
				local roll = step / 10
				local level, variant = QuestSpawns.levelFor(questLevel, "normal", roll)
				expect(variant).toBe("normal")
				expect(level).toBeBetween(questLevel + 1, questLevel + 3)
				local eliteLevel, eliteVariant = QuestSpawns.levelFor(questLevel, "elite", roll)
				expect(eliteVariant).toBe("elite")
				expect(QuestSpawns.finalLevel(eliteLevel, eliteVariant)).toBeBetween(questLevel + 2, questLevel + 3)
			end
		end
	end)

	it("spans the whole range over the rolls", function()
		local seen: { [number]: boolean } = {}
		local rng = Rng.new(7)
		for _ = 1, 200 do
			local level = QuestSpawns.levelFor(50, "normal", rng:next())
			seen[level - 50] = true
		end
		expect(seen[1] and seen[2] and seen[3]).toBe(true)
	end)

	it("keeps the rule's numbers above the quest", function()
		expect(QuestSpawnRules.level.normal.min >= 1).toBe(true)
		expect(QuestSpawns.finalLevel(10 + QuestSpawnRules.level.elite.min, "elite") >= 12).toBe(true)
	end)

	it("gives every quest population of the story and the side quests targets of at least the quest's level", function()
		for _, list in { Quests.Main.list :: { any }, Quests.Side.list :: { any } } do
			for _, quest in list do
				for i, objective in quest.objectives do
					if QuestSpawns.liveKey(objective) then
						local role: QuestSpawns.Role = if objective.variant == "elite"
								or objective.variant == "elite2"
							then "elite"
							else "normal"
						local level, variant = QuestSpawns.levelFor(quest.level, role, 0)
						local ok = QuestSpawns.finalLevel(level, variant) > quest.level
						expect(`{quest.id}#{i} {ok}`).toBe(`{quest.id}#{i} true`)
					end
				end
			end
		end
	end)
end)

-- 2026-12-24: the foe's own place of an area whose landmark has no room for a fight (tools/quest_room.luau).
describe("QuestSpawns.point of an area", function()
	it("is the area's `foe` before its landmark, inside the area and off its monster camp's plaza", function()
		local count = 0
		for mapId, data in Areas.byMap do
			for _, area in data.areas do
				local foe = area.foe
				if not foe then
					continue
				end
				count += 1
				local objective: any = { type = "miniboss", n = 1, monster = area.kinds[1], area = area.id }
				local point = assert(QuestSpawns.point(objective), area.id)
				expect({ point.map, point.x, point.z }).toEqual({ mapId, foe.x, foe.z })
				local r = area.rect
				expect(foe.x > r[1] and foe.x < r[3] and foe.z > r[2] and foe.z < r[4]).toBe(true)
				local camp = WorldModels.camp(area.id)
				for _, q in if camp then camp.plazas else {} do
					expect((foe.x - q[1]) ^ 2 + (foe.z - q[2]) ^ 2 > q[3] * q[3]).toBe(true)
				end
			end
		end
		expect(count >= 3).toBe(true)
	end)
end)

describe("QuestSpawns population and waves", function()
	it("wants 1.5 x N living targets (N capped), more with more players, at most the rule's max", function()
		expect(QuestSpawns.desiredLive(12, 1)).toBe(12) -- ceil(1.5 x min(12, 8))
		expect(QuestSpawns.desiredLive(4, 1)).toBe(6)
		expect(QuestSpawns.desiredLive(1, 1)).toBe(3) -- the floor
		expect(QuestSpawns.desiredLive(4, 3)).toBe(12)
		expect(QuestSpawns.desiredLive(12, 6)).toBe(18)
		expect(QuestSpawns.desiredLive(0, 3)).toBe(0)
	end)

	it("sizes a defence wave 6 + 3 per other player, at most 18", function()
		expect(QuestSpawns.waveSize(1)).toBe(6)
		expect(QuestSpawns.waveSize(2)).toBe(9)
		expect(QuestSpawns.waveSize(5)).toBe(18)
		expect(QuestSpawns.waveSize(9)).toBe(18)
	end)

	it("keys only kill / collect objectives of a named area", function()
		expect(QuestSpawns.liveKey({ type = "kill", n = 5, monster = "wolf", area = "meadows_fields" } :: any)).toBe(
			if Areas.areaById("meadows_fields") then "meadows_fields/wolf/*" else nil
		)
		expect(QuestSpawns.liveKey({ type = "kill", n = 5, monster = "wolf" } :: any)).toBeNil()
		expect(QuestSpawns.liveKey({ type = "reach", n = 1, area = "meadows_fields" } :: any)).toBeNil()
	end)

	it("counts a living monster for an objective by the quest rules (kind, area, variant)", function()
		local objective: any = { type = "collect", n = 3, monster = "wolf", area = "a", chance = 0.2 }
		expect(QuestSpawns.liveMatches(objective, "wolf", "normal", "a")).toBe(true)
		expect(QuestSpawns.liveMatches(objective, "wolf", "normal", "b")).toBe(false)
		expect(QuestSpawns.liveMatches(objective, "boar", "normal", "a")).toBe(false)
		local elite: any = { type = "kill", n = 3, monster = "wolf", variant = "elite" }
		expect(QuestSpawns.liveMatches(elite, "wolf", "normal", nil)).toBe(false)
		expect(QuestSpawns.liveMatches(elite, "wolf", "elite", nil)).toBe(true)
	end)
end)

describe("QuestSpawns kill credit by share", function()
	it("credits everyone with at least 10% of the damage, the most first", function()
		local credit = QuestSpawns.questCredit({ a = 50, b = 45, c = 5 })
		expect(#credit).toBe(2)
		expect(credit[1]).toBe("a")
		expect(credit[2]).toBe("b")
		expect(#QuestSpawns.questCredit({ a = 90, b = 10 })).toBe(2) -- exactly 10% counts
		expect(#QuestSpawns.questCredit({ a = 0 })).toBe(0)
		expect(#QuestSpawns.questCredit({})).toBe(0)
	end)
end)

describe("Encounter objectives: progress rules", function()
	it("counts the steps of its own type only", function()
		local leader: any = { type = "packLeader", n = 1, monster = "wolf" }
		expect(QuestLogic.amount(leader, "encounter", { step = "leader" }, 0)).toBe(1)
		expect(QuestLogic.amount(leader, "encounter", { step = "boss" }, 0)).toBe(0)
		expect(QuestLogic.amount(leader, "kill", { monsterId = "wolf" }, 0)).toBe(0)
		local boss: any = { type = "miniboss", n = 1, monster = "wolf" }
		expect(QuestLogic.amount(boss, "encounter", { step = "boss" }, 0)).toBe(1)
		local defend: any = { type = "defend", n = 3, monster = "wolf" }
		expect(QuestLogic.amount(defend, "encounter", { step = "wave" }, 0)).toBe(1)
		expect(QuestLogic.amount(defend, "encounter", { step = "fail" }, 0)).toBe(0)
	end)

	it("reads a trail in its order, then counts the quarry", function()
		local trail: any = { type = "track", n = 4, monster = "wolf", anchors = { "t1", "t2", "t3" } }
		expect(QuestLogic.amount(trail, "use", { anchor = "t2", used = {} }, 0)).toBe(0)
		expect(QuestLogic.amount(trail, "use", { anchor = "t1", used = {} }, 0)).toBe(1)
		expect(QuestLogic.amount(trail, "use", { anchor = "t2", used = { "t1" } }, 0)).toBe(1)
		expect(QuestLogic.amount(trail, "encounter", { step = "quarry", used = { "t1", "t2" } }, 0)).toBe(0)
		expect(QuestLogic.amount(trail, "encounter", { step = "quarry", used = { "t1", "t2", "t3" } }, 0)).toBe(1)
		expect(SideQuests.anchorsOpen(trail, { "t1" })[1]).toBe("t2")
		expect(#SideQuests.anchorsOpen(trail, { "t1" })).toBe(1)
	end)

	it("counts a mechanic's object only when its guardian falls", function()
		local mech: any = { type = "mechanic", n = 2, monster = "wolf", anchors = { "m1", "m2" } }
		expect(QuestLogic.amount(mech, "use", { anchor = "m1", used = {} }, 0)).toBe(0)
		expect(QuestLogic.amount(mech, "encounter", { step = "guardian", anchor = "m1", used = {} }, 0)).toBe(1)
		expect(QuestLogic.amount(mech, "encounter", { step = "guardian", anchor = "m1", used = { "m1" } }, 0)).toBe(0)
		expect(#SideQuests.anchorsOpen(mech, { "m1" })).toBe(1)
	end)

	it("advances only the named quest and objective; a failed defence goes back to 0", function()
		local quest: any = {
			id = "q",
			turnIn = "npc",
			objectives = {
				{ type = "kill", n = 2, monster = "wolf" },
				{ type = "defend", n = 3, monster = "wolf" },
				{ type = "mechanic", n = 2, monster = "wolf", anchors = { "m1", "m2" } },
			},
		}
		local rng = Rng.new(1)
		local entry = { progress = { 0, 0, 0 }, used = {} }
		expect(#SideQuests.advance(entry, quest, "encounter", { quest = "other", index = 2, step = "wave" }, rng)).toBe(
			0
		)
		expect(SideQuests.advance(entry, quest, "encounter", { quest = "q", index = 2, step = "wave" }, rng)[1]).toBe(2)
		SideQuests.advance(entry, quest, "encounter", { quest = "q", index = 2, step = "wave" }, rng)
		expect(entry.progress[2]).toBe(2)
		expect(SideQuests.advance(entry, quest, "encounter", { quest = "q", index = 2, step = "fail" }, rng)[1]).toBe(2)
		expect(entry.progress[2]).toBe(0)
		-- a failure without progress changes nothing; another objective's step never counts here
		expect(#SideQuests.advance(entry, quest, "encounter", { quest = "q", index = 2, step = "fail" }, rng)).toBe(0)
		expect(#SideQuests.advance(entry, quest, "encounter", { quest = "q", index = 1, step = "wave" }, rng)).toBe(0)
		SideQuests.advance(entry, quest, "encounter", { quest = "q", index = 3, step = "guardian", anchor = "m2" }, rng)
		expect(entry.progress[3]).toBe(1)
		expect(entry.used[1]).toBe("m2")
	end)
end)

describe("Encounter objectives: data and texts", function()
	local synthetic: { any } = {
		{ type = "packLeader", n = 1, monster = "frostGiant", area = "frostpeak_tundra", name = "quest.foe.oldDrover" },
		{ type = "miniboss", n = 1, monster = "frostGiant", anchor = ANCHORS[1] },
		{ type = "defend", n = 3, monster = "frozenKnight", map = "frostpeak", x = 628, z = 570, place = "place.keep" },
		{ type = "track", n = 4, monster = "frostGiant", anchors = ANCHORS },
		{ type = "mechanic", n = 3, monster = "frostGiant", anchors = ANCHORS, action = "quest.use.default" },
	}

	it("validates well-formed objectives of every type and rejects broken ones", function()
		for _, objective in synthetic do
			expect(`{objective.type}: {QuestSpawns.validate(objective)}`).toBe(`{objective.type}: `)
		end
		expect(QuestSpawns.validate({ type = "track", n = 3, monster = "frostGiant", anchors = ANCHORS } :: any) ~= "").toBe(
			true
		)
		expect(
			QuestSpawns.validate({ type = "packLeader", n = 1, monster = "nobody", area = "frostpeak_tundra" } :: any)
				~= ""
		).toBe(true)
		expect(QuestSpawns.validate({ type = "miniboss", n = 1, monster = "frostGiant" } :: any) ~= "").toBe(true)
	end)

	it("labels every type in both languages without placeholders left", function()
		for _, objective in synthetic do
			for have = 0, objective.n do
				for _, lang in { "pl", "en" } do
					local text = QuestSpawns.label(objective, have, function(key, args)
						expect(`{key} {Locale.has(key, lang)}`).toBe(`{key} true`)
						return Locale.T(key, args, lang)
					end) or ""
					expect(text ~= "" and string.find(text, "{", 1, true) == nil).toBe(true)
				end
			end
		end
		expect(QuestSpawns.label({ type = "kill", n = 1 } :: any, 0, lookupPl)).toBeNil()
		expect(hasText("quest.obj.live")).toBe(true)
		for _, key in { "quest.defend.wave", "quest.defend.cleared", "quest.defend.won", "quest.defend.failed" } do
			expect(hasText(key)).toBe(true)
		end
		expect(hasText("quest.mechanic.woke")).toBe(true)
	end)

	it("shows a trail's traces first, then its quarry, and the defence's next wave", function()
		local trail = synthetic[4]
		expect(string.find(QuestSpawns.label(trail, 1, lookupPl) or "", "1/3", 1, true) ~= nil).toBe(true)
		expect(QuestSpawns.stage(trail, {})).toBe("trail")
		expect(QuestSpawns.stage(trail, ANCHORS)).toBe("quarry")
		local defend = synthetic[3]
		expect(string.find(QuestSpawns.label(defend, 1, lookupPl) or "", "2/3", 1, true) ~= nil).toBe(true)
	end)

	it("triggers a pack of a whole area anywhere in it, a point within its radius", function()
		local area = Areas.areaById("frostpeak_tundra")
		local pack = synthetic[1]
		if area then
			local r = area.rect
			expect(QuestSpawns.inTrigger(pack, "frostpeak", r[1] + 5, r[2] + 5)).toBe(true)
			expect(QuestSpawns.inTrigger(pack, "frostpeak", r[1] - 50, r[2] - 50)).toBe(false)
			expect(QuestSpawns.inTrigger(pack, "meadows", r[1] + 5, r[2] + 5)).toBe(false)
		end
		local defend = synthetic[3]
		expect(QuestSpawns.inTrigger(defend, "frostpeak", 640, 575)).toBe(true)
		expect(QuestSpawns.inTrigger(defend, "frostpeak", 700, 575)).toBe(false)
	end)

	it("keeps every encounter objective of the story and the side quests valid, named in both languages", function()
		local count = 0
		for _, list in { Quests.Main.list :: { any }, Quests.Side.list :: { any } } do
			for _, quest in list do
				for i, objective in quest.objectives do
					if QuestSpawns.isEncounter(objective) then
						count += 1
						expect(`{quest.id}#{i} {QuestSpawns.validate(objective)}`).toBe(`{quest.id}#{i} `)
						if objective.name then
							expect(`{objective.name} {hasText(objective.name)}`).toBe(`{objective.name} true`)
						end
						if objective.place then
							expect(`{objective.place} {hasText(objective.place)}`).toBe(`{objective.place} true`)
						end
					end
				end
			end
		end
		-- the two demonstrations (iceWatch defends the keep, side_fp_stampede's old drover)
		expect(count >= 2).toBe(true)
		local iceWatch = Quests.Main.get("iceWatch")
		expect(iceWatch and iceWatch.objectives[2].type).toBe("defend")
		local stampede = Quests.Side.byId.side_fp_stampede
		expect(stampede and stampede.objectives[2].type).toBe("packLeader")
	end)
end)
