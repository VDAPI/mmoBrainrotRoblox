--!strict
-- Trophies (Hunter A, the Bounty Hunter; lowca/A/PROJEKT.md §6): a bound, untradeable currency of the character
-- (character.hunt.trophies). Only Elites give it, at most weeklyCap a week (Monday 00:00 UTC, Logic/Time.weekNumber;
-- Contract and Party Spoils never raise it); the Huntmaster sells only cosmetics and untradeable dyes for it
-- (Data/HuntShop currency "trophy"). Never sold for Robux or Dragon Shards (tests/paywall.spec). Logic/Trophies,
-- Services/TrophyService (P5). The Bounty Hunter's nodes work past the week's cap too (only the Trophies stop).

return table.freeze({
	weeklyCap = 40, -- trophies a character can get per week
	perVariant = table.freeze({ elite = 1, elite2 = 2 }), -- trophies per kill of a monster variant
	bound = true, -- never traded, mailed, listed or dropped
	-- Trophy Seal (producer 2026-12-15: works by itself, no button, no remote, spends nothing): an Elite kill that earns
	-- the Bounty Hunter Trophies (or would, past the cap) seals them: sealBonus % damage on monsters for sealDuration s;
	-- a new seal restarts the time, never stacks (Logic/Trophies.sealFor)
	sealDuration = 30, -- Trophy Seal: seconds
	sealBonus = 15, -- Trophy Seal: % damage
	headhunterBonus = 5, -- Headhunter: % damage per Elite
	headhunterDuration = 60, -- Headhunter: seconds
	headhunterMax = 5, -- Headhunter: stacks
	contractBonus = 40, -- Contract: % on the first Elite / boss of a fight
	contractPenalty = 40, -- Contract (drawback): % less on other targets
	contractLapse = 15, -- Contract: seconds without a hit on the contracted target before it lapses (a new fight)
	pursuitMove = 40, -- Pursuit: % move speed near an Elite
	pursuitRange = 30, -- Pursuit: studs to a living Elite
	pursuitEnergy = 2, -- Pursuit: energy per second near an Elite
	pursuitTick = 0.5, -- Pursuit: seconds between checks (only characters with the hook)
	spotRange = 600, -- Sighting / Quarry Trail: studs around the hunter in which spotted monsters go on the party's minimaps
	spotTick = 2, -- Sighting / Quarry Trail: seconds between scans (only characters with the hook)
	spotMax = 6, -- Sighting / Quarry Trail: markers at most
})
