--!strict
-- HUD R02 grupa (audit hud.grupa P1-P5): the party state branch's extra fields and how they travel. Pure: PartyService
-- builds the member rows with these helpers and sends only what changed (PartyState.diff); UI/Screens/PartyFrames reads
-- the same helpers for its states (low, far, dead, ready).
--   * effects: at most MAX_EFFECTS of a member's effects, harmful first (they are what a healer removes), then the
--     ones ending soonest; the absorb shield is not listed (it is a segment of the life bar). Ends in whole seconds of
--     server time, so a refresh that moves an end by a fraction sends nothing.
--   * shield: the strongest absorb shield's points (as the player's own portrait, Logic/EffectStack groups by kind).
--   * incomingHeal: what the member's heals over time still give (the ticks left), the "heal on the way" segment.
--   * respawnAt: the server time a fallen member's countdown ends (the death branch of DeathService).
-- A member's readiness at the dungeon gate is read from the `readyCheck` branch the asked members already get
-- (PartyState.readyOf), so the party rows send nothing for it.

local EffectStack = require("./EffectStack")

local PartyState = {}

PartyState.MAX_EFFECTS = 6
-- Under this share of life a row warns (the red glow, the ring), as the portrait's own low health.
PartyState.LOW = 0.35
-- Studs beyond which a member on the same map is "far" (the range of loot and EXP sharing).
PartyState.FAR = 80

-- The kinds Purify removes (StatusEffectService DEBUFFS; tests/party.spec keeps the two lists equal).
PartyState.HARMFUL = table.freeze({
	stun = true,
	root = true,
	slow = true,
	freeze = true,
	bleed = true,
	poison = true,
	burn = true,
	armorBreak = true,
	vulnerability = true,
	taunt = true,
	fear = true, -- drzewka 2.0 Mag (Runist)
	silence = true,
	anchor = true,
	misfortune = true,
	attackSlow = true,
	weaken = true,
	frostbite = true,
	sighted = true,
	chill = true,
	deepChill = true,
	exposedCrit = true,
	torment = true,
	challenged = true, -- Warrior tree A (Duel)
} :: { [string]: boolean })

-- Kinds a row never lists: the absorb shield is drawn on the life bar.
PartyState.UNLISTED = table.freeze({ shield = true } :: { [string]: boolean })

-- One listed effect: kind, end (whole seconds of server time), harmful.
export type Fx = { k: string, t: number, b: boolean? }

export type Effect = { kind: string, expiresAt: number, tickAmount: number?, nextTick: number?, value: number? }

-- At most `max` (MAX_EFFECTS) effects of a member, one per kind (the latest end), harmful first, then the soonest end,
-- then by kind (a stable order: an unchanged list sends nothing).
function PartyState.effects(list: { Effect }, now: number, max: number?): { Fx }
	local byKind: { [string]: Fx } = {}
	local out: { Fx } = {}
	for _, effect in list do
		if PartyState.UNLISTED[effect.kind] or effect.expiresAt <= now then
			continue
		end
		local ends = math.ceil(effect.expiresAt)
		local entry = byKind[effect.kind]
		if entry then
			entry.t = math.max(entry.t, ends)
		else
			local made: Fx = { k = effect.kind, t = ends, b = if PartyState.HARMFUL[effect.kind] then true else nil }
			byKind[effect.kind] = made
			table.insert(out, made)
		end
	end
	table.sort(out, function(a: Fx, b: Fx): boolean
		local ab, bb = a.b == true, b.b == true
		if ab ~= bb then
			return ab
		end
		if a.t ~= b.t then
			return a.t < b.t
		end
		return a.k < b.k
	end)
	local limit = max or PartyState.MAX_EFFECTS
	while #out > limit do
		table.remove(out)
	end
	return out
end

-- What heals over time ("hot") still give: tick x the ticks left before their end (EffectStack.ticksBetween), whole.
function PartyState.hotLeft(list: { Effect }, now: number, interval: number): number
	local total = 0
	for _, effect in list do
		if effect.kind == "hot" and effect.expiresAt > now and effect.tickAmount and effect.tickAmount > 0 then
			local nextTick = effect.nextTick or (now + interval)
			total += effect.tickAmount * EffectStack.ticksBetween(nextTick, effect.expiresAt, interval)
		end
	end
	return math.floor(total)
end

-- The strongest value of `kind` among running effects (the absorb shield's points), whole; 0 without one.
function PartyState.strongest(list: { Effect }, kind: string, now: number): number
	local best = 0
	for _, effect in list do
		if effect.kind == kind and effect.expiresAt > now and type(effect.value) == "number" then
			best = math.max(best, effect.value)
		end
	end
	return math.floor(best)
end

-- Deep equality of plain state values (numbers, strings, booleans, tables of them).
function PartyState.equal(a: any, b: any): boolean
	if a == b then
		return true
	end
	if type(a) ~= "table" or type(b) ~= "table" then
		return false
	end
	for key, value in a do
		if not PartyState.equal(value, b[key]) then
			return false
		end
	end
	for key in b do
		if a[key] == nil then
			return false
		end
	end
	return true
end

-- A deep copy of a plain state value.
function PartyState.copy(value: any): any
	if type(value) ~= "table" then
		return value
	end
	local out = {}
	for key, item in value do
		out[key] = PartyState.copy(item)
	end
	return out
end

-- One change of the party branch: a path under `party` ({} = the whole branch) and its new value.
export type Op = { path: { string | number }, value: any }

local function sameRoster(old: any, new: any): boolean
	if old.leader ~= new.leader or type(old.members) ~= "table" or type(new.members) ~= "table" then
		return false
	end
	if #old.members ~= #new.members then
		return false
	end
	for i, member in new.members do
		if type(old.members[i]) ~= "table" or old.members[i].id ~= member.id then
			return false
		end
	end
	return true
end

-- The changes from `old` (what the client has) to `new`: the whole branch when the party appears or goes, or its
-- leader or roster (ids in order) changed; else one op per changed member field and one for a changed `luck`. Nothing
-- when equal.
function PartyState.diff(old: any, new: any): { Op }
	if old == nil and new == nil then
		return {}
	end
	if type(old) ~= "table" or type(new) ~= "table" or not sameRoster(old, new) then
		return { { path = {}, value = new } }
	end
	local ops: { Op } = {}
	for i, member in new.members do
		local before = old.members[i]
		for key, value in member do
			if not PartyState.equal(before[key], value) then
				table.insert(ops, { path = { "members", i, key }, value = value })
			end
		end
		for key in before do
			if member[key] == nil then
				table.insert(ops, { path = { "members", i, key }, value = nil })
			end
		end
	end
	if not PartyState.equal(old.luck, new.luck) then
		table.insert(ops, { path = { "luck" }, value = new.luck })
	end
	-- a field of the branch itself other than the roster and luck (`away`, the places kept for dropped members, P5):
	-- send the branch whole when it changes, appears or goes
	for _, side in { new, old } do
		for key in side do
			if key ~= "leader" and key ~= "members" and key ~= "luck" and not PartyState.equal(old[key], new[key]) then
				return { { path = {}, value = new } }
			end
		end
	end
	return ops
end

-- Life share 0..1.
function PartyState.ratio(value: number?, max: number?): number
	local m = max or 0
	if m <= 0 then
		return 0
	end
	return math.clamp((value or 0) / m, 0, 1)
end

-- Whole percent of life for the bar's pill: a living member never shows 0 % and a hurt one never 100 %.
function PartyState.percent(value: number?, max: number?): number
	local r = PartyState.ratio(value, max)
	if r <= 0 then
		return 0
	end
	if r >= 1 then
		return 100
	end
	return math.clamp(math.floor(r * 100 + 0.5), 1, 99)
end

function PartyState.low(value: number?, max: number?, dead: boolean?): boolean
	if dead then
		return false
	end
	local r = PartyState.ratio(value, max)
	return r > 0 and r < PartyState.LOW
end

-- Seconds left of a fallen member's countdown (whole, up), nil without one or after it.
function PartyState.respawnLeft(respawnAt: number?, now: number): number?
	if type(respawnAt) ~= "number" then
		return nil
	end
	local left = math.ceil(respawnAt - now)
	return if left > 0 then left else nil
end

-- "m:ss".
function PartyState.clock(seconds: number): string
	local s = math.max(0, math.floor(seconds))
	return string.format("%d:%02d", s // 60, s % 60)
end

-- The members other than `myId`, in the party's order (the rows, F1-F4).
function PartyState.others(party: any, myId: number): { any }
	local out = {}
	if type(party) ~= "table" or type(party.members) ~= "table" then
		return out
	end
	for _, member in party.members do
		if type(member) == "table" and member.id ~= myId then
			table.insert(out, member)
		end
	end
	return out
end

-- The `n`-th other member (F1..F4), or nil.
function PartyState.nth(party: any, myId: number, n: number): any
	return PartyState.others(party, myId)[n]
end

export type Place = "near" | "far" | "map"

-- Where a member stands for the local player: on another map ("map"), beyond FAR studs ("far") or near. Without the
-- local position (no character yet) the same map counts as near.
function PartyState.place(member: any, myMap: string?, myX: number?, myZ: number?): Place
	if member.map ~= myMap then
		return "map"
	end
	if myX == nil or myZ == nil then
		return "near"
	end
	local dx, dz = (member.x or 0) - myX, (member.z or 0) - myZ
	return if dx * dx + dz * dz > PartyState.FAR * PartyState.FAR then "far" else "near"
end

-- Studs to a member on the same map (whole).
function PartyState.distance(member: any, myX: number, myZ: number): number
	local dx, dz = (member.x or 0) - myX, (member.z or 0) - myZ
	return math.floor(math.sqrt(dx * dx + dz * dz) + 0.5)
end

-- The arrow's rotation in degrees (0 = up on the screen, clockwise) towards a member at (dx, dz) from the player, for a
-- camera looking along (lookX, lookZ) on the ground.
function PartyState.bearing(dx: number, dz: number, lookX: number, lookZ: number): number
	local target = math.atan2(dx, -dz)
	local facing = math.atan2(lookX, -lookZ)
	local deg = math.deg(target - facing)
	return (deg % 360 + 360) % 360
end

-- A member's answer in the dungeon gate's ready check: true / false, "waiting" while asked and silent, nil when not
-- asked or there is no check.
function PartyState.readyOf(check: any, id: number): (boolean | string)?
	if type(check) ~= "table" or type(check.members) ~= "table" then
		return nil
	end
	for _, member in check.members do
		if type(member) == "table" and member.id == id then
			if member.answer == true or member.answer == false then
				return member.answer
			end
			return "waiting"
		end
	end
	return nil
end

return PartyState
