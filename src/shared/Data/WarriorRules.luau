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
})
