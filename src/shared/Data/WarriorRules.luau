--!strict
-- Warrior tree, variant A (owner 2026-12-15, art/zespol/drzewka/wojownik/HAKI.md): the fixed parts of the new path hooks
-- of the Warrior (parry, furyAny, challenged, bleedBurst, bleedStacks, interruptLock, exposed, ward, soloArena,
-- stillStance, lastStandShared). Hook values come from the nodes (Data/Paths/Warrior); these numbers are the rules
-- around them, like Data/Paths HOOK_RULES. Pure data, read by Logic/WarriorHooks and the server (WarriorService,
-- CombatService, StatusEffectService). Not exported to the wiki.

return table.freeze({
	-- Parry (two-handed Block): the parry hook joins the block chance (the same cap, Combat.blockCap); with a
	-- two-handed weapon and no shield a "block" roll is a parry: the blow lands at `mul` of its damage. Every parry
	-- counts as a block (Vindicate, the block's energy).
	parry = table.freeze({
		mul = 0.5,
		-- the two-handed weapon types (Data/SkillPools/Warrior, pool twohand)
		twoHanded = table.freeze({ sword2h = true, axe2h = true, hammer2h = true, spear2h = true }),
	}),
	-- Challenged (Champion): the target of the Champion's Duel, or else the last enemy hit by one of the Champion's
	-- single-target skills within `memory` seconds. The hook is % more damage to it and % less damage from it, each
	-- at most `cap`.
	challenged = table.freeze({ memory = 10, cap = 30 }),
	-- Duel (skill `duel`): studs of the circle (Skills values.radius wins), the seconds between the slow checks of a
	-- challenged player outside the circle and the slow's length (PvP: Config.PvpCcMultiplier on top).
	duel = table.freeze({ radius = 12, tick = 0.5, slowDuration = 1 }),
	-- Czempion ------------------------------------------------------------------------------------------------------
	-- The Champion's node hooks (BRAKI-HAKOW.md, Champion: trunk, Slayer, Gladiator; Logic/WarriorHooks "Champion",
	-- WarriorService "Champion"). Hook values come from the nodes, these are the rules around them.
	champion = table.freeze({
		-- every hook that needs the Challenged one: any of them > 0 makes single-target hits mark it (not only the
		-- challenged hook of Face to Face)
		trackHooks = table.freeze({
			"challenged",
			"challengedCritCharge",
			"challengedArmorShred",
			"challengedHealCut",
			"bossCcReduce",
			"titanRamp",
			"offTargetPenalty",
		}),
		-- Quick Feet (challengedCritCharge): a crit on the Challenged shortens this skill's cooldown by the hook's s
		quickFeet = table.freeze({ skill = "charge" }),
		-- Weak Spot (challengedArmorShred): a crit on the Challenged shreds the hook's % armour for `duration` s, up to
		-- `maxStacks` stacks; on top of the skills' armour break (category enemyArmor's total cap), never on players
		-- (S63: skills never break players' armour)
		weakSpot = table.freeze({ duration = 8, maxStacks = 5, skillKey = "warrior_weakSpot" }),
		-- Patience (dodgeZoneStrike): a red zone that aimed at the player and missed: the next blow +hook % (a one-shot
		-- nextShot kept `duration` s)
		patience = table.freeze({ duration = 8, skillKey = "warrior_patience" }),
		-- Vengeance (zoneHitDamage): a red zone hit the player: +hook % damage for `duration` s
		vengeance = table.freeze({ duration = 4 }),
		-- Fate's Verdict (finisherReset): these skills hitting a target under their finisher threshold (the skill's
		-- finisher.hp, else Combat.lowHpFraction) end their own cooldown, at most once per the hook's s
		fatesVerdict = table.freeze({ skills = table.freeze({ execute = true, vindicate = true }) }),
		-- Giant Slayer's ramp (bossRamp): every `interval` s of fighting the same boss or Elite +hook %, at most `max`
		-- %; `gap` s without a hit on it ends the fight
		bossRamp = table.freeze({ interval = 10, max = 5, gap = 10 }),
		-- Titanslayer (titanRamp, titanCap, titanGrace, titanInterval, titanCrit): every `interval` s (minus
		-- titanInterval, at least `minInterval`) of hitting the Challenged without a break +titanRamp %, at most
		-- titanCap %; a break = `gap` s (+ titanGrace) without a hit on it, or another Challenged one
		titan = table.freeze({ interval = 5, minInterval = 1, gap = 3 }),
		-- Crowd control on the player (ccReduce, bossCcReduce, immunity windows, ccReflect): the kinds it counts; the
		-- shortening together with the PvP rule (Config.PvpCcMultiplier) is at most `maxCut` %
		cc = table.freeze({
			kinds = table.freeze({ stun = true, root = true, freeze = true, slow = true }),
			maxCut = 60,
		}),
		-- Shield Reflect (ccReflect, shield): the shield turns one of these from an enemy player back on its caster,
		-- once per the hook's s
		reflect = table.freeze({ kinds = table.freeze({ stun = true, root = true, freeze = true }) }),
		-- Sidestep (chargeAway): a Charge on a target already within `near` studs leaps `leap` studs away from it
		-- after the blow; every Charge then gives the hook's s of crowd control immunity
		sidestep = table.freeze({ skill = "charge", near = 5, leap = 10 }),
		-- Bloody Duel (challengedHealCut): the challenged player takes the hook's % less healing and shields, at most
		-- `cap` (StatusEffectService.HealCut: the strongest cut counts), refreshed on every hit for `duration` s
		healCut = table.freeze({ cap = 40, duration = 3, skillKey = "warrior_bloodyDuel" }),
		-- Master Counter (counterStun): a counter stuns for the hook's s, at most once per `gap` s
		counterStun = table.freeze({ gap = 8, skillKey = "warrior_masterCounter" }),
		-- Blood on Sand (ccHeal): the player's stun or interrupt heals the hook's % max HP (on players x
		-- Combat.pvp.heal), at most once per `gap` s (an area stun of many enemies heals once)
		ccHeal = table.freeze({ gap = 1 }),
	}),
	-- Bleed Burst: once the player's bleeds on one target reach the hook's stacks, the unpaid rest of all of them
	-- falls at once on that target and `splash` of it on every other enemy within `radius` studs; at most once per
	-- `gap` seconds per target.
	bleedBurst = table.freeze({ radius = 6, splash = 0.5, gap = 3 }),
	-- Bleed Stacks: the player's bleeds stack up to the hook (at most `max`) instead of refreshing.
	bleedStacks = table.freeze({ max = 5 }),
	-- Interrupt: hits of these skills break an enemy player's channel, aim or beam and lock that skill for the hook's
	-- seconds (x Config.PvpCcMultiplier on players, at most `maxLock`); a monster (never a boss or an Elite II) loses
	-- its wind-up or cast.
	interrupt = table.freeze({
		skills = table.freeze({ shieldBash = true, warStomp = true, charge = true }),
		maxLock = 3,
	}),
	-- Exposed: a finisher's hit leaves a vulnerability of the hook's % for `duration` seconds (category enemyWeak:
	-- the strongest one counts, it never stacks).
	exposed = table.freeze({
		skills = table.freeze({ execute = true, vindicate = true }),
		duration = 4,
		skillKey = "warrior_exposed",
	}),
	-- Ward: the party member the Warrior last selected (a target within `range` studs) gets an intercept of the hook's
	-- share (Logic/Intercept: the per-second cap of the guard), refreshed every `tick` seconds. The Warrior takes
	-- `takenPct` % more damage while warding, and loses `lossPct` % max HP for `lossDuration` s when the ward dies.
	ward = table.freeze({
		range = 20,
		tick = 1,
		refresh = 1.5,
		takenPct = 10,
		lossPct = 30,
		lossDuration = 10,
		skillKey = "warrior_ward",
	}),
	-- Arena Law: enemies (attackable players and living monsters) within `radius` studs: with exactly one the hook's %
	-- more damage dealt and less taken; with `crowd` or more `penalty` % more damage taken.
	soloArena = table.freeze({ radius = 15, crowd = 3, penalty = 20 }),
	-- Still Stance: after `after` seconds without moving more than `tolerance` studs the hook's % less damage taken,
	-- gone on the first step; the server samples the position every `tick` seconds.
	stillStance = table.freeze({ after = 1, tolerance = 0.5, tick = 0.2 }),
	-- Last stand (shared): every "leave 1 HP" node of the Warrior (hook lastStandShared > 0) saves from one lethal
	-- blow, then all of them wait `lock` seconds together.
	lastStand = table.freeze({ lock = 90 }),
	-- Strażnik (Guardian: trunk, Bastion, Keeper, Standard; BRAKI-HAKOW.md) ---------------------------------------
	-- Grit (gritBastion): the first drop below `below` of max HP cuts Last Bastion's running cooldown by the hook's
	-- seconds, at most once per `gap` seconds.
	grit = table.freeze({ below = 0.3, gap = 60, skill = "lastBastion" }),
	-- Iron Answer (ironAnswer): a block, a parry or a counter primes the next single-target hit (a basic attack or a
	-- single-target skill, never a secondary or proc hit) for `window` seconds: +hook % damage and x`threat` threat.
	ironAnswer = table.freeze({ window = 6, threat = 2 }),
	-- Unyielding (bastionUnyielding): while the player's Last Bastion effect runs, no stuns and no knockbacks.
	unyielding = table.freeze({ skill = "lastBastion" }),
	-- Living Fortress / Iron Wall (blockCap): the hook raises Combat.blockCap (block and parry share it), at most to
	-- `max`. Living Fortress (blockZone): a red zone or a telegraphed blow rolls the same block chance and a success
	-- takes the hook's % off it (never all of it, at most `zoneMax`).
	blockCap = table.freeze({ max = 40 }),
	blockZone = table.freeze({ zoneMax = 50 }),
	-- Citadel (wallStance): Shield Wall turns Still Stance on for the hook's seconds without standing; without the Still
	-- Stance node the stance gives `minPct` (Still Stance rank 1).
	wallStance = table.freeze({ skill = "shieldWall", minPct = 4 }),
	-- Last Redoubt (redoubtBastion): a shared last stand save casts Last Bastion's own effects for free (no cost, its
	-- cooldown untouched).
	redoubt = table.freeze({ skill = "lastBastion" }),
	-- Valor (guardRegen): while the player took over damage (an intercept, a ward, Last Sacrifice) within `window` s,
	-- the hook's % max HP per `tick` seconds.
	guardRegen = table.freeze({ window = 1, tick = 1 }),
	-- Two Wards (wardSecond): the last `max` party members selected are the wards; with two of them each gets the hook's
	-- share instead of the keystone's.
	wardSecond = table.freeze({ max = 2 }),
	-- Armour Bond (wardArmor): a ward gets the hook's % of the Warrior's armour (refreshed with the ward).
	wardArmor = table.freeze({ skillKey = "warrior_wardArmor" }),
	-- Last Sacrifice (wardSave): a lethal blow on a ward within ward.range goes on the Warrior whole, once per the
	-- hook's seconds.
	-- Standard Never Falls (allySave): a lethal blow on a party member within the reach of the Warrior's Battle Cry
	-- leaves 1 HP, once per fight per ally (the Warrior's fight: ResourceService.CombatStart).
	allySave = table.freeze({ skill = "battleCry" }),
	-- Legion Bearer (legionOrder): Order to Advance reaches `radius` studs further for its allies and its effects last
	-- `durationMul` times as long.
	legionOrder = table.freeze({ skill = "advanceOrder", radius = 10, durationMul = 2 }),
	-- Mobile Fortress: Charge back under Living Fortress (node field `restores`), its cooldown through the node's modify.

	-- Berserker ---------------------------------------------------------------------------------------------------
	-- The Berserker's hooks (furyDecay, killFury, areaFury, areaPull, areaBleed, furyCleave, furyHold,
	-- loneTargetPenalty / Relief, furyWave, bleedDuration, bleedSpread, bleedLifesteal, bleedBurstHeal,
	-- bleedBurstRebleed, bleedFury, healTakenPenalty / Relief, bleedStackDamage, bleedExtraChance, bleedBurstStun;
	-- WarriorService "-- Berserker", Logic/WarriorHooks "Berserker").
	berserker = table.freeze({
		-- the server samples Eternal Whirl, Steel Hurricane, Bloodbath's Fury and Taste of Blood this often (s)
		tick = 0.5,
		-- Wide Swing: an area cast whose main hits land on `areaTargets` different enemies gives +hook Fury once; the
		-- hits of one area skill within `areaWindow` s are one cast
		areaTargets = 3,
		areaWindow = 0.2,
		-- Laceration: the bleed of an area hit (hook % of attack over `laceration` s, one entry per player)
		laceration = 4,
		lacerationKey = "warrior_laceration",
		-- Fury Whirl: at full Fury a basic attack also hits every other enemy within `cleaveRadius` studs of the player
		cleaveRadius = 6,
		-- Eternal Whirl: Fury holds while an enemy stands within `holdRadius`; the drawback with exactly one there
		holdRadius = 10,
		-- Steel Hurricane: at full Fury a wave every `waveInterval` s on the enemies within `waveRadius` studs
		waveInterval = 3,
		waveRadius = 8,
		-- Blood Plague: a dying enemy's bleeds of the player jump to the nearest enemies within `spreadRadius`
		spreadRadius = 8,
		-- Taste of Blood: enemies bleeding from the player within `lifestealRadius`, at most `lifestealMax` count
		lifestealRadius = 10,
		lifestealMax = 5,
		-- Deep Wound: the bleed left after a Bleed Burst (hook % of the burst over `rebleed` s)
		rebleed = 4,
		rebleedKey = "warrior_deepWound",
		-- Bloodbath: the enemies bleeding from the player within `bleedFuryRadius` give 1 Fury each per hook seconds
		bleedFuryRadius = 20,
		-- Bloodthirst: at most `stackDamageMax` of the target's bleed stacks (the player's) count
		stackDamageMax = 5,
		-- River of Blood: a Bleed Burst on a target with `stunStacks`+ stacks stuns it for the hook's seconds (never a
		-- boss or an Elite II; players x Config.PvpCcMultiplier)
		stunStacks = 3,
	}),
})
