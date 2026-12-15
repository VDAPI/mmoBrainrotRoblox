--!strict
-- Focus (Hunter A, the Marksman's trunk; lowca/A/PROJEKT.md §1): standing still `chargeTime` seconds charges Focus;
-- the next shot (a basic attack or a damaging skill) deals +bonus % (a crossbow +crossbowBonus %) and pierces (a
-- second enemy behind the target takes `pierce` % of the hit). Logic/HunterFocus, Services/HunterFocusService (P1);
-- the own effect "focus" carries the stacks (Hud/HunterMeter).

return table.freeze({
	chargeTime = 1, -- seconds standing still for one charge
	tick = 0.1, -- the service's check interval (10 Hz, only characters with the hook)
	stillTolerance = 0.5, -- studs of net movement per tick that still count as standing
	bonus = 30, -- % damage of a charged shot (bow)
	crossbowBonus = 50, -- % damage of a charged shot (crossbow)
	pierce = 50, -- % of the shot on the next enemy behind the target
	maxCharges = 1, -- charges without Long Breath
	longBreathCharges = 3, -- Long Breath (Kingslayer 46)
	bossChargeMul = 2, -- Slayer: charges this many times faster on a boss
	effectDuration = 30, -- seconds a charge lasts once gained (the effect's time; refreshed while still)
})
