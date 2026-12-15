--!strict
-- Hunter A (P2, the Falconer's Skirmisher; lowca/A/PROJEKT.md §3): Momentum. Pure; numbers in Data/HunterRules/Momentum,
-- the server is Services/HunterMomentumService (samples, effect "momentum", the shot modifier).
--   * Moving charges it: the service samples the character's flat position every Momentum.sample seconds; every
--     Momentum.studsPerStack studs walked give a stack, up to maxStacks (full Momentum).
--   * Net only: a sample counts while the net displacement over the last `window` seconds is at least `straightness`
--     of the path walked in them (circling or dancing in place charges nothing and lets the stacks fall); a sample
--     under minStep is standing; one above maxStep is a teleport or a knockback (no stacks, the look-back starts anew);
--     riding a mount charges nothing.
--   * Without a counted sample for decayAfter seconds the stacks fall by decayPerSecond.
--   * Full Momentum: the next shot (a basic attack or a skill's main hit, never a noProc hit) deals +hook % and slows
--     the target; Binding Shot (momentumRoot) roots it too (never a boss-like target: the slow is enough there; a
--     player gets the root x Config.PvpCcMultiplier from StatusEffectService). The shot spends all stacks.
--   * Light Foot (momentumOnDodge): a dodge gives dodgeStacks stacks (and the service a move buff); Elusive
--     (momentumElusive): a dodge and Disengage fill Momentum.

local MomentumData = require("../Data/HunterRules/Momentum")

export type Rules = typeof(MomentumData)

type Point = { x: number, z: number, step: number }

export type State = {
	stacks: number,
	progress: number, -- studs walked toward the next stack
	t: number, -- time of the last sample
	moved: number, -- time of the last counted sample (or gain)
	carry: number, -- fractional stacks of the decay
	trail: { Point }, -- the samples of the look-back window, oldest first (step = studs from the one before)
}

local HunterMomentum = {}

local function rulesOf(rules: Rules?): Rules
	return rules or MomentumData
end

-- Samples kept for the look-back window (the oldest is its start).
local function trailSize(r: Rules): number
	return math.max(1, math.round(r.window / r.sample)) + 1
end

function HunterMomentum.new(x: number, z: number, now: number): State
	return { stacks = 0, progress = 0, t = now, moved = now, carry = 0, trail = { { x = x, z = z, step = 0 } } }
end

local function decay(state: State, now: number, dt: number, r: Rules)
	if now - state.moved < r.decayAfter or state.stacks <= 0 then
		state.carry = 0
		return
	end
	state.progress = 0
	state.carry += r.decayPerSecond * math.max(0, dt)
	local drop = math.floor(state.carry)
	if drop > 0 then
		state.carry -= drop
		state.stacks = math.max(0, state.stacks - drop)
	end
end

-- Straight enough: net displacement over the trail >= straightness x the path walked in it.
function HunterMomentum.straight(trail: { Point }, straightness: number): boolean
	local first, last = trail[1], trail[#trail]
	local path = 0
	for i = 2, #trail do
		path += trail[i].step
	end
	if path <= 0 then
		return false
	end
	local net = math.sqrt((last.x - first.x) ^ 2 + (last.z - first.z) ^ 2)
	return net >= straightness * path
end

-- One sample of the character's flat position. Returns the stacks after it.
function HunterMomentum.step(state: State, x: number, z: number, now: number, riding: boolean, rules: Rules?): number
	local r = rulesOf(rules)
	local dt = now - state.t
	state.t = now
	local prev = state.trail[#state.trail]
	local stepLen = math.sqrt((x - prev.x) ^ 2 + (z - prev.z) ^ 2)
	if riding or stepLen > r.maxStep then
		-- a mount or a teleport / knockback: no stacks, the look-back starts here
		state.trail = { { x = x, z = z, step = 0 } }
		state.progress = 0
		decay(state, now, dt, r)
		return state.stacks
	end
	table.insert(state.trail, { x = x, z = z, step = stepLen })
	while #state.trail > trailSize(r) do
		table.remove(state.trail, 1)
	end
	if stepLen < r.minStep or not HunterMomentum.straight(state.trail, r.straightness) then
		decay(state, now, dt, r)
		return state.stacks
	end
	state.moved = now
	state.carry = 0
	if state.stacks >= r.maxStacks then
		state.progress = 0
		return state.stacks
	end
	state.progress += stepLen
	local gained = math.floor(state.progress / r.studsPerStack)
	if gained > 0 then
		state.progress -= gained * r.studsPerStack
		state.stacks = math.min(r.maxStacks, state.stacks + gained)
		if state.stacks >= r.maxStacks then
			state.progress = 0
		end
	end
	return state.stacks
end

-- Light Foot: `count` stacks at once (a gain keeps the stacks up like a counted sample).
function HunterMomentum.add(state: State, count: number, now: number, rules: Rules?): number
	local r = rulesOf(rules)
	state.stacks = math.clamp(state.stacks + math.max(0, math.floor(count)), 0, r.maxStacks)
	state.moved = now
	state.carry = 0
	return state.stacks
end

-- Elusive: full Momentum.
function HunterMomentum.fill(state: State, now: number, rules: Rules?): number
	return HunterMomentum.add(state, rulesOf(rules).maxStacks, now, rules)
end

function HunterMomentum.isFull(state: State?, rules: Rules?): boolean
	return state ~= nil and state.stacks >= rulesOf(rules).maxStacks
end

-- The full-Momentum shot spends every stack. True when it was full.
function HunterMomentum.spend(state: State?, rules: Rules?): boolean
	if not HunterMomentum.isFull(state, rules) then
		return false
	end
	local s = state :: State
	s.stacks = 0
	s.progress = 0
	s.carry = 0
	return true
end

-- Which DealDamage spends Momentum: a basic attack or a skill's hit, never a noProc one (second hits, splashes,
-- pierces, pulses).
function HunterMomentum.shotCounts(options: { basic: boolean?, skill: string?, noProc: boolean? }?): boolean
	if not options or options.noProc then
		return false
	end
	return options.basic == true or options.skill ~= nil
end

-- The damage multiplier of a full-Momentum shot from the momentum hook (bonus %).
function HunterMomentum.shotMul(bonus: number): number
	return 1 + math.max(0, bonus) / 100
end

-- Binding Shot: root seconds of the full-Momentum shot from the momentumRoot hook (0 = none); none on a boss-like target.
function HunterMomentum.rootFor(seconds: number, bossLike: boolean): number
	if seconds <= 0 or bossLike then
		return 0
	end
	return seconds
end

return table.freeze(HunterMomentum)
