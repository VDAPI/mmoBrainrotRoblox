--!strict
-- The Falconer's falcon (Hunter A; lowca/A/PROJEKT.md §3): a permanent falcon strikes the hunter's target; Dive (the
-- direction skill, both weapons) sends it at one target; the Bow's Falcon (K2) adds a second bird. Logic/Falcon,
-- Services/HunterFalconService, Skills/Companion (P4). The Guide's party rules (Vigilance, Warning, Rallying Cry,
-- Quick / Deep Mark, Commander) moved to HunterRules.Scout (P6d).

return table.freeze({
	interval = 2, -- seconds between the permanent falcon's strikes
	strikePct = 25, -- % weapon damage of a strike (rank from the character level, P4)
	secondBirdDuration = 20, -- the Bow's Falcon (K2): the second bird's seconds
	markedParty = 6, -- Marked Prey: % more damage from the party on the falcon's target
	blindMiss = 20, -- Blinding: % miss of Dive's target
	talonsMul = 2, -- Talons: x falcon damage
	guardFalcon = 15, -- Guardian Falcon: % less damage for the weakest ally (the node's number: hook falconGuard)
	guardRadius = 30, -- Guardian Falcon (P6e): studs from the hunter the guarded ally stands within
	diveShieldPct = 10, -- Falcon Shield: shield of the ally's max HP %
	healCut = 20, -- Torment: % less healing on Dive's target
	sovereignMark = 15, -- Lord of the Hunt: + % of the Mark
	sovereignDive = 2, -- Lord of the Hunt: seconds between dives
	sovereignShots = 30, -- Lord of the Hunt (drawback): % less damage of your shots
	-- P4 (Logic/Falcon, Services/HunterFalconService, Skills/Companion)
	scan = 1, -- seconds between the service's checks of who needs the permanent falcon (players with the hook only)
	linger = 5, -- seconds out of combat before the permanent falcon flies away
	markDuration = 4, -- Marked Prey: seconds the falcon's target stays marked after its last strike or dive
	autoDiveMul = 2, -- x strike damage of the permanent falcon's own dives (Lord of the Hunt, Perfect Duet)
	duetGap = 4, -- Perfect Duet: at most one crit-dive every this many seconds
	blindDuration = 3, -- Blinding: seconds of the miss
	healCutDuration = 5, -- Torment: seconds of the cut
	diveShieldDuration = 6, -- Falcon Shield: seconds of the shield
})
