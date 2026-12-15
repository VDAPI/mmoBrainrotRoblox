--!strict
-- Trophies (Hunter A, the Bounty Hunter; lowca/A/PROJEKT.md §6): a bound, untradeable currency of the character
-- (character.hunt.trophies). Only your own Elites give it, at most weeklyCap a week (Monday 00:00 UTC,
-- Logic/Time.weekNumber; Contract and Party Spoils never raise it); the Huntmaster sells only cosmetics and untradeable
-- dyes for it. Never sold for Robux or Dragon Shards (tests/paywall.spec). Logic/Trophies, Services/TrophyService (P5).

return table.freeze({
	weeklyCap = 40, -- trophies a character can get per week
	perVariant = table.freeze({ elite = 1, elite2 = 2 }), -- trophies per kill of a monster variant
	bound = true, -- never traded, mailed, listed or dropped
	sealCost = 1, -- Trophy Seal: trophies spent
	sealDuration = 30, -- Trophy Seal: seconds
	sealBonus = 15, -- Trophy Seal: % damage
	headhunterBonus = 5, -- Headhunter: % damage per Elite
	headhunterDuration = 60, -- Headhunter: seconds
	headhunterMax = 5, -- Headhunter: stacks
	contractBonus = 40, -- Contract: % on the first Elite / boss of a fight
	contractPenalty = 40, -- Contract (drawback): % less on other targets
	pursuitMove = 40, -- Pursuit: % move speed near an Elite
})
