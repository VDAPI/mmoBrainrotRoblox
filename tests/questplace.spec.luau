--!strict
-- Q-otwarty-swiat (2026-12-16): the named quest places (Data/QuestPlaces, Logic/QuestPlace) and the quest data written
-- with them (Data/Quests/Main and Side: reachAt, Talk.hintAt, Talk.escortAt, Talk.joinAt, encounter `at`).

local Areas = require("../src/shared/Data/Areas")
local Companion = require("../src/shared/Logic/Companion")
local Npcs = require("../src/shared/Data/Npcs")
local Portals = require("../src/shared/Data/Portals")
local QuestPlace = require("../src/shared/Logic/QuestPlace")
local QuestPlaces = require("../src/shared/Data/QuestPlaces")
local QuestSpawns = require("../src/shared/Logic/QuestSpawns")
local Quests = require("../src/shared/Data/Quests")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- Every place where it stood when the quests moved onto names (the x / z the data copied by hand before). A land's
-- rebuild that moves a place on purpose updates its line here in the same commit; nothing moves silently.
local BEFORE: { [string]: { any } } = {
	["ashen.buriedKing"] = { "ashen", 538, 534 }, -- 2026-12-24: the dune's foot (its top before: 560, 560)
	["ashen.caravanRemains"] = { "ashen", -478, 588 }, -- R09: in the Dead Oasis's south field (2026-12-23: enlarged, -487, 591 before)
	["ashen.kasparThreshold"] = { "ashen", 175, 634 },
	["ashen.kesraCamp"] = { "ashen", -668, -30 },
	["ashen.kingsAvenue"] = { "ashen", 220, -153 },
	["ashen.mineMouth"] = { "ashen", -560, -719 },
	["ashen.mithrilVein"] = { "ashen", 31, 169 },
	["ashen.orcCages"] = { "ashen", -350, -526 },
	["ashen.scoutPost"] = { "ashen", -684, -26 },
	["ashen.strandedBoat"] = { "ashen", -630, 630 },
	["ashen_cave.forge"] = { "ashen_cave", -238, 6 },
	-- Q-pierwsza-godzina (portal: Mira by the captain), joined at the merge; 2026-12-16 (miasto-R03): the captain on
	-- the War Table's dais (-42.8, 8.8), Mira beside it (was -28, 12)
	-- R06 (plan B, Miasto Dwóch Brzegów): the War Table on the east bank's market square (was -30.8, 14.8)
	["city.miraPlaza"] = { "city", 154, 91.6 },
	-- 2026-12-16 (miasto-R03): the stable moved to Nadrzeczna with its stablemaster (was 243, 23)
	-- R06 (plan B): the stable by the Merchants' Gate (was 260, 124); the Cathedral of Dawn's steps (was -118, -128)
	["city.stable"] = { "city", 377, 82.4 }, -- 2026-12-17: in the R07 stable model; R15: the Wagon Station (was 426.2, 96.6)
	["city.temple"] = { "city", -128, 46 },
	["duskwood.batRoost"] = { "duskwood", -1336, -430 }, -- 2026-12-25: on Stary Bór with its ground (was 616, -40)
	["duskwood.boneTree"] = { "duskwood", -540, 200 },
	["duskwood.chapel"] = { "duskwood", 4, -586 },
	["duskwood.cryptGate"] = { "duskwood", 742, 0 },
	["duskwood.cultCages"] = { "duskwood", 506.5, -601.9 }, -- 2026-12-23: the cages in the west yard of the village's model
	["duskwood.elderTree"] = { "duskwood", 150, 381 },
	["duskwood.lostCamp"] = { "duskwood", -1373, 230 }, -- 2026-12-25: on Stary Bór with its ground (was -614, 652)
	["duskwood.manor"] = { "duskwood", -130, -436 },
	["duskwood.moonGlade"] = { "duskwood", -606, -262 },
	["duskwood.scoutPost"] = { "duskwood", -682, -28 },
	["duskwood.stiltVillage"] = { "duskwood", 416, 592 },
	["duskwood.trollVillage"] = { "duskwood", 700, 634 }, -- 2026-12-24: the yard (between the huts before: 690, 647)
	["duskwood.wayShrine"] = { "duskwood", 398, -60 }, -- R12: the shrine at the misty crossroads model (Data/Areas/duskwood)
	["duskwood.witchHut"] = { "duskwood", -64, 135 },
	["frostpeak.avalanche"] = { "frostpeak", -1816, -500 }, -- 2026-12-25: on Szronowa Dzicz with its ground (was -86, -560)
	["frostpeak.boatLanding"] = { "frostpeak", 192, 550 },
	["frostpeak.dragonStairs"] = { "frostpeak", 560, 0 },
	["frostpeak.frozenBoat"] = { "frostpeak", 196, 566 },
	["frostpeak.giantsBreach"] = { "frostpeak", 298, -690 },
	["frostpeak.glacierCave"] = { "frostpeak", 723, 0 },
	["frostpeak.grottoMouth"] = { "frostpeak", -300, -723 },
	["frostpeak.harpyRocks"] = { "frostpeak", -1548, 629 }, -- 2026-12-25: the climbers' camp on Szronowa Dzicz (was -464, 606)
	["frostpeak.holdMouth"] = { "frostpeak", 300, -723 },
	["frostpeak.howlRock"] = { "frostpeak", -690, 304 }, -- 2026-12-24: before the rock (its middle before: -690, 286)
	["frostpeak.keep"] = { "frostpeak", 607, 604 }, -- R05: Halgrim in the Ice Watch model's courtyard (moved with it 2026-12-23)
	["frostpeak.keepYard"] = { "frostpeak", 609, 641 }, -- 2026-12-24: the defence of the Watch
	["frostpeak.lakeGarden"] = { "frostpeak", 306, 612 }, -- (2026-12-23: with the larger Crystal Heart: 289, 620 before)
	["frostpeak.leopardLedge"] = { "frostpeak", -582, -286 },
	["frostpeak.pilgrimCamp"] = { "frostpeak", 546, 50 },
	["frostpeak.riteField"] = { "frostpeak", 626, -548 }, -- 2026-12-24: Ilvar's fight
	["frostpeak.scholar"] = { "frostpeak", 442, 30 },
	["frostpeak.scoutPost"] = { "frostpeak", -684, -46 },
	["frostpeak.sigrunTrail"] = { "frostpeak", 300, -556 },
	["frostpeak.summit"] = { "frostpeak", 628, -574 },
	["frostpeak.thrones"] = { "frostpeak", 262, 114 },
	["frostpeak.trapperCamp"] = { "frostpeak", -548, -168 },
	["frostpeak.tundraStone"] = { "frostpeak", 277, -336 },
	["frostpeak.wyrmBones"] = { "frostpeak", 560, -522 },
	["frostpeak.wyrmBonesEdge"] = { "frostpeak", 532, -528 },
	["frostpeak.wyrmBurrows"] = { "frostpeak", 596, -700 },
	["frostpeak.wyrmspire"] = { "frostpeak", 652, -425 },
	["meadows.burrowMouth"] = { "meadows", 420, -719 },
	["meadows.stonecircle"] = { "meadows", -2428, 988 }, -- 2026-12-25: moved to Mill Vale with the Wolf Hills
	["meadows.toadHall"] = { "meadows", -410, 636 }, -- 2026-12-23: before the Toads' Mire (its model 1.15 times: -400)
	["meadows.toadmire"] = { "meadows", -630, 430 },
	-- Q-zasadzki: the merchants' wagon of banditRoad (2026-12-25: on Handlowy Trakt of Zbójecki Kanion, the Meadows'
	-- land; before: the merchant road, -40, 128 and 500, 302)
	["meadows.mapStoneRoad"] = { "meadows", 222, 1068 },
	["meadows.canyonRoad"] = { "meadows", -26, 1814 },
	["meadows.towerRuins"] = { "meadows", -150, -380 },
}

-- A fake world: one site, one spot, one anchor, one cave, one city spot.
local WORLD: QuestPlace.World = {
	site = function(map: string, name: string): (number?, number?)
		if map == "m" and name == "hut" then
			return 10, 20
		end
		return nil, nil
	end,
	spot = function(map: string, name: string): (number?, number?)
		return if map == "m" and name == "smith" then 1 else nil, if map == "m" and name == "smith" then 2 else nil
	end,
	town = function(name: string): (number?, number?)
		return if name == "guard" then 5 else nil, if name == "guard" then 6 else nil
	end,
	anchor = function(id: string): (number?, number?)
		return if id == "a1" then -3 else nil, if id == "a1" then -4 else nil
	end,
	cave = function(_map: string, cave: string): (number?, number?)
		return if cave == "c1" then 100 else nil, if cave == "c1" then 200 else nil
	end,
}

local FAKE: { [string]: QuestPlace.Place } = {
	["m.hut"] = { map = "m", site = "hut" },
	["m.yard"] = { map = "m", site = "hut", dx = -2, dz = 7 },
	["m.smith"] = { map = "m", spot = "smith", dz = 1 },
	["city.guard"] = { map = "city", town = "guard" },
	["m.anchor"] = { map = "m", anchor = "a1", dx = 1 },
	["m.mouth"] = { map = "m", cave = "c1", dz = 22 },
	["m.field"] = { map = "m", x = 7, z = 8, radius = 30 },
	["m.gone"] = { map = "m", site = "missing" },
	["m.route.road"] = { map = "m", path = { { x = 1, z = 1 }, { x = 2, z = 2 } } },
}

-- Every quest step that carries a point: objectives, hints, companions, `where`.
local function eachQuest(fn: (quest: any) -> ())
	for _, quest in Quests.Main.list do
		fn(quest)
	end
	for _, quest in Quests.npcList do
		fn(quest)
	end
end

describe("QuestPlace.resolveIn", function()
	it("puts a place on its base plus the offset", function()
		local function at(id: string): QuestPlace.Point
			return assert(QuestPlace.resolveIn(FAKE, WORLD, id))
		end
		expect(at("m.hut").x).toBe(10)
		expect(at("m.yard").x).toBe(8)
		expect(at("m.yard").z).toBe(27)
		expect(at("m.smith").z).toBe(3)
		expect(at("city.guard").map).toBe("city")
		expect(at("m.anchor").x).toBe(-2)
		expect(at("m.mouth").z).toBe(222)
		expect(at("m.field").x).toBe(7)
		expect(at("m.field").radius).toBe(30)
	end)
	it("gives nil for an unknown id, a missing base and a route", function()
		expect(QuestPlace.resolveIn(FAKE, WORLD, "m.none")).toBeNil()
		expect(QuestPlace.resolveIn(FAKE, WORLD, "m.gone")).toBeNil()
		expect(QuestPlace.resolveIn(FAKE, WORLD, "m.route.road")).toBeNil()
	end)
end)

describe("QuestPlace steps", function()
	it("reads `at` first and falls back to the step's own map / x / z", function()
		local map, x, z = QuestPlace.point({ at = "duskwood.manor", map = "meadows", x = 1, z = 2 })
		expect(map).toBe("duskwood")
		expect(x).toBe(-130)
		expect(z).toBe(-436)
		map, x, z = QuestPlace.point({ map = "meadows", x = 1, z = 2 })
		expect(map).toBe("meadows")
		expect(x).toBe(1)
		expect(z).toBe(2)
		map, x, z = QuestPlace.point({ at = "nowhere.atAll", map = "meadows", x = 1, z = 2 })
		expect(map).toBe("meadows")
		expect(x).toBe(1)
	end)
	it("reads a named route and a named join point, else the step's own", function()
		local route = assert(QuestPlace.route({ route = "ashen.route.wellsToBoat" }))
		expect(#route).toBe(1)
		expect(route[1].x).toBe(-600)
		local own = { { x = 3, z = 4 } }
		expect(QuestPlace.route({ via = own })).toBe(own)
		expect(QuestPlace.route({})).toBeNil()
		local from = assert(QuestPlace.fromOf({ fromAt = "frostpeak.scoutPost", from = { x = 0, z = 0 } }))
		expect(from.x).toBe(-684)
		expect(from.z).toBe(-46)
		expect(assert(QuestPlace.fromOf({ from = { x = 9, z = 8 } })).x).toBe(9)
	end)
	it("errors at load on a wrong id instead of a silent wrong spot", function()
		expect(pcall(QuestPlace.must, "meadows.nowhere")).toBe(false)
	end)
end)

describe("Data/QuestPlaces", function()
	it("has ids <map>.<name> on known maps, and every place resolves", function()
		for _, id in QuestPlace.ids() do
			local place = QuestPlaces[id]
			expect(string.sub(id, 1, #place.map + 1)).toBe(place.map .. ".")
			if place.path then
				expect(#place.path >= 1).toBe(true)
				expect(string.find(id, ".route.", 1, true) ~= nil).toBe(true)
			else
				expect(QuestPlace.get(id) ~= nil).toBe(true)
				local region = Areas.byMap[place.map]
				local needsRegion = place.site or place.spot or place.cave
				if needsRegion then
					expect(region ~= nil).toBe(true)
				end
			end
		end
	end)
	it("keeps every place where the quests had it before the move onto names", function()
		local count = 0
		for id, want in BEFORE do
			count += 1
			local p = QuestPlace.get(id)
			expect(p ~= nil).toBe(true)
			if p then
				expect(p.map).toBe(want[1])
				expect(p.x).toBeNear(want[2], 1e-6)
				expect(p.z).toBeNear(want[3], 1e-6)
			end
		end
		local points = 0
		for _, id in QuestPlace.ids() do
			if not QuestPlaces[id].path then
				points += 1
			end
		end
		expect(count).toBe(points)
	end)
end)

describe("Quest data on named places", function()
	it("has no quest point on bare x / z (tools/quest_places.luau)", function()
		local bare: { string } = {}
		eachQuest(function(quest)
			for i, o in quest.objectives do
				if (o.x and not o.at) or (o.via and not o.route) then
					table.insert(bare, `{quest.id}#{i}`)
				end
			end
			for _, option in (if quest.choices then quest.choices.options else {}) do
				local e = option.effect
				if e and e.kind == "hint" and not e.at then
					table.insert(bare, `{quest.id} hint {option.id}`)
				end
			end
			if quest.companion and quest.companion.from and not quest.companion.fromAt then
				table.insert(bare, `{quest.id} companion`)
			end
			if quest.where and quest.where.x and not quest.where.at then
				table.insert(bare, `{quest.id} where`)
			end
		end)
		expect(table.concat(bare, ", ")).toBe("")
	end)
	it("fills map / x / z / via from the place at load, so every reader sees the same point", function()
		local steps = 0
		eachQuest(function(quest)
			for _, o in quest.objectives do
				if o.at then
					steps += 1
					local p = QuestPlace.must(o.at)
					expect(o.map).toBe(p.map)
					expect(o.x).toBe(p.x)
					expect(o.z).toBe(p.z)
				end
				if o.route then
					local path = assert(QuestPlace.path(o.route))
					expect(#(o.via or {})).toBe(#path)
				end
				if QuestSpawns.isEncounter(o) and o.at then
					local point = assert(QuestSpawns.point(o))
					expect(point.x).toBe(QuestPlace.must(o.at).x)
				end
			end
			for _, option in (if quest.choices then quest.choices.options else {}) do
				local e = option.effect
				if e and e.kind == "hint" and e.at then
					steps += 1
					expect(e.x).toBe(QuestPlace.must(e.at).x)
				end
			end
			local def = quest.companion
			if def and def.fromAt then
				steps += 1
				expect(assert(def.from).x).toBe(QuestPlace.must(def.fromAt).x)
				if Areas.byMap[def.map] then
					expect(assert(Companion.fromOf(def)).z).toBe(QuestPlace.must(def.fromAt).z)
				end
			end
		end)
		-- 17 reach + 11 escorts + 7 encounters + 25 hints + 12 companion starts at the move onto names, + the hint of
		-- wolfAlpha and the companion start of portal (Q-pierwsza-godzina, joined at the merge)
		expect(steps >= 74).toBe(true)
	end)

	it("leads every step to a map without a point to a place (2026-12-27: `portal` showed no way)", function()
		local steps = 0
		eachQuest(function(quest: any)
			for _, o in quest.objectives do
				local _, x = QuestPlace.point(o)
				if o.type == "reach" and not x then
					steps += 1
					local entry = assert(QuestPlace.entry(o.map, quest.turnIn), quest.id)
					local cave = Areas.caves.get(o.map)
					expect(entry.map).toBe(if cave then cave.region else o.map)
				end
			end
		end)
		expect(steps > 20).toBe(true)
		local mira = assert(Npcs.get("scout_meadows"))
		local entry = assert(QuestPlace.entry("meadows", "scout_meadows"))
		expect({ entry.map, entry.x, entry.z }).toEqual({ "meadows", mira.position.x, mira.position.z })
		expect(QuestPlace.entry(nil, nil)).toBeNil()
	end)

	it("leads to a cave's portal itself (2026-12-28: the guide ended ~75 studs before it)", function()
		for _, cave in Areas.caves.list do
			local door = assert(QuestPlace.door(cave.id), cave.id)
			local portal = assert(Portals.get(`{cave.region}_{cave.id}`))
			local arch = portal.hall or portal
			expect({ door.map, door.x, door.z }).toEqual({ cave.region, arch.x, arch.z })
		end
		expect(QuestPlace.door("meadows")).toBeNil()
	end)
end)
