--!strict
-- Hunter's Snare and "your snares" (Hunter A, the Trapper; lowca/A/PROJEKT.md §2): the direction skill lays a snare
-- under the nearest group by itself (autoAim "cluster", Logic/HunterSnare.clusterPoint, Logic/SkillAim); "your
-- snares" = Hunter's Snare (both weapons) + Frost Trap and Snarefield (crossbow). Logic/HunterSnare, Types/Movement
-- (P3).

return table.freeze({
	OWN_SNARES = table.freeze({ "huntersSnare", "frostTrap", "snarefield" }),
	clusterRadius = 8, -- studs: enemies counted around a candidate point
	clusterRange = 30, -- studs from the caster where the point may be
	root = 2, -- seconds a snare holds
	lurePull = 6, -- Lure: pull radius (studs)
	huntingGroundSlow = 30, -- Hunting Ground: % slow inside your circles
	thriftEnergy = 5, -- Thrift: energy back per caught enemy
	blastDelay = 2, -- Blast Snares: seconds until a snare explodes
	blastPct = 60, -- Blast Snares: % of the snare's hit
	denseCount = 3, -- Dense Snares: snares Hunter's Snare lays
	chainRadius = 8, -- Snare Chain: an explosion sets off snares within these studs
	thornSlow = 30, -- Thorn Rain: % slow
	thornDuration = 4, -- Thorn Rain: seconds
	entrapExtra = 1, -- Entrapment: + seconds of hold
	exposedVuln = 15, -- Exposed: % more damage from the party on the caught
	masterCharges = 2, -- Snare Master: charges of Hunter's Snare
	fortressRadius = 6, -- Fortress: studs from your snares
	fortressGuard = 20, -- Fortress: % less damage taken
	ringCount = 5, -- Killing Field: snares in the ring
	ringRegrow = 4, -- Killing Field: seconds until a sprung snare grows back
	ringOutsidePenalty = 25, -- Killing Field: % less damage outside the ring
})
