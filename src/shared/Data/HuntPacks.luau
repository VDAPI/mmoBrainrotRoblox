--!strict
-- Moving packs and patrols of the hunting grounds (docs/zespol/swiat/PLAN.md §10-§11; open world only: the server
-- adds them on a map of the open world, Data/WorldLayout, MonsterService). Owner: "every hunting ground is the home of
-- its monsters; 2-4 groups of 4-8 that move together, ~1.5-2x the monsters of today". On top of a ground's groups
-- (the generated ones and their AreaSpawns.EXTRA_GROUPS copies, which keep guarding their places) it gets `packs`
-- groups of `size` members that walk a loop of `points` waypoints `radius` studs round their spawn place (Logic/
-- PackMove), resting `pause` seconds at each; a pack fights together like every group (hit one, the pack comes).
-- Balance numbers (tools/balance_reasons.luau). Keys: Data/Areas area ids of any region (one table per region below).
-- 2026-12-25: the Duskwood's grounds grew (Data/Areas/duskwood), their packs with them: the same monsters a stud.
-- 2026-12-25: one or two packs more on the grounds where three players found under half of the monsters alive
-- (tools/spawn_sim.luau).

export type Pack = {
	packs: number, -- moving groups added to the ground
	size: { min: number, max: number }, -- members of each (rolled every spawn)
	radius: number, -- studs from the spawn place to the loop's waypoints (under Combat.leashMax + 60 - spacing)
	points: number, -- waypoints of the loop
	pause: number, -- seconds at each waypoint
}

-- exp-bor (2026-12-17): the Duskwood, ~227 monsters live today (generated groups + extra copies) -> ~363 (x1.6)
local DUSKWOOD: { [string]: Pack } = {
	-- werewolf packs roam the thicket's humps and terraces
	duskwood_werethicket = { packs = 6, size = { min = 5, max = 7 }, radius = 60, points = 4, pause = 6 },
	-- a sow and her grown cubs (2026-12-25: 4 packs of 5-8 for 3 of 4-6, the ground is three times as large on Stary Bór)
	duskwood_bearhollow = { packs = 4, size = { min = 5, max = 8 }, radius = 45, points = 3, pause = 9 },
	-- wraith processions round the broken walls
	duskwood_ruins = { packs = 4, size = { min = 4, max = 6 }, radius = 55, points = 5, pause = 5 },
	-- ghoul swarms over the hollow's rim
	duskwood_heart = { packs = 2, size = { min = 6, max = 8 }, radius = 55, points = 4, pause = 6 },
	-- 2026-12-29: werewolves by the road from the city, on the west half the Heart had
	duskwood_thicketedge = { packs = 3, size = { min = 5, max = 7 }, radius = 55, points = 4, pause = 6 },
	-- cult patrols between the altars and banners, the village and the crossroads (2026-12-25: their patrols too)
	duskwood_cultvillage = { packs = 6, size = { min = 5, max = 8 }, radius = 65, points = 4, pause = 8 },
	-- troll bands wading between the stilt huts
	duskwood_swamp = { packs = 6, size = { min = 5, max = 8 }, radius = 50, points = 4, pause = 10 },
	-- covens of witches with their troll (better drops: small)
	duskwood_witchmarsh = { packs = 5, size = { min = 4, max = 4 }, radius = 45, points = 3, pause = 8 },
	-- bat swarms sweeping the plateau
	duskwood_bloodcliffs = { packs = 4, size = { min = 6, max = 8 }, radius = 55, points = 4, pause = 4 },
}

-- 2026-12-23: the coast's two small grounds (few groups fit their generated points) with the minute's respawn
local COAST: { [string]: Pack } = {
	-- the cove's flocks along the sand
	coast_crabcove = { packs = 4, size = { min = 4, max = 6 }, radius = 40, points = 3, pause = 7 },
	-- smugglers walking the beach from their wreck (better drops: smaller bands)
	coast_wreck = { packs = 4, size = { min = 4, max = 5 }, radius = 40, points = 3, pause = 8 },
}

-- 2026-12-25: the Wastes' grounds on their land (Data/Lands/emberlands), out of the reach of the square's own homes and
-- patrols (Logic/AshenPatrol)
local ASHEN: { [string]: Pack } = {
	-- wyvern flocks and basilisks over the upland and through the canyon
	ashen_ashroad = { packs = 5, size = { min = 4, max = 6 }, radius = 50, points = 4, pause = 8 },
	-- processions of the dead between the buried colonnades
	ashen_tombs = { packs = 6, size = { min = 5, max = 8 }, radius = 55, points = 4, pause = 8 },
}

local byArea: { [string]: Pack } = {}
for _, region in { DUSKWOOD, COAST, ASHEN } do
	for id, pack in region do
		byArea[id] = table.freeze(pack)
	end
end

return table.freeze({
	byArea = table.freeze(byArea),
	-- the pack of an area id, nil when it has none
	get = function(areaId: string?): Pack?
		return if areaId then byArea[areaId] else nil
	end,
})
