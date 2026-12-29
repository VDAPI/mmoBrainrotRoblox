--!strict
-- The Whispering Meadows' hunting grounds as their monsters' homes (docs/zespol/swiat/PLAN.md §10, §11; owner
-- 2026-12-15, 2026-12-16): the group rules of every ground in the open world (Data/WorldLayout; off = the live game
-- keeps Logic/AreaSpawns' groups, sizes 1-4 and AreaSpawns.EXTRA_GROUPS). Read by Logic/GroundSpawns (the spawners),
-- the Meadows set dressing (Logic/MeadowsGen/Grounds) and MonsterService (packs walking, ambushes).
--
-- Per ground: `groups` = every group of the ground (no extra copies on top), `sizes` = the size weights of its
-- ordinary (roaming) groups, then its special groups, placed first so that Combat.packLeader's Elite leads the first:
--   camp   = { kind, sizes, at = site, dx, dz }: a group that waits by its loot at a site of Data/Areas (bandits' chief,
--            the goblins' hoard; R08: in the open plaza of the camp's model, Data/WorldModels camp.plaza,
--            tests/worldmodels.spec),
--   posts  = { camp, ... }: 2026-12-23 more groups at home beside it, each at its own spot of the same place (as `camp`),
--   packs  = { kind, sizes, count }: groups of one kind (the first member leads) walking a loop over the ground,
--   ambush = { kind, sizes, pairs, road }: pairs of groups waiting at cover on both sides of a road of Data/Areas;
--            attacking one side pulls the other.
-- §11: 2-4 groups of 4-8 per hunting spot, about 1.5-2x the monsters of today (tests/meadowsgrounds.spec checks the
-- ratio per ground from the mean sizes). Profiles keep their sense: exp grounds bigger groups, loot grounds smaller.

export type Sizes = { [number]: number }
export type Camp = { kind: string, sizes: Sizes, at: string, dx: number, dz: number }
export type Packs = { kind: string, sizes: Sizes, count: number }
export type Ambush = { kind: string, sizes: Sizes, pairs: number, road: number }
export type Ground = {
	groups: number,
	sizes: Sizes,
	camp: Camp?,
	posts: { Camp }?,
	packs: Packs?,
	ambush: Ambush?,
}

local SMALL: Sizes = { [4] = 45, [5] = 35, [6] = 20 } -- loot grounds: fewer, tougher monsters
local MID: Sizes = { [4] = 40, [5] = 35, [6] = 25 }
local BIG: Sizes = { [5] = 35, [6] = 35, [7] = 20, [8] = 10 } -- exp grounds
local PACK: Sizes = { [4] = 25, [5] = 40, [6] = 35 } -- a leader and 3-5

local GROUNDS: { [string]: Ground } = {
	meadows_rabbitfields = {
		groups = 22,
		sizes = MID,
		-- the rabbits at home on the glade before their hill (Data/WorldModels rabbit_glade: its plaza)
		camp = { kind = "rabbit", sizes = MID, at = "rabbitHill", dx = 0, dz = -45.6 },
		-- 2026-12-29 (owner: the first quest led where no rabbits are): more rabbits round the glade's gate, enough for
		-- a few new players at once, and a group by Bartosz's farm (his side_rabbits)
		posts = {
			{ kind = "rabbit", sizes = MID, at = "rabbitHill", dx = -76, dz = -74 },
			{ kind = "rabbit", sizes = MID, at = "rabbitHill", dx = 82, dz = -82 },
			{ kind = "rabbit", sizes = MID, at = "rabbitHill", dx = 32, dz = -128 },
			{ kind = "rabbit", sizes = MID, at = "farm", dx = 7, dz = 90 },
		},
		-- young wolves that broke the pasture fence, two packs (no Elite: the ground starts below packLeader.fromLevel)
		packs = { kind = "wolf", sizes = { [4] = 60, [5] = 40 }, count = 2 },
	},
	-- 2026-12-25: on Mill Vale (Data/Lands/millvale), the land west of the river
	meadows_wolfhills = {
		groups = 26,
		sizes = BIG,
		-- one of the five packs is at home, on the lair's trodden bowl (Data/WorldModels wolf_den: its plaza)
		camp = { kind = "wolf", sizes = PACK, at = "wolfTor", dx = 0, dz = -57 },
		packs = { kind = "wolf", sizes = PACK, count = 4 },
	},
	meadows_toadmire = {
		groups = 19,
		sizes = SMALL,
		-- the toads at home on their island before the Toad King's hall (Data/WorldModels toad_mire: its plaza)
		camp = { kind = "swampToad", sizes = SMALL, at = "toadHall", dx = -27.6, dz = 0 },
	},
	meadows_oldforest = {
		groups = 22,
		sizes = BIG,
		-- the sounder at home in the oakwood's gate (Data/WorldModels old_oakwood: its plaza); one sounder as before, so
		-- the ground's kinds keep their share (contracts)
		camp = { kind = "boar", sizes = { [4] = 40, [5] = 40, [6] = 20 }, at = "wallow", dx = 43.2, dz = 37.9 },
	},
	-- 2026-12-25: on Mill Vale, the land east of the river
	meadows_crowfield = {
		groups = 34,
		sizes = MID,
		-- the Crows' Field (Data/WorldModels crow_field), full of life (owner 2026-12-23): the flock on the trodden ground
		-- in its yard, boars rooting at both terraces' ends, bandits hidden behind the crag; the Elite
		-- crow in the ring under the scarecrow is the model's own (camp.elite)
		camp = { kind = "carrionCrow", sizes = { [5] = 50, [6] = 50 }, at = "crowOak", dx = 28, dz = 3 },
		posts = {
			{ kind = "boar", sizes = { [4] = 60, [5] = 40 }, at = "crowOak", dx = 68, dz = 76 },
			{ kind = "bandit", sizes = { [4] = 60, [5] = 40 }, at = "crowOak", dx = -92, dz = 47 },
			{ kind = "boar", sizes = { [4] = 100 }, at = "crowOak", dx = 80, dz = -70 },
		},
		packs = { kind = "carrionCrow", sizes = { [5] = 50, [6] = 50 }, count = 3 }, -- flocks on their rounds
	},
	meadows_banditroad = {
		groups = 22, -- 2026-12-25: on its own land, twice its old ground (13 before)
		sizes = MID,
		camp = { kind = "bandit", sizes = { [5] = 50, [6] = 50 }, at = "banditCamp", dx = -0.1, dz = 30.1 },
		-- road 1 of their land = Handlowy Trakt (Data/Lands/banditlands)
		ambush = { kind = "bandit", sizes = { [4] = 60, [5] = 40 }, pairs = 3, road = 1 },
	},
	meadows_diggings = {
		groups = 10,
		sizes = SMALL,
		-- R13: the kobolds' camp group on the old quarry model's floor (Data/WorldModels old_quarry: its plaza, Blender
		-- (1, -10), 18 studs west of the pit's middle)
		camp = { kind = "koboldMiner", sizes = SMALL, at = "quarry", dx = -18, dz = 1 },
	},
	meadows_goblincamp = {
		groups = 22,
		sizes = BIG,
		camp = { kind = "goblinScout", sizes = { [6] = 50, [7] = 50 }, at = "goblinCamp", dx = -25, dz = -31.7 },
		packs = { kind = "goblinScout", sizes = { [4] = 50, [5] = 50 }, count = 2 }, -- thieves on their round
	},
	meadows_bearridge = {
		groups = 18, -- 2026-12-29: 21 before its west edge left the canyon's road (the same number per area)
		sizes = SMALL,
		-- the brown bears at home in the bowl (Data/WorldModels bear_ravine: its plaza)
		camp = { kind = "brownBear", sizes = SMALL, at = "waterfall", dx = -38, dz = 34 },
	},
	-- 2026-12-25: the grounds on the lands round the city (Data/Lands; a rule's sites and roads are its land's)
	meadows_sheepdowns = {
		groups = 38, -- 2026-12-25: the whole west side of the city (15 on its wooded north alone)
		sizes = MID,
		-- one pack at home on the Wolf's Lookout, over the flocks
		camp = { kind = "wolf", sizes = { [4] = 60, [5] = 40 }, at = "wolfLookout", dx = 30, dz = -10 },
		packs = { kind = "wolf", sizes = { [4] = 60, [5] = 40 }, count = 4 }, -- from their den among Wilcze Głazy
	},
	meadows_foothills = {
		groups = 14,
		sizes = MID,
	},
	meadows_wetmeads = {
		groups = 32,
		sizes = MID,
		-- the toads at home in the mud among the Old Willows (Data/Lands/banditlands); the Elite's circle beside them is free
		camp = { kind = "swampToad", sizes = { [4] = 50, [5] = 50 }, at = "oldWillows", dx = -14, dz = 22 },
		packs = { kind = "boar", sizes = { [4] = 60, [5] = 40 }, count = 3 }, -- sounders on their way between the wallows
	},
}

-- How a pack walks (MonsterService): its centre moves at `speedShare` of its slowest member's walk
-- (Combat.wanderSpeedMul x moveSpeed), rests `pause` seconds on every waypoint, members `spacing` studs apart.
local PACK_WALK = table.freeze({
	speedShare = 0.8,
	pause = table.freeze({ min = 8, max = 16 }),
	spacing = 5,
	waypoints = 6, -- of a pack's loop (fewer where the ground does not allow them)
	loop = table.freeze({ min = 55, max = 110 }), -- studs from the loop's centre to its waypoints
})

-- Ambush posts: studs from the road's edge to the waiting group, the least gap along the road between two pairs, and
-- the aggro range of the waiting bandits (they watch the whole road from their cover; ordinary 12).
local AMBUSH = table.freeze({
	edge = 13,
	gap = 90,
	aggro = 26,
})

return table.freeze({
	map = "meadows",
	grounds = GROUNDS,
	PACK_WALK = PACK_WALK,
	AMBUSH = AMBUSH,
})
