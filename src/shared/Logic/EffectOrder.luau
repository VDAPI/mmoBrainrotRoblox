--!strict
-- walka-C (owner 2026-12-15, audit walka-statusy P1, P4): the order and the counters of the effect icons. Pure: the
-- HUD's EffectIcons reads it.
--   * Groups by what matters first: control (stun, freeze, root), protection (shields, invulnerability), damage over
--     time (burn, poison, bleed), the other bad effects, the other good ones, counters (Arcane Charges, Fury).
--   * Bad and good effects stand in separate rows (EffectOrder.layout); with a cap (a phone's 4) the most important
--     win the places and a control effect is never hidden behind "+N".
--   * Counters with a threshold say how far they are ("2/4" chill, "3/3" burn: Combustion stuns), full in gold.

local SkillData = require("../Data/Skills")

local EffectOrder = {}

export type Group = "control" | "protect" | "dot" | "bad" | "good" | "counter"

-- Lower ranks come first (and keep their place under a cap).
EffectOrder.RANK = table.freeze({
	control = 1,
	protect = 2,
	dot = 3,
	bad = 4,
	good = 5,
	counter = 6,
} :: { [Group]: number })

local GROUPS: { [string]: Group } = {
	-- control
	stun = "control",
	freeze = "control",
	root = "control",
	-- protection
	invuln = "protect",
	respawnShield = "protect",
	shield = "protect",
	damageReduction = "protect",
	manaShield = "protect",
	guardianAngel = "protect",
	intercept = "protect",
	emberShield = "protect",
	iceBarrier = "protect",
	stormArmor = "protect",
	-- damage over time
	burn = "dot",
	poison = "dot",
	bleed = "dot",
	-- other bad
	slow = "bad",
	armorBreak = "bad",
	vulnerability = "bad",
	taunt = "bad",
	misfortune = "bad",
	attackSlow = "bad",
	weaken = "bad",
	chill = "bad",
	deepChill = "bad",
	frostbite = "bad",
	sighted = "bad",
	-- counters
	arcaneCharge = "counter",
	empowered = "counter",
	fury = "counter",
}

-- The group of `kind`; an unknown kind is a good effect.
function EffectOrder.group(kind: string): Group
	return GROUPS[kind] or "good"
end

-- Whether `kind` harms its bearer (the red row).
function EffectOrder.bad(kind: string): boolean
	local group = EffectOrder.group(kind)
	return group == "control" or group == "dot" or group == "bad"
end

export type Item = { kind: string, left: number, skill: string? }

-- Sorted copy: by group rank, then the one ending sooner, then kind and skill (stable for equal entries).
-- Entries are any tables with the fields of Item (the HUD keeps its own fields on them).
function EffectOrder.sort(list: { any }): { any }
	local out = table.clone(list)
	table.sort(out, function(a: Item, b: Item): boolean
		local ra, rb = EffectOrder.RANK[EffectOrder.group(a.kind)], EffectOrder.RANK[EffectOrder.group(b.kind)]
		if ra ~= rb then
			return ra < rb
		end
		-- counters and lasting markers (left 0) keep a fixed place by kind
		if a.left ~= b.left and a.left > 0 and b.left > 0 then
			return a.left < b.left
		end
		if a.kind ~= b.kind then
			return a.kind < b.kind
		end
		return (a.skill or "") < (b.skill or "")
	end)
	return out
end

export type Layout = { bad: { any }, good: { any }, rest: { any } }

-- The two rows under a cap of `cap` icons in all (nil: no cap): the most important first, every control effect shown
-- even past the cap; what does not fit goes to `rest` (the "+N" chip), in order.
function EffectOrder.layout(list: { any }, cap: number?): Layout
	local sorted = EffectOrder.sort(list)
	local out: Layout = { bad = {}, good = {}, rest = {} }
	local shown = 0
	for _, item in sorted do
		local control = EffectOrder.group(item.kind) == "control"
		if cap == nil or shown < cap or control then
			shown += 1
			table.insert(if EffectOrder.bad(item.kind) then out.bad else out.good, item)
		else
			table.insert(out.rest, item)
		end
	end
	return out
end

-- Threshold of a counter kind: the chill's freeze (Data/Skills.CHILL.threshold), the burn's stun of Combustion
-- (BURN.stunAt); nil for kinds without one.
function EffectOrder.threshold(kind: string): number?
	if kind == "chill" then
		return SkillData.CHILL.threshold
	end
	if kind == "burn" then
		return SkillData.BURN.stunAt
	end
	return nil
end

-- The corner text of `stacks` of `kind` and whether the threshold is reached: "2/4", "3/3" (full); a burn of a single
-- stack (no Kindling) says nothing; kinds without a threshold show the bare count above 1 (or always, `always`).
function EffectOrder.counter(kind: string, stacks: number?, always: boolean?): (string?, boolean)
	local n = math.floor(stacks or 1)
	local limit = EffectOrder.threshold(kind)
	if limit and (kind ~= "burn" or n > 1) then
		return `{math.min(n, limit)}/{limit}`, n >= limit
	end
	if n > 1 or always then
		return tostring(n), false
	end
	return nil, false
end

return EffectOrder
