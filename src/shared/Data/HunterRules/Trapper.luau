--!strict
-- The Trapper's venom (Hunter A, the Trapper's trunk and the Poisoner sub-branch; lowca/A/PROJEKT.md §2, WDROZENIE
-- P6c): the stacks of the tip poison (Data/Skills.CROSSBOW.tipKey, one entry per target, CombatService.ToxicTip) and
-- what the nodes do with them. Logic/HunterVenom (pure), Services/HunterVenomService (the events), the poison section
-- of CombatService (ToxicTip, ApplyPoison, the death spread). Hunting Ground and Thrift keep their numbers in
-- HunterRules.Snare (huntingGroundSlow, thriftEnergy).
-- Hooks (HunterRules.HOOKS, P6c): every one is "on" above 0 (the node needs no number in its value); the numbers are
-- this module's. A1 / A2 / S3 are the skills' roles in both weapon pools (Data/Skills/Hunter `role`).

return table.freeze({
	-- Venom Tips (venomTips): A1 and A2 of both weapons and your snares add stacks of the tip poison
	TIP_ROLES = table.freeze({ A1 = true, A2 = true } :: { [string]: boolean }),
	tipPct = 30, -- % of attack per stack over CROSSBOW.tipDuration s
	bowStacks = 1, -- stacks per main hit of a skill without the Crossbow pool (the bow, your snares with a bow)
	crossbowStacks = 2, -- stacks per main hit of a Crossbow skill (your snares with a crossbow)
	-- the stack limit of the tip poison: CROSSBOW.tipStacks (5); Virulent Venom (poisonCap) raises it
	capVirulent = 8,
	-- Contagion (contagion) / Epidemic (epidemic): a poisoned monster's death passes its stacks on
	contagionTargets = 1, -- nearest enemies within Data/Skills.POISON_SPREAD_RADIUS
	epidemicTargets = 3,
	-- Hunting Ground (huntingGround): a sprung snare of yours leaves its circle (and a Toxic Cloud is one too)
	groundLife = 4, -- seconds a snare's circle lasts after it sprang
	groundTick = 0.5, -- seconds between the slows inside the circles (a server interval)
	groundSlowFor = 1, -- seconds one slow lasts (refreshed while inside)
	-- Thrift (thrift): energy per enemy caught (HunterRules.Snare.thriftEnergy), at most this many per snare
	thriftMax = 3,
	-- Toxicologist (toxicologist): % less damage from an enemy carrying your poison
	toxicologistGuard = 15,
	-- Venom Burst (venomBurst): the S3 main hit spends every stack of your poisons on the target
	BURST_ROLE = "S3",
	burstPerStack = 20, -- % more damage of the S3 hit per stack spent
	burstMaxStacks = 8, -- stacks that count at most
	-- Paralysis (paralysis): at paralysisStacks or more of your poison stacks the target is slowed
	paralysisStacks = 5,
	paralysisSlow = 30, -- % slow
	paralysisFor = 2, -- seconds, refreshed by each poison while the stacks hold
	-- Toxic Cloud (toxicCloud): the first hit of an A1 / A2 cast leaves a cloud of venom at the target
	cloudRadius = 5, -- studs
	cloudLife = 6, -- seconds
	cloudTick = 0.5, -- seconds between the cloud's stacks (one stack of the tip poison, worth tipPct)
	cloudCastWindow = 0.4, -- seconds: the other targets of the same cast leave no second cloud
	-- Basilisk Venom (basilisk): on a boss (or an Elite II) your poisons do not run out while you fight it
	basiliskTick = 1, -- seconds between the refreshes (each adds this many seconds back)
	basiliskRange = 60, -- studs: farther from the boss the poison runs out as usual
	-- Corrosive Venom (corrosive): an enemy carrying your poison has less armour (armorBreak, enemyArmor)
	corrosiveArmor = 15, -- %
	-- Reaper (reaper): your poison ticks hit harder on a monster under reaperBelow % HP
	reaperBelow = 25, -- % HP
	reaperMul = 3, -- x the tick
	-- Forest Cure (forestCure): a monster that dies carrying your poison heals you
	forestCureHeal = 3, -- % of your max HP, once per kill
	-- keystone Plague (plague): every plagueInterval s each bearer of your tip poison passes it on by itself
	plagueInterval = 2, -- seconds
	plagueRadius = 8, -- studs to the next enemy (one without your poison)
	plagueStacks = 2, -- stacks the jump carries (at most the bearer's)
	plagueBearers = 10, -- enemies carrying your tip poison at most (no jump beyond)
	plagueDirectPenalty = 10, -- drawback: % less damage of your direct hits (poison ticks are not direct)
	-- the server's look-ups (not balance numbers)
	holderCheck = 1, -- seconds between the checks of who has a hook
})
