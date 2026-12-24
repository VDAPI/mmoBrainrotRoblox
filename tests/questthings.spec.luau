--!strict
-- What stands at a quest anchor before its use (Logic/QuestThings, owner 2026-12-23: the frosted wolf nobody could see).

local Areas = require("../src/shared/Data/Areas")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local Quests = require("../src/shared/Data/Quests")
local QuestThings = require("../src/shared/Logic/QuestThings")
local SideQuests = require("../src/shared/Logic/SideQuests")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function kindAt(quests: any, id: string): string?
	return QuestThings.kindAt(quests, id, SideQuests.usableAnchors(quests)[id], SideQuests.doneAnchors(quests)[id])
end

local function story(id: string, progress: { number }, used: { string }): any
	return { main = { id = id, progress = progress, used = used }, side = { active = {}, done = {} } }
end

describe("QuestThings", function()
	it("shows the frosted wolf before the first hunt's look, and after it", function()
		expect(kindAt(story("firstHunt", { 0, 0, 0 }, {}), "frost_carcass")).toBe("frostWolf")
		expect(kindAt(story("firstHunt", { 5, 1, 1 }, { "frost_carcass" }), "frost_carcass")).toBe("frostWolf")
	end)

	it("lays the wolf on snow, clear of the terrain grass", function()
		local anchor = assert(Areas.anchorById("frost_carcass"))
		for _, d in { { 0, 0 }, { 5, 0 }, { -5, 0 }, { 0, 5 }, { 0, -5 } } do
			expect(MeadowsTerrain.material(anchor.x + d[1], anchor.z + d[2])).toBe("Snow")
		end
		expect(table.find(MeadowsTerrain.MATERIALS, "Snow") ~= nil).toBe(true)
	end)

	it("keeps the stallion while its quest runs, bare until the harness is on it", function()
		local quests: any = { side = { active = {}, done = {} } }
		expect(kindAt(quests, "wild_stallion")).toBe(nil)
		quests.side.active.side_stable_stallion = { progress = { 0, 0 }, used = {} }
		expect(kindAt(quests, "wild_stallion")).toBe("stallion")
		quests.side.active.side_stable_stallion = { progress = { 1, 0 }, used = { "wild_stallion" } }
		expect(kindAt(quests, "wild_stallion")).toBe("stallionTacked")
		quests.side.active, quests.side.done = {}, { side_stable_stallion = true }
		expect(kindAt(quests, "wild_stallion")).toBe(nil)
	end)

	it("gives way to the done look, takes the shields down, shows the next trace only", function()
		local quests: any = { side = { active = {}, done = { side_fp_snares = true } } }
		expect(kindAt(quests, "fp_snare_1")).toBe(nil)
		quests.side.active.side_fp_snareThief = { progress = { 1 }, used = { "fp_snare_1" } }
		expect(kindAt(quests, "fp_snare_1")).toBe(nil)
		expect(kindAt(quests, "fp_snare_2")).toBe("footprints")
		expect(kindAt(quests, "fp_snare_3")).toBe(nil)
		local banner = story("vaelBanner", { 1 }, { "fp_watch_shield_1" })
		expect(kindAt(banner, "fp_watch_shield_1")).toBe("shieldDown")
		expect(kindAt(banner, "fp_watch_shield_2")).toBe("shieldHung")
	end)

	it("names real anchors, and every trace a track objective asks to read", function()
		for id in QuestThings.THINGS do
			expect(`{id} {Areas.anchorById(id) ~= nil}`).toBe(`{id} true`)
		end
		for _, list in { Quests.Main.list, Quests.Side.list } :: { any } do
			for _, quest in list do
				for _, objective in quest.objectives do
					if objective.type == "track" then
						expect(`{quest.id} {QuestThings.TRACES[objective.action] ~= nil}`).toBe(`{quest.id} true`)
					end
				end
			end
		end
	end)
end)
