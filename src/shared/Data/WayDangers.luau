--!strict
-- Dangers of the mountain shortcuts (open world S5, docs/zespol/swiat/PLAN.md §12: "the shortcuts through the
-- mountains are harder: narrow, stronger groups and elites (and traps), so faster but risky"): per walked way
-- (Data/WorldWays id) the guard groups and elites that stand on its floor and the falling-rock zones along it. Open
-- world layout only (Logic/PassDangers: Data/Spawns adds the guards, RockfallService runs the rocks).
-- Positions are way positions { segment, t } (as Data/Terrain/Passes) and `off` studs right (+) / left (-) of the
-- way; balance numbers (tools/balance_reasons.luau): the levels, the group sizes, the respawns and the rocks.

export type At = { number } -- { segment index, t 0..1 }

-- A guard group: `count` members, the kinds in turn (the first leads); `elite` = one Elite of the first kind
export type Guard = { at: At, off: number, kinds: { string }, count: number, elite: boolean? }
export type Rockfall = { from: At, to: At } -- a stretch of the way under a crumbling wall

export type Way = {
	level: { number }, -- { min, max } of the guards (narrowed to each kind's own range)
	respawn: { number }, -- { min, max } seconds of a group after its last member fell
	eliteRespawn: { number }, -- likewise an elite
	guards: { Guard },
	rockfalls: { Rockfall },
}

local WayDangers = {
	-- a falling rock: a shadow on the ground `warn` seconds before it lands, then `damage` x the max HP to every
	-- player within `radius` studs of the impact; a zone with a player in it drops one every `every` seconds
	rockfall = table.freeze({
		damage = 0.18,
		warn = 1.6,
		radius = 6,
		every = table.freeze({ 5, 9 }),
		fall = 0.5, -- seconds of the rock's fall (after the warning)
	}),
	ways = {
		-- lvl 45 side road: the hunting grounds round it are 40-52 (Blood Cliffs 40-45, Salamander Flats 45-50); the
		-- guards are at the top of that, in bigger packs than the grounds' 1-4, with an Elite at each bridgehead
		wiszacy_most = {
			level = { 47, 52 },
			respawn = { 60, 60 },
			eliteRespawn = { 120, 120 },
			guards = {
				-- on the Blood Cliffs plateau before the canyon
				{ at = { 3, 0.1 }, off = 0, kinds = { "wasteHyena", "salamander" }, count = 5 },
				-- the canyon's hollow below the bridge
				{ at = { 5, 0.2 }, off = 0, kinds = { "salamander", "wasteHyena" }, count = 5 },
				-- the west bridgehead's Elite, on the terrace before the bridge
				{ at = { 6, 0.145 }, off = 0, kinds = { "wasteHyena" }, count = 1, elite = true },
				-- the east bridgehead's Elite on its terrace, past the falling rocks the canyon's pack
				{ at = { 7, 0.812 }, off = 0, kinds = { "salamander" }, count = 1, elite = true },
				{ at = { 10, 0.75 }, off = 0, kinds = { "wasteHyena", "salamander" }, count = 5 },
			},
			rockfalls = {
				{ from = { 9, 0.3 }, to = { 10, 0.6 } }, -- down Ashen's basalt canyon
			},
		},
		-- lvl 75 high path: the grounds by its ends are 71-83 (Harpy Rocks 76-83); yetis and leopards in packs of 4-5,
		-- a frost giant Elite by the Schronisko and a harpy Elite over the descent
		szlak_olbrzymow = {
			level = { 76, 82 },
			respawn = { 60, 60 },
			eliteRespawn = { 120, 120 },
			guards = {
				-- the canyon's mouth in Duskwood's north rim
				{ at = { 6, 0.45 }, off = 0, kinds = { "snowLeopard" }, count = 4 },
				-- on the carved stair
				{ at = { 8, 0.5 }, off = 0, kinds = { "yeti", "snowLeopard" }, count = 4 },
				-- the Schronisko: its giant and the yetis round the hut; R12: the giant in the middle of the Giants'
				-- Statues' summit plaza (Data/WorldModels giant_statues), off the plinths between the statues
				{ at = { 11, 0.45 }, off = 0, kinds = { "frostGiant" }, count = 1, elite = true },
				{ at = { 11, 0.4 }, off = 0, kinds = { "yeti" }, count = 4 },
				-- over the descent
				{ at = { 13, 0.5 }, off = 0, kinds = { "peakHarpy" }, count = 1, elite = true },
				-- the canyon's foot in Frostpeak
				{ at = { 15, 0.3 }, off = 0, kinds = { "snowLeopard", "peakHarpy" }, count = 5 },
			},
			rockfalls = {
				{ from = { 7, 0.15 }, to = { 8, 0.3 } }, -- under the north rim's wall on the stair
				{ from = { 12, 0.2 }, to = { 14, 0.4 } }, -- the descent into Frostpeak
			},
		},
	} :: { [string]: Way },
}

return WayDangers
