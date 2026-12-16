--!strict
-- Mage tree 2.0, Destroyer direction (drzewka 2.0, zespol/drzewka/mag/WDROZENIE.md): the numbers of the direction's
-- mechanics that are not a node's own value (server/Skills/Tree/Destroyer, Logic/TreeDestroyer). Loaded by nothing but
-- the Destroyer module until Data/Paths/Mage returns MageTree; then it joins BALANCE_MODULES with MageTree.

return {
	heavyCd = 20, -- a damaging spell with a base cooldown of at least this many seconds is "heavy"
	shocked = 3, -- s of the lightning mark ("shocked") an adaptive lightning hit of a Destroyer leaves
	spillRadius = 10, -- studs Spill looks for the next enemies around the dying one
	spillArc = 30, -- % magic attack of one Spill lightning jump
	spillBurnTicks = 3, -- Spill's fire: burn stacks carried to each enemy (at most the dying one's)
	spillSlowDuration = 3, -- s of Spill's ice slow
	chainPct = 60, -- % of the hit one Chain of Elements jump deals
	chainRadius = 12, -- studs of a Chain jump
	chainBurnStacks = 1, -- Chain of Elements (fire): burn stacks per jump
	chainSlowDuration = 2, -- s of Chain of Elements' ice slow
	livingBoltRadius = 60, -- Living Bolt: chain reach without a limit (studs)
	stormHeartRadius = 6, -- Storm Heart's small vortex: pull radius
	stormHeartPct = 40, -- % of the chain hit Storm Heart's small vortex deals around
	detonationRadius = 4, -- Detonation (fire): burst radius around each burning enemy
	traceFreeze = 1.5, -- s Elemental Trail (ice) freezes for
	traceBoltPct = 150, -- % of the zone tick Elemental Trail's (lightning) bolt deals
	riftTick = 0.5, -- s between the crater's checks
	riftRoot = 0.6, -- s root per check (refreshed while inside; bosses: slow)
	riftBossSlow = 30, -- % slow of bosses and Elite II in the crater
	leapPct = 40, -- % magic attack of Leap's blast per enemy Blink passed through
	leapWidth = 5, -- studs wide Blink's path counts enemies
	burstCharges = 3, -- Elemental Burst's charges (Deluge raises them)
	endlessMax = 90, -- s the Endless Storm keeps one Vortex at most (safety cap)
	gravityRadius = 14, -- studs Gravity pulls from (at most) around the spell's centre
}
