--!strict
-- Trophies and the Bounty Hunter (Hunter A P5, lowca/A/PROJEKT.md §1, §6; numbers in Data/HunterRules/Trophies). Pure
-- (Lune): Services/TrophyService, the Huntmaster's window and tests/trophies.spec use the same rules.
--   Trophies   character.hunt = { trophies, week, weekGot }: a bound currency, at most weeklyCap gained a week
--              (Time.weekNumber, Monday 00:00 UTC; a new week starts weekGot over), like ArenaRules.tokensFor /
--              addTokens. Only kills of Elites (perVariant: elite 1, elite2 2) give them.
--   Who earns  every credited character (the kill's credit: the top damage dealer and their party in range) with the
--              Trophies hook; with Party Spoils (trophyParty) of any credited Bounty Hunter, every other credited
--              character too, of any class, each in their own weekly cap (producer 2026-12-15).
--   Seal       Trophy Seal works by itself (producer 2026-12-15: no button, no remote, no Trophy spent): an Elite kill
--              credited to a character with trophySeal gives sealBonus % damage on monsters for sealDuration s; another
--              such kill restarts the time (one seal, never stacks). It works past the week's cap too.
--   Contract   the keystone: the first Elite or boss the hunter hits becomes the contract; hits on it deal
--              +contractBonus %, hits on anything else -contractPenalty % (the drawback). The contract ends when its
--              target dies, despawns or goes contractLapse s without a hit from the hunter; the next Elite or boss hit
--              then takes it (a new fight).
--   Minimap    Quarry Trail (focusOnEliteHit) puts the Elites, Sighting (spotRare) the Elites, Elite II and bosses
--              within spotRange of the hunter on the minimaps of the hunter's party on the same map (Trophies.spots;
--              Services/TrophyService, Hud/Minimap).

local Rules = require("../Data/HunterRules/Trophies")
local Time = require("./Time")

export type State = { trophies: number, week: number, weekGot: number }
export type Contract = { target: string, lastHit: number }

local Trophies = {}

local function num(v: any): number
	return if type(v) == "number" and v == v then v else 0
end

-- A clean copy of a saved state (missing or broken fields read as 0).
function Trophies.normalize(state: any): State
	local s = if type(state) == "table" then state else {}
	return { trophies = math.max(0, math.floor(num(s.trophies))), week = num(s.week), weekGot = num(s.weekGot) }
end

-- Trophies a kill of `variant` gives (0: not an Elite).
function Trophies.perKill(variant: string?): number
	local per: { [string]: number } = Rules.perVariant :: any
	return if variant then per[variant] or 0 else 0
end

-- Whether `variant` is an Elite (the Bounty Hunter's targets).
function Trophies.isElite(variant: string?): boolean
	return Trophies.perKill(variant) > 0
end

-- Trophies gained in the week of `now`.
function Trophies.weekGot(state: any, now: number): number
	local s = Trophies.normalize(state)
	return if s.week == Time.weekNumber(now) then s.weekGot else 0
end

-- How many Trophies the week of `now` still allows.
function Trophies.room(state: any, now: number): number
	return math.max(0, Rules.weeklyCap - Trophies.weekGot(state, now))
end

-- The Trophies `n` earned would add now and the message: "trophy.gained" (all or part of them) or "trophy.capped"
-- (nothing: the week's cap is full). 0, nil for nothing earned.
function Trophies.gainFor(state: any, n: number, now: number): (number, string?)
	local want = math.max(0, math.floor(n))
	if want <= 0 then
		return 0, nil
	end
	local gain = math.min(want, Trophies.room(state, now))
	return gain, if gain > 0 then "trophy.gained" else "trophy.capped"
end

-- A copy of the state with `gain` Trophies added in the week of `now` (a new week starts weekGot over); the only place
-- Trophies are added. The caller checks the cap first (gainFor). Returns the copy and the new balance.
function Trophies.add(state: any, gain: number, now: number): (State, number)
	local out = Trophies.normalize(state)
	local week = Time.weekNumber(now)
	if out.week ~= week then
		out.week = week
		out.weekGot = 0
	end
	local n = math.max(0, math.floor(gain))
	out.trophies += n
	out.weekGot += n
	return out, out.trophies
end

-- Whether `cost` Trophies can be paid.
function Trophies.canSpend(state: any, cost: number): boolean
	return cost >= 0 and Trophies.normalize(state).trophies >= cost
end

-- A copy of the state with `cost` Trophies paid (never below 0; the weekly count stays: spending never frees cap).
function Trophies.spend(state: any, cost: number): State
	local out = Trophies.normalize(state)
	out.trophies = math.max(0, out.trophies - math.max(0, math.floor(cost)))
	return out
end

export type Hooks = { trophies: number, trophyParty: number }

-- Who earns Trophies for an Elite kill: the credited ids, in credit order, each with the Trophies earned (before the
-- weekly cap). `hooksOf(id)` gives an id's Trophies and Party Spoils hooks. Nothing for a kill that is not an Elite.
function Trophies.earners<K>(credit: { K }, variant: string?, hooksOf: (id: K) -> Hooks): { { id: K, n: number } }
	local n = Trophies.perKill(variant)
	local out: { { id: K, n: number } } = {}
	if n <= 0 then
		return out
	end
	local party = false
	local own: { [K]: boolean } = {}
	for _, id in credit do
		local hooks = hooksOf(id)
		own[id] = hooks.trophies > 0
		if hooks.trophyParty > 0 then
			party = true
		end
	end
	for _, id in credit do
		if own[id] or party then
			table.insert(out, { id = id, n = n })
		end
	end
	return out
end

-- Trophy Seal of an Elite kill: the seal's % and seconds for a character with the trophySeal hook (0, 0 without it
-- or for a kill that is not an Elite).
function Trophies.sealFor(variant: string?, sealHook: number): (number, number)
	if sealHook <= 0 or not Trophies.isElite(variant) then
		return 0, 0
	end
	return Rules.sealBonus, Rules.sealDuration
end

-- The running contract at `now` (nil when it lapsed or its target is gone; `alive(target)` tells).
function Trophies.contractOf(contract: Contract?, now: number, alive: (target: string) -> boolean): Contract?
	if contract == nil or now - contract.lastHit > Rules.contractLapse or not alive(contract.target) then
		return nil
	end
	return contract
end

-- The keystone Contract on one hit: the damage multiplier and the contract after the hit. `target` = the hit entity's
-- id, `eligible` = an Elite or a boss, `contract` = the running one (already checked by contractOf). Without the hook:
-- 1 and no contract.
function Trophies.contractHit(
	contractHook: number,
	contract: Contract?,
	target: string,
	eligible: boolean,
	now: number
): (number, Contract?)
	if contractHook <= 0 then
		return 1, nil
	end
	if contract == nil and eligible then
		return 1 + Rules.contractBonus / 100, { target = target, lastHit = now }
	elseif contract ~= nil and contract.target == target then
		return 1 + Rules.contractBonus / 100, { target = target, lastHit = now }
	end
	return math.max(0, 1 - Rules.contractPenalty / 100), contract
end

-- The damage multiplier of the Bounty Hunter's buffs on a monster: the seal's % and Headhunter's % (stacks x bonus,
-- the effect's value), multiplied.
function Trophies.buffMul(sealPct: number, headhunterPct: number): number
	return (1 + math.max(0, sealPct) / 100) * (1 + math.max(0, headhunterPct) / 100)
end

-- Pursuit: whether an Elite stands within pursuitRange (distances in studs of the living Elites near the hunter).
function Trophies.pursuing(distances: { number }): boolean
	for _, d in distances do
		if d <= Rules.pursuitRange then
			return true
		end
	end
	return false
end

export type Spot = { x: number, z: number, kind: string, d: number }

-- Whether a monster `kind` goes on the party's minimaps: Elites with Quarry Trail (`trail`, focusOnEliteHit) or
-- Sighting (`sight`, spotRare); Elite II and bosses (the world's rare monsters) with Sighting.
function Trophies.spotted(kind: string, trail: boolean, sight: boolean): boolean
	if kind == "elite" then
		return trail or sight
	end
	return sight and (kind == "elite2" or kind == "boss")
end

-- The markers to send, nearest first, at most spotMax (spots within spotRange that Trophies.spotted takes).
function Trophies.spots(
	candidates: { Spot },
	trail: boolean,
	sight: boolean
): { { x: number, z: number, kind: string } }
	local list: { Spot } = {}
	for _, c in candidates do
		if c.d <= Rules.spotRange and Trophies.spotted(c.kind, trail, sight) then
			table.insert(list, c)
		end
	end
	table.sort(list, function(a, b): boolean
		return a.d < b.d
	end)
	local out: { { x: number, z: number, kind: string } } = {}
	for i = 1, math.min(#list, Rules.spotMax) do
		local c = list[i]
		table.insert(out, { x = math.floor(c.x), z = math.floor(c.z), kind = c.kind })
	end
	return out
end

return Trophies
