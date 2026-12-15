--!strict
-- Where the premium consumables refuse to work (DESIGN-17 §3, S122). One list per feature, checked in order; the
-- first active reason wins and its text is `<prefix>.block.<reason>`. WHO decides whether a reason is active lives
-- on the server (src/server/UseGuards.luau): every owning service registers one check in its Start. A reason with
-- no check yet is never active (PENDING: the session that builds the feature registers it and removes the entry).
-- S134d: Auto Potions (autoPotion: everywhere players fight players) and Auto Hunt (autoGrind: the owner's list) with
-- two new reasons: worldEvent = in the radius of a running world event (WorldEventService) and bossNear = a living
-- Elite II or boss close by (AutoGrindService).
-- S150: "Join" a friend's server (friendJoin) with three new reasons: trade = an open trade (TradeService), combat =
-- in combat (ResourceService.InCombat, Config.CombatTimeout) and worldBoss = in the circle of a living world boss
-- (WorldBossService).

export type Feature = "fullElixir" | "lure" | "autoPotion" | "autoGrind" | "finder" | "friendJoin"
export type Reason =
	"dead"
	| "duel"
	| "arena"
	| "dungeon"
	| "pvpLock"
	| "city"
	| "underground"
	| "redZone"
	| "mounted"
	| "bloodMoon"
	| "tourney"
	| "worldEvent"
	| "bossNear"
	| "trade"
	| "combat"
	| "worldBoss"

local UseBlocks = {}

UseBlocks.LISTS = table.freeze({
	-- DESIGN-17 §3: duel and arena (DuelService / ArenaService), boss dungeon, the 15 s PvP lock, Blood Moon, tournament;
	-- AUD-sklep (2026-12-15, audit mikstury P4): never in a contest either: the world boss circle, a running world event
	-- and a living Elite II or boss close by
	fullElixir = table.freeze({
		"dead",
		"duel",
		"arena",
		"dungeon",
		"pvpLock",
		"bloodMoon",
		"tourney",
		"worldBoss",
		"worldEvent",
		"bossNear",
	}),
	-- DESIGN-17 §3: city, caves and dungeons, red zone, arena, Blood Moon, on a mount, dead; S131: a tournament bracket
	-- too (a local bracket waits on Ristalle between its matches; arena / tournament servers are "arena" already)
	lure = table.freeze({ "dead", "city", "underground", "redZone", "arena", "tourney", "bloodMoon", "mounted" }),
	-- S134d: comfort, never against players (DESIGN-17 §0.2: rankings and the arena without purchases); the boss
	-- dungeon is allowed (the same potions, path and cooldowns as the key)
	autoPotion = table.freeze({ "dead", "duel", "arena", "pvpLock", "tourney", "bloodMoon" }),
	-- S134d (owner 2026-10-15, answer 4b): no dungeons, bosses, arena, PvP or events; caves are hunting grounds
	autoGrind = table.freeze({
		"dead",
		"city",
		"dungeon",
		"arena",
		"duel",
		"pvpLock",
		"redZone",
		"bloodMoon",
		"tourney",
		"worldEvent",
		"bossNear",
		"mounted",
	}),
	-- S134f: joining a party from the party finder board (PartyFinderService): never into or out of a match, a duel,
	-- a tournament bracket or a running boss dungeon
	finder = table.freeze({ "arena", "duel", "tourney", "dungeon" }),
	-- S150: teleport to a friend's server: never out of a fight, a match, a dungeon, an event or an open trade
	friendJoin = table.freeze({
		"dead",
		"duel",
		"arena",
		"dungeon",
		"pvpLock",
		"bloodMoon",
		"tourney",
		"trade",
		"combat",
		"worldBoss",
	}),
})
UseBlocks.PREFIX = table.freeze({
	fullElixir = "fullElixir",
	lure = "lure",
	autoPotion = "autoPotion",
	autoGrind = "autoGrind",
	finder = "finder",
	friendJoin = "friends",
})
-- Every feature in the order /useblocks prints them (S134d).
local FEATURES: { Feature } = { "fullElixir", "lure", "autoPotion", "autoGrind", "finder", "friendJoin" }
UseBlocks.FEATURES = table.freeze(FEATURES)
-- Reasons whose check a later session registers (no check = never blocks until then). S129 registered bloodMoon
-- (BloodMoonService), S130 tourney (TourneyService), S134d worldEvent (WorldEventService) and bossNear
-- (AutoGrindService): nothing left.
local PENDING: { [string]: string } = {}
UseBlocks.PENDING = table.freeze(PENDING)
-- Reasons that have a check now and get one more later (documentation for S126/S127). S127 registered the arena
-- server (UseGuards "arena", owner "ServerMode"): nothing left.
local LATER: { [string]: string } = {}
UseBlocks.LATER = table.freeze(LATER)
-- Map biomes that count as "underground" for the lure (DESIGN-17 §3: cave / crypt / dungeon).
local UNDERGROUND: { [string]: boolean } = { cave = true, crypt = true, dungeon = true }
UseBlocks.UNDERGROUND = table.freeze(UNDERGROUND)

-- The Locale key of a block: "<prefix>.block.<reason>".
function UseBlocks.key(feature: Feature, reason: string): string
	return `{UseBlocks.PREFIX[feature]}.block.{reason}`
end

-- The first reason of the feature's list that is active (list order); reasons outside the list are ignored.
function UseBlocks.first(feature: Feature, active: { [string]: boolean }): string?
	for _, reason in UseBlocks.LISTS[feature] do
		if active[reason] == true then
			return reason
		end
	end
	return nil
end

-- Every reason of every list, once, sorted (tests, /useblocks).
function UseBlocks.reasons(): { string }
	local seen: { [string]: boolean } = {}
	local out: { string } = {}
	for _, feature in FEATURES do
		for _, reason in UseBlocks.LISTS[feature] do
			if not seen[reason] then
				seen[reason] = true
				table.insert(out, reason)
			end
		end
	end
	table.sort(out)
	return out
end

return UseBlocks
