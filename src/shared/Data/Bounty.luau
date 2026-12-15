--!strict
-- The killer's brand and the wanted poster (audit pvp_strefy P3, owner 2026-12-15: "if someone bullies weak players, a
-- wanted poster and rewards for it"). Logic/Bounty uses these numbers, BountyService applies them. Balance numbers:
-- tools/balance_reasons.luau (BALANCE_MODULES, session 2026-12-15).
--
-- A kill in the open world of a player who did not hit the killer within `provokedWindow` seconds (duels, arena
-- matches, the tournament and the Blood Moon never count, nor a kill of a branded or wanted player) brands the killer
-- for `markSeconds` (a red skull at the name). `threshold` such kills of different players while branded post him
-- as wanted for `wantedSeconds` or until he dies: a skull on the minimap and the world map of everyone on his map and
-- a banner there. Whoever beats him gets gold from the game: level x `rewardPerLevel` x (victims / threshold, at most
-- `rewardMaxMul`); nobody loses anything. The same player pays at most one reward per `rewardCooldown` seconds (two
-- friends cannot farm each other), and his party or guild gets none.
-- Economy (docs/BALANS.md, gold per hour of grinding with drops sold): ~15k at level 60, ~40k at 100. The base reward
-- (20 x level: 1220 at 61, 2000 at 100) is about 5 minutes of grinding, at most 10 for a long rampage: worth a hunt,
-- never a living.
-- "Remember" on the death card marks the killer on the victim's minimap for `rememberSeconds` while on the same map.

return table.freeze({
	provokedWindow = 30, -- s: a hit of the victim on the killer this recent makes the kill a fair fight
	markSeconds = 600, -- s: the brand (a red skull at the name); every new unprovoked kill renews it
	threshold = 3, -- different victims while branded = wanted
	wantedSeconds = 1800, -- s: the poster, or until his death
	rewardPerLevel = 20, -- gold per level of the wanted player
	rewardMaxMul = 2, -- a rampage of 6+ victims pays at most twice the base
	rewardCooldown = 3600, -- s: one paid poster per wanted player in this time (no farming between friends)
	rememberSeconds = 300, -- s: "Remember" on the death card
	rememberMax = 3, -- remembered foes at once (the oldest goes)
	positionEvery = 2, -- s: how often the markers' positions go to the players on the map
})
