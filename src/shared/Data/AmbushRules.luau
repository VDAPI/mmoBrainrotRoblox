--!strict
-- Q-zasadzki (2026-12-16, docs/zespol/questy/R01/zabij.md "Zasadzka"): the ambushes on an escort (an `escort` objective
-- with `ambush`, Data/Quests/Types; pure rules Logic/Ambush, server AmbushService + CompanionService). The escorted body
-- (the companion, or its wagon) stops at an ambush point; foes jump out of cover on both sides of the road in waves.
--   level      foes stand at the player's level + min..max; the player's level counts between the quest's own less `below`
--              (a story quest is taken up to 2 levels early, Quests.Main.LEVEL_SLACK) and the quest's. 2026-12-31 (owner,
--              level 8 against 11-12: "hard to beat"): was the quest's level + 1..2 for everyone
--   wave       foes of one wave: base + perPlayer for every other player within `near` studs of the ambush, at most max
--   raiders    share of a wave (rounded up) that goes for the escorted body instead of the players; a raider a player
--              hits turns on the players (pull them off the wagon)
--   body       the escorted body's health in percent: a raider next to it (within `reach` studs) takes `hit` percent
--              every `hitEvery` seconds; full again after every cleared ambush (the merchant patches it up)
--   fail       the body at 0 or the player more than `far` studs from it for `farSeconds` = the wagon goes back to its
--              last checkpoint (no other penalty; the ambush starts again there)
--   ally       2026-12-31: the companion beside its wagon shoots too: an arrow every `every` seconds at a foe within
--              `range` studs (raiders at the wagon first) for `share` of the foe's full health
--   gap        seconds between two waves; `waveSeconds` = a wave still up after this long gives up (its foes leave and
--              it counts as cleared: never a stuck quest)
--   side       foes come from cover `side.min`..`side.max` studs to the left / right of the road, spread `side.spread`
--              studs along it; `cover` = cover pieces per side at each ambush point
--   flee       the scout of an ambush with `scout` runs `flee.studs` towards its camp and leaves after `flee.seconds`

return table.freeze({
	level = table.freeze({ min = 0, max = 1, below = 2 }),
	wave = table.freeze({ base = 4, perPlayer = 2, max = 12, near = 60 }),
	raiders = 0.5,
	body = table.freeze({ hp = 100, hit = 1.5, hitEvery = 2, reach = 7 }),
	fail = table.freeze({ far = 60, farSeconds = 20 }),
	ally = table.freeze({ every = 2, share = 0.09, range = 70 }),
	gap = 5,
	waveSeconds = 150,
	side = table.freeze({ min = 20, max = 26, spread = 14 }),
	cover = 3,
	flee = table.freeze({ studs = 120, seconds = 8 }),
})
