--!strict
-- Q-otwarty-swiat (2026-12-16, docs/zespol/questy/R01/otwarty-swiat.md, docs/zespol/swiat/PLAN.md): the named places
-- of the quests. A quest step writes `at = "<id>"` (Data/Quests/Main and Side through reachAt / Talk.hintAt /
-- Talk.escortAt / encounter `at` / Talk.follow `fromAt`) instead of copying the x/z of a site by hand, so when the
-- open-world thread rebuilds a land the points move with its sites, NPC spots and caves, or are fixed here once.
-- Logic/QuestPlace resolves an id; tools/quest_places.luau lists every quest point still on bare x/z.
--
-- A place is one point on a map (map-relative studs, like Data/Areas): a base plus a world-axis offset `dx` / `dz`
--   site   = a building / landmark of Data/Areas/<map>.sites
--   spot   = an NPC spot of Data/Areas/<map>.npcSpots (`town`: a city NPC spot of Data/Town)
--   anchor = a quest anchor (Data/Areas questAnchors)
--   cave   = the mouth of a cave entrance on the region map (Data/Areas/<map>.caves, by cave id)
-- or bare `x` / `z` (no base close enough: open ground, a road, a camp that is not a site yet). `path` = a route of an
-- escort (its `via` waypoints, start to goal; replaced by the road graph once the world has roads, PLAN §5).
-- `radius` = the default radius of a reach objective there. Ids: "<map>.<name>", routes "<map>.route.<name>".

export type Place = {
	map: string,
	site: string?,
	spot: string?,
	town: string?,
	anchor: string?,
	cave: string?,
	dx: number?,
	dz: number?,
	x: number?,
	z: number?,
	radius: number?,
	path: { { x: number, z: number } }?,
}

local PLACES: { [string]: Place } = {
	-- City -------------------------------------------------------------------------------------------------------
	-- R06 (plan B): before the Cathedral of Dawn's steps (Data/Town/models "swiatynia", its arrive point)
	["city.temple"] = { map = "city", x = -128, z = 46 },
	["city.stable"] = { map = "city", town = "stablemaster" },
	-- Q-pierwsza-godzina: where Mira steps in on the plaza after the raid, by the captain (portal)
	["city.miraPlaza"] = { map = "city", town = "captain", dx = 14, dz = 0 }, -- R06: was dx 12, dz 6
	-- R06 (plan B): the guardhouse by the Merchants' Gate -> Ulica Kupiecka west -> the market square -> over the
	-- Merchants' Bridge onto the Isle -> over the Royal Bridge up the High Bank -> the Cathedral Square (the waypoints on
	-- the banks; the companion walks the bridges' decks between them)
	["city.route.guardhouseToTemple"] = {
		map = "city",
		path = {
			{ x = 420, z = 57 },
			{ x = 340, z = 57 },
			{ x = 262, z = 60 },
			{ x = 220, z = 66 }, -- 2026-12-25: round the Founder's Monument, on the ring of its roundabout
			{ x = 206, z = 80 },
			{ x = 186, z = 80 },
			{ x = 172, z = 66 },
			{ x = 112, z = 62 },
			{ x = 60, z = 56 },
			{ x = 20, z = 56 },
			{ x = -10, z = 56 },
			{ x = -80, z = 56 },
			{ x = -110, z = 52 },
		},
	},

	-- Whispering Meadows ---------------------------------------------------------------------------------------
	["meadows.towerRuins"] = { map = "meadows", site = "ruins" },
	["meadows.stonecircle"] = { map = "meadows", site = "stonecircle" },
	["meadows.burrowMouth"] = { map = "meadows", cave = "meadows_burrow", dz = 26 }, -- before the warren's mouth
	["meadows.toadmire"] = { map = "meadows", x = -630, z = 430 }, -- the middle of the Toadmire
	-- before the way in to the Toads' Mire, on its dry causeway (Data/WorldModels toad_mire: the toads' home, their
	-- king's hall)
	["meadows.toadHall"] = { map = "meadows", site = "toadHall", dx = -80 },
	-- from Mira's place by the gate past the wayside shrine and over the hills' south slope
	-- Q-zasadzki: the merchants' wagon (banditRoad): from the map stone of Zbójecki Kanion south along the trade road
	-- (Data/Lands/banditlands road 1), past the settlement's road and the bandits' camp (via 5, the ambush), to where the
	-- trakt leaves the canyon (2026-12-25; before: the merchant road)
	["meadows.mapStoneRoad"] = { map = "meadows", x = 222, z = 1068 },
	["meadows.canyonRoad"] = { map = "meadows", x = -26, z = 1814 },
	["meadows.route.mapStoneToCanyon"] = {
		map = "meadows",
		path = {
			{ x = 212, z = 1104 },
			{ x = 164, z = 1204 },
			{ x = 112, z = 1304 },
			{ x = 72, z = 1414 },
			{ x = 46, z = 1524 }, -- the road to the bandits' gate
			{ x = 36, z = 1634 },
			{ x = 24, z = 1724 },
		},
	},
	["meadows.route.shrineToRuins"] = {
		map = "meadows",
		path = { { x = -560, z = -120 }, { x = -420, z = -250 }, { x = -280, z = -330 } },
	},

	-- Duskwood ---------------------------------------------------------------------------------------------------
	["duskwood.scoutPost"] = { map = "duskwood", x = -682, z = -28 }, -- by the land's scout (future outpost)
	["duskwood.moonGlade"] = { map = "duskwood", site = "moonstone" },
	["duskwood.lostCamp"] = { map = "duskwood", site = "lostCamp", dx = 12, dz = -12 },
	["duskwood.manor"] = { map = "duskwood", site = "manor" },
	["duskwood.chapel"] = { map = "duskwood", site = "chapel" },
	["duskwood.elderTree"] = { map = "duskwood", anchor = "elder_tree" },
	["duskwood.wayShrine"] = { map = "duskwood", site = "wayShrine" },
	["duskwood.stiltVillage"] = { map = "duskwood", spot = "ragna" },
	["duskwood.cryptGate"] = { map = "duskwood", site = "cryptGate", dx = -26 }, -- the courtyard before the gate
	["duskwood.boneTree"] = { map = "duskwood", site = "boneTree", dz = -14 },
	["duskwood.cultCages"] = { map = "duskwood", site = "cultVillage", dx = -47.5, dz = -38.9 }, -- the model's west yard
	-- 2026-12-24: on the village's yard (the site itself lies between the huts' walls)
	["duskwood.trollVillage"] = { map = "duskwood", site = "trollVillage", dx = 10, dz = -13 },
	["duskwood.witchHut"] = { map = "duskwood", site = "witchHut" },
	["duskwood.batRoost"] = { map = "duskwood", site = "batRoost" },
	-- the Dusk Gate -> the road west into Stary Bór -> past the woodcutters' hamlet to the head of Niedźwiedzi Jar (the
	-- land's points: Data/Lands/oldwood roads 1 and 4, x - 1688, z - 100)
	["duskwood.route.gateToLostCamp"] = {
		map = "duskwood",
		path = {
			{ x = -660, z = 8 },
			{ x = -790, z = 0 },
			{ x = -976, z = 0 },
			{ x = -1128, z = 6 },
			{ x = -1140, z = 90 },
			{ x = -1188, z = 162 },
			{ x = -1258, z = 218 },
			{ x = -1338, z = 226 },
		},
	},
	["duskwood.route.thicketToBoneTree"] = {
		map = "duskwood",
		path = { { x = -600, z = 70 }, { x = -572, z = 140 } },
	},

	-- Ashen Wastes -----------------------------------------------------------------------------------------------
	["ashen.scoutPost"] = { map = "ashen", x = -684, z = -26 },
	["ashen.kesraCamp"] = { map = "ashen", spot = "runesmith", dx = 14, dz = 12 },
	-- R09: in the Dead Oasis's open south field, between its well and the caravan trail (Data/WorldModels dead_oasis)
	["ashen.caravanRemains"] = { map = "ashen", anchor = "ash_well_3", dx = 5, dz = -34 },
	["ashen.orcCages"] = { map = "ashen", anchor = "orc_cage" },
	["ashen.kasparThreshold"] = { map = "ashen", spot = "hermit" },
	["ashen.mithrilVein"] = { map = "ashen", x = 31, z = 169 },
	["ashen.strandedBoat"] = { map = "ashen", anchor = "ash_stranded_boat", dx = 10, dz = -12 },
	["ashen.mineMouth"] = { map = "ashen", site = "mineMouth", dz = 26 }, -- before the mine's mouth
	-- 2026-12-24: at the foot of his dune, on the side Ezra comes from (the site itself: the dune's top, 18 studs up)
	["ashen.buriedKing"] = { map = "ashen", site = "buriedKing", dx = -22, dz = -26 },
	["ashen.kingsAvenue"] = { map = "ashen", site = "kingsAvenue" },
	["ashen.route.ribcageToOasis"] = {
		map = "ashen",
		path = {
			{ x = -520, z = 0 },
			{ x = -526, z = 200 },
			{ x = -520, z = 380 },
			{ x = -548, z = 480 },
			{ x = -500, z = 560 },
		},
	},
	["ashen.route.wellsToBoat"] = { map = "ashen", path = { { x = -600, z = 570 } } },
	["ashen.route.tombwardenToKing"] = {
		map = "ashen",
		path = {
			{ x = 560, z = 10 },
			{ x = 420, z = -6 },
			{ x = 290, z = 50 },
			{ x = 360, z = 215 },
			{ x = 420, z = 360 },
			{ x = 490, z = 460 },
		},
	},
	-- inside the Ashen cave (a cave map: CavePlan scales the point)
	["ashen_cave.forge"] = { map = "ashen_cave", x = -238, z = 6 },

	-- Frost Peaks ------------------------------------------------------------------------------------------------
	["frostpeak.scoutPost"] = { map = "frostpeak", x = -684, z = -46 },
	["frostpeak.trapperCamp"] = { map = "frostpeak", site = "trapperCamp" },
	["frostpeak.harpyRocks"] = { map = "frostpeak", anchor = "climbers_camp" }, -- on Szronowa Dzicz (Data/Lands/rimewilds)
	["frostpeak.tundraStone"] = { map = "frostpeak", x = 277, z = -336 }, -- the tundra's map stone
	["frostpeak.giantsBreach"] = { map = "frostpeak", site = "holdGate", dx = -2, dz = 55 },
	["frostpeak.lakeGarden"] = { map = "frostpeak", anchor = "crystal_garden" },
	["frostpeak.keep"] = { map = "frostpeak", spot = "halgrim" }, -- before the keep (R05: the Ice Watch model's)
	-- 2026-12-24: the south half of the same courtyard, wide enough for the waves (by Halgrim, under the keep's wall: 10)
	["frostpeak.keepYard"] = { map = "frostpeak", spot = "halgrim", dx = 2, dz = 37 },
	["frostpeak.pilgrimCamp"] = { map = "frostpeak", site = "dragonStairs", dx = -14, dz = 50 },
	["frostpeak.dragonStairs"] = { map = "frostpeak", site = "dragonStairs" },
	["frostpeak.wyrmspire"] = { map = "frostpeak", x = 652, z = -425 }, -- by the obelisk
	["frostpeak.glacierCave"] = { map = "frostpeak", site = "glacierMouth", dx = -22 },
	["frostpeak.wyrmBones"] = { map = "frostpeak", site = "wyrmBones" },
	["frostpeak.wyrmBonesEdge"] = { map = "frostpeak", site = "wyrmBones", dx = -28, dz = -6 },
	["frostpeak.sigrunTrail"] = { map = "frostpeak", x = 300, z = -556 },
	["frostpeak.summit"] = { map = "frostpeak", site = "summitRite" },
	-- 2026-12-24: the open snow before the circle's way in: Ilvar's fight (between the altar and the stones: a circle of 3)
	["frostpeak.riteField"] = { map = "frostpeak", site = "summitRite", dx = -2, dz = 26 },
	["frostpeak.howlRock"] = { map = "frostpeak", site = "howlRock", dz = 18 }, -- before the rock, not in it
	["frostpeak.leopardLedge"] = { map = "frostpeak", site = "leopardLedge", dx = 4, dz = 10 },
	["frostpeak.avalanche"] = { map = "frostpeak", site = "avalanche" },
	["frostpeak.grottoMouth"] = { map = "frostpeak", cave = "frostpeak_grotto", dz = 22 }, -- 22 studs before the mouth
	["frostpeak.thrones"] = { map = "frostpeak", site = "thrones" },
	["frostpeak.frozenBoat"] = { map = "frostpeak", site = "frozenBoat" },
	["frostpeak.boatLanding"] = { map = "frostpeak", site = "frozenBoat", dx = -4, dz = -16 },
	["frostpeak.holdMouth"] = { map = "frostpeak", cave = "frostpeak_hold", dz = 22 },
	["frostpeak.scholar"] = { map = "frostpeak", spot = "scholar" },
	["frostpeak.wyrmBurrows"] = { map = "frostpeak", site = "wyrmBurrows" },
	["frostpeak.route.tundraToBreach"] = {
		map = "frostpeak",
		path = { { x = 283, z = -430 }, { x = 291, z = -560 }, { x = 295, z = -640 } },
	},
	["frostpeak.route.trailToBones"] = {
		map = "frostpeak",
		path = { { x = 360, z = -549 }, { x = 420, z = -540 }, { x = 490, z = -530 } },
	},
	["frostpeak.route.campToLedge"] = {
		map = "frostpeak",
		path = { { x = -556, z = -204 }, { x = -568, z = -240 }, { x = -578, z = -268 } },
	},
	["frostpeak.route.shoreToBoat"] = {
		map = "frostpeak",
		path = { { x = 190, z = 432 }, { x = 238, z = 472 }, { x = 226, z = 512 } },
	},
}

return table.freeze(PLACES)
