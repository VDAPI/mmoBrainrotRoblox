--!strict
-- Focus (Hunter A, the Marksman's trunk; lowca/A/PROJEKT.md §1): standing still `chargeTime` seconds charges Focus;
-- the next shot (a basic attack or a damaging skill) deals +bonus % (a crossbow +crossbowBonus %) and pierces (a
-- second enemy behind the target takes `pierce` % of the hit). Logic/HunterFocus, Services/HunterFocusService (P1);
-- the own effect "focus" carries the stacks (Hud/HunterMeter).
-- Hooks (HunterRules.HOOKS, P1): `focus` > 0 switches the rule on; the bonus is this module's bow / crossbow number by
-- the main weapon (the node needs no variants for it, any value > 0 is "on"). `focusCharges` (Long Breath): charges,
-- a value of 2 or more is the count itself, else longBreathCharges. `focusBoss` (Slayer): charge speed x on a boss, a
-- value of 2 or more is the factor itself, else bossChargeMul. `focusOnDisengage` (Quick Hand): Disengage fills Focus.

return table.freeze({
	chargeTime = 1.55, -- seconds standing still for one charge
	tick = 0.1, -- the service's check interval (10 Hz, only characters with the hook)
	stillTolerance = 0.5, -- studs of net movement per tick that still count as standing
	bonus = 10, -- % damage of a charged shot (bow)
	crossbowBonus = 8, -- % damage of a charged shot (crossbow)
	pierce = 3, -- % of the shot on the next enemy behind the target
	maxCharges = 1, -- charges without Long Breath
	longBreathCharges = 3, -- Long Breath (Kingslayer 46)
	bossChargeMul = 2, -- Slayer: charges this many times faster on a boss
	effectDuration = 30, -- seconds a charge lasts once gained (the effect's time; refreshed while still)
	refreshBelow = 20, -- seconds left under which standing still refreshes the charges' time
	pierceReach = 16, -- studs behind the target a charged basic attack looks for the next enemy (= Offense PIERCE_REACH)
	pierceWidth = 3, -- studs wide band of that look (= Offense PIERCE_WIDTH)
	castWindow = 0.4, -- seconds: the other targets of one area cast share its charged shot (one charge per cast)
})
