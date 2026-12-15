--!strict
-- The killer's brand and the wanted poster (audit pvp_strefy P3, Data/Bounty). Pure: BountyService keeps the state
-- (character.pvp.outlaw, saved, Clock time) and the hits, this module decides. Lune test: tests/bounty.spec.
--   Bounty.provoked(struckAt, now)          -> did the victim hit the killer within the window (a fair fight)
--   Bounty.counts(kill)                     -> does this kill brand the killer
--   Bounty.marked / wanted(outlaw, now)     -> the brand / the poster is on
--   Bounty.brand(outlaw, victimId, now)     -> the outlaw after one more unprovoked kill, and what happened
--   Bounty.reward(level, outlaw, now)       -> gold for beating him now (0: no poster or paid recently)
--   Bounty.cleared(outlaw, paid, now)       -> the outlaw after a player beat him (the poster and the brand end)
--   Bounty.endPoster(outlaw)                -> the outlaw after any other death (the poster ends, the brand stays)
--   Bounty.prune(outlaw, now)               -> nil once nothing in it matters any more (kept out of the save)
--   Bounty.status(outlaw, now)              -> "wanted" | "marked" | nil (the model attribute `Outlaw`)
--   Bounty.remember(foes, id, now)          -> the victim's remembered foes after "Remember" (P7)
--   Bounty.foes(foes, now)                  -> the foes still remembered

local Data = require("../Data/Bounty")

local Bounty = {}

export type Cfg = typeof(Data)

-- Saved in character.pvp.outlaw (Clock seconds). `victims` are the different players killed unprovoked under the
-- current brand; `wantedVictims` how many stood on the poster (its reward); `paidAt` the last reward paid on him.
export type Outlaw = {
	markUntil: number?,
	victims: { number }?,
	wantedUntil: number?,
	wantedVictims: number?,
	paidAt: number?,
}

export type Kill = {
	provoked: boolean, -- the victim hit the killer within the window
	special: boolean, -- a duel, an arena match, the tournament, the arena sand or a Blood Moon map during the event
	victimOutlaw: boolean, -- the victim was branded or wanted (hunting an outlaw is never a crime)
}

export type Event = "marked" | "renewed" | "wanted"

export type Foe = { id: number, untilAt: number }

local function cfgOf(cfg: Cfg?): Cfg
	return cfg or Data
end

function Bounty.provoked(struckAt: number?, now: number, cfg: Cfg?): boolean
	return struckAt ~= nil and now - struckAt <= cfgOf(cfg).provokedWindow
end

function Bounty.counts(kill: Kill): boolean
	return not kill.provoked and not kill.special and not kill.victimOutlaw
end

function Bounty.marked(outlaw: Outlaw?, now: number): boolean
	return outlaw ~= nil and outlaw.markUntil ~= nil and outlaw.markUntil > now
end

function Bounty.wanted(outlaw: Outlaw?, now: number): boolean
	return outlaw ~= nil and outlaw.wantedUntil ~= nil and outlaw.wantedUntil > now
end

function Bounty.status(outlaw: Outlaw?, now: number): string?
	if Bounty.wanted(outlaw, now) then
		return "wanted"
	elseif Bounty.marked(outlaw, now) then
		return "marked"
	end
	return nil
end

-- One more unprovoked kill. A new brand starts its victims over; the same victim twice counts once. On the
-- threshold the poster goes up; a wanted player's every new victim renews it and raises the reward.
function Bounty.brand(outlaw: Outlaw?, victimId: number, now: number, cfg: Cfg?): (Outlaw, Event)
	local c = cfgOf(cfg)
	local old: Outlaw = outlaw or {}
	local wasMarked = Bounty.marked(old, now)
	local wasWanted = Bounty.wanted(old, now)
	local victims: { number } = if wasMarked or wasWanted then table.clone(old.victims or {}) else {}
	local fresh = table.find(victims, victimId) == nil
	if fresh then
		table.insert(victims, victimId)
	end
	local new: Outlaw = {
		markUntil = now + c.markSeconds,
		victims = victims,
		wantedUntil = if wasWanted then old.wantedUntil else nil,
		wantedVictims = if wasWanted then old.wantedVictims else nil,
		paidAt = old.paidAt,
	}
	if wasWanted then
		if fresh then
			new.wantedUntil = now + c.wantedSeconds
			new.wantedVictims = #victims
		end
		return new, "renewed"
	end
	if #victims >= c.threshold then
		new.wantedUntil = now + c.wantedSeconds
		new.wantedVictims = #victims
		return new, "wanted"
	end
	return new, if wasMarked then "renewed" else "marked"
end

-- The gold the game pays for beating him now: level x rewardPerLevel x victims / threshold (1 to rewardMaxMul).
function Bounty.reward(level: number, outlaw: Outlaw?, now: number, cfg: Cfg?): number
	local c = cfgOf(cfg)
	if not outlaw or not Bounty.wanted(outlaw, now) then
		return 0
	end
	if outlaw.paidAt ~= nil and now - outlaw.paidAt < c.rewardCooldown then
		return 0
	end
	local mul = math.clamp((outlaw.wantedVictims or c.threshold) / c.threshold, 1, c.rewardMaxMul)
	return math.floor(math.max(1, level) * c.rewardPerLevel * mul + 0.5)
end

-- Beaten by a player: the poster and the brand end (the hunt is over); a paid reward starts the cooldown.
function Bounty.cleared(outlaw: Outlaw?, paid: boolean, now: number): Outlaw
	return { paidAt = if paid then now else (outlaw and outlaw.paidAt) }
end

-- A death by anything else than a player ends the poster ("30 min or until he dies") but not the brand, so dying to
-- a monster never wipes the victims away: his next unprovoked kill posts him again.
function Bounty.endPoster(outlaw: Outlaw): Outlaw
	local out = table.clone(outlaw)
	out.wantedUntil = nil
	out.wantedVictims = nil
	return out
end

function Bounty.prune(outlaw: Outlaw?, now: number, cfg: Cfg?): Outlaw?
	if not outlaw then
		return nil
	end
	local c = cfgOf(cfg)
	local marked, wanted = Bounty.marked(outlaw, now), Bounty.wanted(outlaw, now)
	local paidAt = if outlaw.paidAt ~= nil and now - outlaw.paidAt < c.rewardCooldown then outlaw.paidAt else nil
	if not marked and not wanted and paidAt == nil then
		return nil
	end
	return {
		markUntil = if marked then outlaw.markUntil else nil,
		victims = if marked or wanted then outlaw.victims else nil,
		wantedUntil = if wanted then outlaw.wantedUntil else nil,
		wantedVictims = if wanted then outlaw.wantedVictims else nil,
		paidAt = paidAt,
	}
end

-- P7 "Remember": the foe for rememberSeconds (again: renewed), at most rememberMax (the oldest goes).
function Bounty.remember(foes: { Foe }?, id: number, now: number, cfg: Cfg?): { Foe }
	local c = cfgOf(cfg)
	local out: { Foe } = {}
	for _, foe in Bounty.foes(foes, now) do
		if foe.id ~= id then
			table.insert(out, foe)
		end
	end
	table.insert(out, { id = id, untilAt = now + c.rememberSeconds })
	while #out > c.rememberMax do
		table.remove(out, 1)
	end
	return out
end

function Bounty.foes(foes: { Foe }?, now: number): { Foe }
	local out: { Foe } = {}
	for _, foe in (foes or {}) :: { Foe } do
		if foe.untilAt > now then
			table.insert(out, foe)
		end
	end
	return out
end

return Bounty
