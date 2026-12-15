--!strict
-- Q-typy-zadan (2026-12-15, docs/zespol/questy/R01/zabij.md): the monsters of quests by rule, not by hand per quest.
-- Read by Logic/QuestSpawns (pure) and the servers QuestSpawnService (the quest population of "kill N in an area"
-- objectives) and QuestEncounterService (the encounters of the objective types packLeader / defend / track / mechanic /
-- miniboss, Data/Quests/Types).
--   level        quest monsters never stand below the quest: normal ones quest level + normal.min..max, Elites spawn at
--                quest level + elite.min..max and add Combat.variants.elite.levelAdd (2) on top (so +2..+3)
--   live         "kill N in an area": living targets of at least the quest's level in the area >= ceil(factor x
--                min(N left, capN)), at least `min`, + perPlayer for every other player with the objective there, at
--                most `max`; topped up every `refill` seconds near the players (a quest monster stands alone, `spread`
--                studs from the player and from each other), removed after `idle` seconds with nobody wanting it
--   budget       quest monsters (population + encounters) on one server at most
--   credit       a kill counts for the quest of everyone who dealt >= share of its damage within `range` (and their
--                party members within `range`), not only the top damage dealer
--   pack         packLeader: an Elite leader (named by the objective) + `guards` normal guards; it spawns when a player
--                with the objective comes within `trigger` studs of its point (or into its area: then `ahead` studs
--                from the player towards the area's middle); after the leader
--                falls the guards flee (removed after `flee` s); nobody near for `idle` s = the pack leaves
--   defend       `n` waves; a wave = base + perPlayer for every other player in the circle (at most max) normal
--                monsters, sent in packets of `packet` every `packetGap` s from `spawnDistance` studs; each wave must
--                fall in `waveSeconds`; `gap` s between waves; nobody in the circle (radius x leaveMul) for `leave` s or
--                the time out = failed: the progress goes back to 0 (no other penalty) and it can start again after
--                `retry` s; the last wave brings the named Elite when the objective has `name`
--   track        the trail's anchors are used in their order; the quarry (an Elite) waits at the last one and spawns
--                when a player with the objective comes within `trigger`
--   mechanic     each object of the objective wakes its guardian (an Elite) at the anchor; the point counts when the
--                guardian falls; a guardian nobody fights for `idle` s goes back (the object can be used again)
--   miniboss     a named Elite of the quest only, at its anchor or point, with x hpMul / atkMul; it spawns for a
--                player with the objective within `trigger`; after its death again only after `respawn` s
--   triggerCooldown  seconds before the same encounter can start again after it ended without a win

return table.freeze({
	level = table.freeze({
		normal = table.freeze({ min = 1, max = 3 }),
		elite = table.freeze({ min = 0, max = 1 }),
	}),
	live = table.freeze({
		factor = 1.5,
		capN = 8,
		min = 3,
		perPlayer = 3,
		max = 18,
		refill = 3,
		perRefill = 4,
		radius = 120,
		spread = 28,
		idle = 45,
	}),
	budget = 60,
	credit = table.freeze({ share = 0.10, range = 80 }),
	pack = table.freeze({ guards = 3, trigger = 45, ahead = 35, flee = 4, idle = 60 }),
	defend = table.freeze({
		base = 6,
		perPlayer = 3,
		max = 18,
		packet = 3,
		packetGap = 5,
		spawnDistance = 28,
		waveSeconds = 90,
		gap = 6,
		leave = 15,
		leaveMul = 2,
		retry = 5,
	}),
	track = table.freeze({ trigger = 40, idle = 60 }),
	mechanic = table.freeze({ idle = 40 }),
	miniboss = table.freeze({ hpMul = 2.5, atkMul = 1.1, trigger = 50, respawn = 20, idle = 90 }),
	triggerCooldown = 10,
})
