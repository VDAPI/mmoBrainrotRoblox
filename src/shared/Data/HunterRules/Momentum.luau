--!strict
-- Momentum (Hunter A, the Falconer's Skirmisher; lowca/A/PROJEKT.md §3): moving charges Momentum (net displacement
-- sampled every `sample` seconds, never on a mount or by a teleport; circling or dancing in place charges nothing: a
-- sample counts only while the net displacement over the last `window` seconds is at least `straightness` of the path
-- walked in them); full Momentum makes the next shot deal +bonus % and slow the target. Logic/HunterMomentum,
-- Services/HunterMomentumService (P2); the own effect "momentum" carries the stacks (Hud/HunterMeter).

return table.freeze({
	sample = 0.25, -- seconds between displacement samples
	studsPerStack = 4, -- net studs moved for one stack
	maxStep = 12, -- a sample above this many studs is a teleport / knockback: no stacks
	minStep = 0.5, -- studs: a smaller sample is standing (jitter), it neither charges nor keeps Momentum up
	window = 2, -- seconds of samples the straightness rule looks back over
	straightness = 0.5, -- net displacement / path walked over the window below this = circling: no stacks
	maxStacks = 10, -- full Momentum
	decayAfter = 1.5, -- seconds without moving before stacks fall
	decayPerSecond = 4, -- stacks lost per second after decayAfter
	bonus = 40, -- % damage of a full-Momentum shot
	slow = 30, -- % slow of a full-Momentum shot
	slowDuration = 2, -- seconds
	rootDuration = 1, -- Binding Shot: root of a full-Momentum shot
	rootDurationPvp = 0.5, -- Binding Shot against players (= rootDuration x Config.PvpCcMultiplier, applied by the root)
	dodgeStacks = 3, -- Light Foot: stacks a dodge gives
	dodgeMove = 10, -- Light Foot: % move speed after a dodge
	dodgeMoveDuration = 3, -- seconds
	effectDuration = 5, -- seconds the effect lasts after the last gain (refreshed while moving)
})
