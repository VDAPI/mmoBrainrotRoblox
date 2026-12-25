--!strict
-- W29: part, light and emitter budgets of every generated map (tests/perf.spec.luau, tools/perf_report.luau). Taken
-- from the W29 numbers (tools/PerfCells) plus about 10% headroom: a map session that needs more raises the number here
-- on purpose, with a line in docs/wyglad/SESJE-W.md saying why.
--   shell        server parts of the whole map (streamed to the clients)
--   cellShell    server parts in the heaviest 128-stud cell
--   cellClient   shell + detail + fine parts in the heaviest 128-stud cell
--   cellLights   PointLights in the heaviest cell
--   cellEmitters particle emitters the client adds in the heaviest cell (TownFxController)
--   lowParts     the most parts a phone holds around one spot at graphics level low, "World detail" mid
-- LIGHTS_ON: the most lights shining at once around one spot at each graphics level (W29 light budget + region
-- and cave LOD), on every map.

export type Budget = {
	shell: number,
	cellShell: number,
	cellClient: number,
	cellLights: number,
	cellEmitters: number,
	lowParts: number,
}

local PerfBudgets = {}

-- 2026-12-08: medium 40 -> 44 (the walk-in caves' torches and crystals beside the Frost Peaks' crystal lights: the 32
-- free lights of the medium level and the 12 region lights, the most the two budgets let shine at once)
PerfBudgets.LIGHTS_ON = { low = 16, medium = 44, high = 76 }

-- The Invasion camp (server/World/InvasionCamp) of one zone.
PerfBudgets.INVASION_CAMP = { parts = 95, lights = 8, emitters = 10 }

local MAPS: { [string]: Budget } = {
	["city"] = {
		-- 2026-12-16 (Studio: 9205 parts at start, over 8800): every other crop row and 103 lamps fewer (was 6500); 2026-12-24
		-- (miasto R31): one invisible solid box per boulder on the slopes and per set by a door (+170, was 5800);
		-- 2026-12-25: 6061 with the world's meadow beyond the Merchant Gate and R32-R34 together (was 6050)
		shell = 6130, -- R35: the flower shop; R37: the garden by the Cathedral, the gate's lamps
		cellShell = 300,
		cellClient = 3650,
		cellLights = 40,
		cellEmitters = 20,
		lowParts = 15100,
	},
	["ashen"] = {
		-- 2026-12-08: the walk-in caves' steps, timber frames, halls and opened facades (+50); 2026-12-17: the hunting
		-- grounds' homes of the one world (Logic/AshenGen/Grounds, built since the open world is the only version) (+120)
		shell = 1240,
		cellShell = 40,
		cellClient = 400,
		cellLights = 12,
		cellEmitters = 70,
		lowParts = 1080,
	},
	["ashen_cave"] = {
		shell = 90,
		cellShell = 12,
		cellClient = 120,
		cellLights = 14,
		cellEmitters = 22,
		lowParts = 520,
	},
	["ashen_lair"] = { shell = 10, cellShell = 10, cellClient = 80, cellLights = 10, cellEmitters = 30, lowParts = 170 },
	["ashen_mine"] = {
		shell = 20,
		cellShell = 10,
		cellClient = 180,
		cellLights = 10,
		cellEmitters = 10,
		lowParts = 630,
	},
	["dungeon_ashen"] = {
		shell = 20,
		cellShell = 10,
		cellClient = 90,
		cellLights = 20,
		cellEmitters = 50,
		lowParts = 270,
	},
	["dungeon_duskwood"] = {
		shell = 31,
		cellShell = 13,
		cellClient = 60,
		cellLights = 10,
		cellEmitters = 13,
		lowParts = 130,
	},
	["dungeon_frostpeak"] = {
		shell = 22,
		cellShell = 11,
		cellClient = 80,
		cellLights = 10,
		cellEmitters = 10,
		lowParts = 140,
	},
	["dungeon_meadows"] = {
		shell = 23,
		cellShell = 13,
		cellClient = 180,
		cellLights = 11,
		cellEmitters = 11,
		lowParts = 420,
	},
	["duskwood"] = {
		shell = 2720, -- 2026-12-08: the free edge's boulders and the trees of the ring past the old square (+105)
		cellShell = 60,
		cellClient = 770,
		cellLights = 10,
		cellEmitters = 20,
		lowParts = 4070,
	},
	["duskwood_barrow"] = {
		shell = 23,
		cellShell = 10,
		cellClient = 390,
		cellLights = 10,
		cellEmitters = 20,
		lowParts = 970,
	},
	["duskwood_cave"] = {
		shell = 50,
		cellShell = 20,
		cellClient = 530,
		cellLights = 10,
		cellEmitters = 20,
		lowParts = 1250,
	},
	["duskwood_den"] = {
		shell = 14,
		cellShell = 10,
		cellClient = 90,
		cellLights = 10,
		cellEmitters = 5,
		lowParts = 230,
	},
	["coast"] = { -- 2026-12-22: Wybrzeże Mgieł (the port a placeholder until its two Blender files are imported)
		shell = 520,
		cellShell = 30,
		cellClient = 200,
		cellLights = 6,
		cellEmitters = 5,
		lowParts = 770,
	},
	["frostpeak"] = {
		shell = 1320, -- 2026-12-17: the monsters' homes of the one world (Logic/FrostpeakGen/Homes) (+90)
		cellShell = 50,
		cellClient = 380,
		cellLights = 11,
		cellEmitters = 10,
		lowParts = 2260,
	},
	["frostpeak_cave"] = {
		shell = 20,
		cellShell = 10,
		cellClient = 60,
		cellLights = 10,
		cellEmitters = 10,
		lowParts = 230,
	},
	["frostpeak_grotto"] = {
		shell = 10,
		cellShell = 10,
		cellClient = 60,
		cellLights = 10,
		cellEmitters = 10,
		lowParts = 160,
	},
	["frostpeak_hold"] = {
		shell = 50,
		cellShell = 20,
		cellClient = 60,
		cellLights = 10,
		cellEmitters = 12,
		lowParts = 200,
	},
	["meadows"] = {
		-- 2026-12-08: the road lanterns are MeadowsGen's now (31 Blender lanterns on 3 fallback pieces each; the old
		-- Prefabs post and cube of the layout were never counted here) (+100)
		shell = 2550,
		cellShell = 100,
		cellClient = 580,
		cellLights = 10,
		cellEmitters = 10,
		lowParts = 3130,
	},
	["meadows_burrow"] = {
		shell = 50,
		cellShell = 20,
		cellClient = 60,
		cellLights = 10,
		cellEmitters = 10,
		lowParts = 240,
	},
	["meadows_cave"] = {
		shell = 60,
		cellShell = 20,
		cellClient = 60,
		cellLights = 11,
		cellEmitters = 11,
		lowParts = 290,
	},
	["meadows_hideout"] = {
		shell = 50,
		cellShell = 20,
		cellClient = 50,
		cellLights = 10,
		cellEmitters = 11,
		lowParts = 160,
	},
	["arena_pit:arena"] = {
		shell = 70,
		cellShell = 22,
		cellClient = 120,
		cellLights = 10,
		cellEmitters = 10,
		lowParts = 410,
	},
	["arena_pit:tournament"] = {
		shell = 260,
		cellShell = 50,
		cellClient = 290,
		cellLights = 20,
		cellEmitters = 20,
		lowParts = 1610,
	},
}

-- The budget of a map id of tools/PerfCells.maps().
function PerfBudgets.of(id: string): Budget
	return MAPS[id]
end

function PerfBudgets.ids(): { string }
	local list = {}
	for id in MAPS do
		table.insert(list, id)
	end
	table.sort(list)
	return list
end

return PerfBudgets
