--!strict
-- Mount rules (S96, docs/DESIGN-15.md §2). Pure: riding speed, mounting time, where riding is allowed, who may
-- mount, granting a mount and where the rider sits on the procedural horse. MountService (server), StatService
-- (walk speed), the HUD and tests/mounts.spec use it. S97: upgrades at the stablemaster (upgradeCost, canUpgrade),
-- the personal boss roll (rollBossDrop), what the mounts window lists (isObtainable) and the look with a skin
-- (lookWith). 2026-11-01: the tint a skin lays over a textured real model (coatTint). Owner 2026-12-15: speed tiers
-- (speedMul by mount and level), 5 levels, Condition from riding and oats (ride, canFeed, feed), shoeing per tier, the
-- sure boss mount (pityKills) and the one-time migration of old saves (migrateState).

local Config = require("../Config")
local Cosmetics = require("../Data/Cosmetics")
local Maps = require("../Data/Maps")
local MountData = require("../Data/Mounts")
local Rng = require("./Rng")
local Stats = require("../Data/Stats")

local Mounts = {}

-- start-R02: `loan` = a mount lent by the level 10 gift (Mounts.loanView), `left` seconds of play
export type Loan = { id: string, left: number }
export type Entry = { lvl: number, cond: number? }
export type Owned = { [string]: Entry }
export type Daily = { day: number, ride: number, oats: number }
export type Refund = { gold: number, materials: { [string]: number } }
export type MountState = {
	owned: Owned,
	active: string?,
	riding: boolean,
	v: number?,
	daily: Daily?,
	pity: { [string]: number }?,
	refund: Refund?,
	loan: Loan?,
}
export type Reason = "dead" | "level" | "none" | "riding" | "combat" | "place" | "busy"
export type CheckInput = {
	level: number, -- character level
	mounts: MountState?,
	dead: boolean,
	inCombat: boolean,
	mapId: string,
	zoneKey: string?, -- ZoneService nameKey
	busy: boolean, -- travel / gather / fishing / quest use / skill channel running
}
export type Seat = { hipHeight: number, offset: { number } } -- offset: LookRoot centre from the rider's root centre
export type Part = { key: string, value: number, pct: boolean? }
export type SpeedInput = {
	riding: boolean,
	mount: string?, -- the ridden mount's id (its tier)
	lvl: number?, -- mount level (riding)
	walk: number, -- StatCalc result.walkSpeed (gear, passives and effects; used on foot)
	gearMove: number, -- moveSpeed points from equipment only (Mounts.gearMove)
	sprint: boolean,
	factor: number, -- S63 slow factor 0..1
}
export type SeatRig = {
	root: { size: { number } },
	hipHeight: number,
	sockets: { [string]: { pos: { number }, parent: string? } },
}

-- StatCalc source key of equipment (EquipmentService modifier source "gear"); item traits go through it too.
Mounts.GEAR_SOURCE = "source.gear"

local M = Config.Mount

local function clampLevel(lvl: number?): number
	return math.clamp(math.floor(lvl or 1), 1, M.maxLevel)
end

-- The data version of MountState once the levels follow the tiers (migrateState).
Mounts.VERSION = 2

-- Speed tier of a mount (Data/Mounts `tier`, 1 for an unknown id).
function Mounts.tierOf(mountId: string?): number
	local def = if mountId then MountData.get(mountId) else nil
	return if def then def.tier else 1
end

-- Speed multiplier of a mount at a level (owner 2026-12-15): its tier's start baseMul + tierStep x (tier - 1), rising
-- linearly by tierStep over the levels, so a tier at maxLevel equals the next tier at level 1.
function Mounts.speedMul(mountId: string?, lvl: number?): number
	return Mounts.tierMul(Mounts.tierOf(mountId), lvl)
end

-- The same by tier (1..5) instead of a mount.
function Mounts.tierMul(tier: number, lvl: number?): number
	local start = M.baseMul + M.tierStep * (math.max(1, math.floor(tier)) - 1)
	return start + M.tierStep * (clampLevel(lvl) - 1) / (M.maxLevel - 1)
end

-- The fastest a mount gets (its multiplier at maxLevel).
function Mounts.maxMulOf(mountId: string?): number
	return Mounts.speedMul(mountId, M.maxLevel)
end

-- Seconds of standing still to mount.
function Mounts.mountTime(lvl: number?): number
	return if (lvl or 1) >= M.fastFromLevel then M.mountTimeFast else M.mountTime
end

-- moveSpeed points from equipment in a StatCalc breakdown (result.breakdown.moveSpeed), 0..cap. Effects
-- (Camouflage, allyMove, Vigilance) and passives (Hunter agility, March) do not count on a mount.
function Mounts.gearMove(parts: { Part }?): number
	local total = 0
	if parts then
		for _, part in parts do
			if part.key == Mounts.GEAR_SOURCE and not part.pct then
				total += part.value
			end
		end
	end
	local def = Stats.get("moveSpeed")
	local cap = if def and def.cap then def.cap else math.huge
	return math.clamp(total, 0, cap)
end

-- The one walk speed rule of a player character. Riding: base walk x mount multiplier x (1 + gear moveSpeed x
-- gearOnMount / 100) x slow factor (no buffs, no passives, no sprint; owner 2026-12-15: gear counts at half, at most
-- +15%). On foot: result.walkSpeed x sprint x slow factor (S63).
function Mounts.walkSpeed(input: SpeedInput): number
	if input.riding then
		local def = Stats.get("moveSpeed")
		local cap = if def and def.cap then def.cap else math.huge
		local gear = math.clamp(input.gearMove, 0, cap) * M.gearOnMount
		return Stats.Formula.walkSpeed * Mounts.speedMul(input.mount, input.lvl) * (1 + gear / 100) * input.factor
	end
	return input.walk * (if input.sprint then Config.SprintMultiplier else 1) * input.factor
end

-- Riding is allowed in the city and on open region maps: not in caves, crypts, boss dungeons or the arena.
function Mounts.allowedAt(mapId: string, zoneKey: string?): boolean
	local map = Maps.get(mapId)
	if not map then
		return false
	end
	if table.find(MountData.RULES.noBiomes, map.biome) then
		return false
	end
	if zoneKey and table.find(MountData.RULES.noZones, zoneKey) then
		return false
	end
	return true
end

-- The mount in use: `active` when owned, otherwise the first owned one by id. Returns its id and level (1..maxLevel),
-- or nil, 0 without a known mount.
function Mounts.activeOf(state: MountState?): (string?, number)
	if not state or not state.owned then
		return nil, 0
	end
	local id: string? = nil
	if state.active and state.owned[state.active] and MountData.get(state.active) then
		id = state.active
	else
		local ids: { string } = {}
		for owned in state.owned do
			if MountData.get(owned) then
				table.insert(ids, owned)
			end
		end
		table.sort(ids)
		id = ids[1]
	end
	if not id then
		return nil, 0
	end
	local entry = state.owned[id]
	return id, clampLevel(if entry then entry.lvl else 1)
end

-- start-R02 (audit "pierwsza godzina" P5): the borrowed horse of the level 10 gift. Below Config.Mount.minLevel a
-- character with a loan left rides the lent mount (at its first level) as if it owned only that one and were old
-- enough; from the mount level on, or with no loan, the state and level stay as they are. Returns the state and the
-- level the checks (canMount, activeOf) should see.
function Mounts.loanView(state: MountState?, level: number): (MountState?, number)
	local loan = if state then state.loan else nil
	if
		not state
		or level >= M.minLevel
		or type(loan) ~= "table"
		or type(loan.id) ~= "string"
		or not MountData.get(loan.id)
		or (tonumber(loan.left) or 0) <= 0
	then
		return state, level
	end
	return { owned = { [loan.id] = { lvl = 1 } }, active = loan.id, riding = state.riding == true }, M.minLevel
end

-- Whether `state` holds a loan that is still running (seconds left).
function Mounts.hasLoan(state: MountState?): boolean
	local loan = if state then state.loan else nil
	return type(loan) == "table" and type(loan.id) == "string" and (tonumber(loan.left) or 0) > 0
end

-- Why the character cannot start mounting now (nil = it can). Message: mount.error.<reason> (not for "riding").
function Mounts.canMount(input: CheckInput): Reason?
	if input.dead then
		return "dead"
	end
	if input.level < M.minLevel then
		return "level"
	end
	if Mounts.activeOf(input.mounts) == nil then
		return "none"
	end
	if input.mounts and input.mounts.riding then
		return "riding"
	end
	if input.inCombat then
		return "combat"
	end
	if not Mounts.allowedAt(input.mapId, input.zoneKey) then
		return "place"
	end
	if input.busy then
		return "busy"
	end
	return nil
end

-- Adds a mount at level 1 (the first one also becomes active). False for an unknown or owned id: a second
-- grant never resets the level.
function Mounts.grant(state: MountState, id: string): boolean
	local def = MountData.get(id)
	if not def or state.owned[id] then
		return false
	end
	state.owned[id] = { lvl = 1, cond = 0 }
	state.active = state.active or id
	return true
end

-- Where the rider sits on a procedural mount rig. The LookRoot centre is H0 = hipHeight + root height / 2 above the
-- ground; the saddle socket (relative to it) at H0 + s.y; the rider's root centre Hr = H0 + s.y + RIDER.seatLift.
-- `rootHalf` = half the rider's HumanoidRootPart height. Returns the rider's HipHeight and the LookRoot offset from
-- the rider's root (the horse moved so the saddle is under the rider and the hooves on the ground).
function Mounts.seat(rig: SeatRig, rootHalf: number): Seat
	local h0 = rig.hipHeight + rig.root.size[2] / 2
	local socket = rig.sockets.Saddle
	local s = if socket then socket.pos else { 0, rig.root.size[2] / 2, 0 }
	return Mounts.seatAt(h0, s, rootHalf)
end

-- The same for a model whose saddle `s` is given from a point `h0` studs above the ground (a real model: its pivot
-- on the ground, h0 = 0); `seatLift`: a mount's own (Logic/RiderPose.rider), default RIDER's.
function Mounts.seatAt(h0: number, s: { number }, rootHalf: number, seatLift: number?): Seat
	local hr = h0 + s[2] + (seatLift or MountData.RIDER.seatLift)
	return { hipHeight = hr - rootHalf, offset = { -s[1], h0 - hr, -s[3] } }
end

-- Upgrades (S97; owner 2026-12-15: per tier, with Condition) ------------------------------------------------------

-- The shoeing that raises `mountId` to `toLevel` (2..maxLevel; its tier's step), nil outside.
function Mounts.upgradeCost(mountId: string, toLevel: number): MountData.UpgradeStep?
	if toLevel < 2 or toLevel > M.maxLevel then
		return nil
	end
	local steps = MountData.UPGRADE[Mounts.tierOf(mountId)]
	return if steps then steps[toLevel] else nil
end

-- Condition a mount at `lvl` needs for the next level (nil at maxLevel).
function Mounts.condNeed(lvl: number): number?
	if lvl >= M.maxLevel then
		return nil
	end
	return MountData.CONDITION.toLevel[lvl + 1]
end

-- Condition of an owned entry (0..the need of its next level).
function Mounts.condOf(entry: Entry?): number
	if not entry then
		return 0
	end
	local need = Mounts.condNeed(clampLevel(entry.lvl)) or 0
	return math.clamp(math.floor(tonumber(entry.cond) or 0), 0, need)
end

export type UpgradeCharacter = { level: number, gold: number, mounts: MountState? }

-- Whether the character can raise `mountId` by one level now. `inv` = pieces of each material in the backpack (the
-- server counts them through InventoryService.Count). Errors (Locale keys) in this order: notOwned, maxLevel,
-- upgradeLevel, condition, gold, materials. On success: true, nil, the step.
function Mounts.canUpgrade(
	character: UpgradeCharacter,
	mountId: string,
	inv: { [string]: number }
): (boolean, string?, MountData.UpgradeStep?)
	local state = character.mounts
	local entry = state and state.owned and state.owned[mountId]
	if not entry or not MountData.get(mountId) then
		return false, "mount.error.notOwned", nil
	end
	local lvl = clampLevel(entry.lvl)
	if lvl >= M.maxLevel then
		return false, "mount.error.maxLevel", nil
	end
	local step = Mounts.upgradeCost(mountId, lvl + 1)
	if not step then
		return false, "mount.error.maxLevel", nil
	end
	if character.level < step.level then
		return false, "mount.error.upgradeLevel", step
	end
	if Mounts.condOf(entry) < (Mounts.condNeed(lvl) or 0) then
		return false, "mount.error.condition", step
	end
	if character.gold < step.gold then
		return false, "mount.error.gold", step
	end
	for _, m in step.materials do
		if (inv[m.id] or 0) < m.n then
			return false, "mount.error.materials", step
		end
	end
	return true, nil, step
end

-- Condition (owner 2026-12-15) ---------------------------------------------------------------------------------------

-- Today's counters (a fresh table; zero on a new UTC day `day`).
function Mounts.dailyOf(state: MountState?, day: number): Daily
	local d = state and state.daily
	if type(d) ~= "table" or d.day ~= day then
		return { day = day, ride = 0, oats = 0 }
	end
	return { day = day, ride = math.max(0, tonumber(d.ride) or 0), oats = math.max(0, tonumber(d.oats) or 0) }
end

-- Room for Condition on an owned mount now (0 when unknown, at maxLevel or full).
local function room(state: MountState, mountId: string): number
	local entry = state.owned[mountId]
	if not entry or not MountData.get(mountId) then
		return 0
	end
	local need = Mounts.condNeed(clampLevel(entry.lvl))
	return if need then math.max(0, need - Mounts.condOf(entry)) else 0
end

-- Adds `points` of riding Condition (whole points: ridden studs / CONDITION.ridePerStuds) to `mountId`, within today's
-- rideDaily and the need of its next level. Changes `state` (the caller passes a copy); returns the points added.
function Mounts.ride(state: MountState, mountId: string, points: number, day: number): number
	local daily = Mounts.dailyOf(state, day)
	local gain = math.min(math.floor(points), MountData.CONDITION.rideDaily - daily.ride, room(state, mountId))
	if gain <= 0 then
		return 0
	end
	local entry = state.owned[mountId]
	state.owned[mountId] = { lvl = entry.lvl, cond = Mounts.condOf(entry) + gain }
	daily.ride += gain
	state.daily = daily
	return gain
end

-- Gold for one feed of oats at a character level.
function Mounts.oatsCost(charLevel: number): number
	return MountData.OATS.goldPerLevel * math.max(1, math.floor(charLevel))
end

-- Whether the character can feed `mountId` oats now. Errors in this order: notOwned, maxLevel, condFull, fed (today's
-- oats used), gold. Returns ok, the error key and the gold cost.
function Mounts.canFeed(character: UpgradeCharacter, mountId: string, day: number): (boolean, string?, number)
	local cost = Mounts.oatsCost(character.level)
	local state = character.mounts
	local entry = state and state.owned and state.owned[mountId]
	if not state or not entry or not MountData.get(mountId) then
		return false, "mount.error.notOwned", cost
	end
	if clampLevel(entry.lvl) >= M.maxLevel then
		return false, "mount.error.maxLevel", cost
	end
	if room(state, mountId) <= 0 then
		return false, "mount.error.condFull", cost
	end
	if Mounts.dailyOf(state, day).oats >= MountData.OATS.perDay then
		return false, "mount.error.fed", cost
	end
	if character.gold < cost then
		return false, "mount.error.gold", cost
	end
	return true, nil, cost
end

-- Feeds `mountId` one portion of oats (after canFeed): Condition up to the need of its next level, one oats of today.
-- Changes `state` (a copy); returns the Condition added.
function Mounts.feed(state: MountState, mountId: string, day: number): number
	local gain = math.min(MountData.OATS.cond, room(state, mountId))
	local daily = Mounts.dailyOf(state, day)
	daily.oats += 1
	state.daily = daily
	local entry = state.owned[mountId]
	if entry and gain > 0 then
		state.owned[mountId] = { lvl = entry.lvl, cond = Mounts.condOf(entry) + gain }
	end
	return gain
end

-- A copy of a mount state deep enough for ride / feed / upgrades (owned entries and today's counters).
function Mounts.copy(state: MountState): MountState
	local owned: Owned = {}
	if state.owned then
		for id, entry in state.owned do
			owned[id] = { lvl = entry.lvl, cond = entry.cond }
		end
	end
	local out = table.clone(state)
	out.owned = owned
	out.daily = if type(state.daily) == "table" then table.clone(state.daily) else nil
	out.pity = if type(state.pity) == "table" then table.clone(state.pity) else nil
	return out
end

-- Migration (owner 2026-12-15) --------------------------------------------------------------------------------------

-- New level of an old (S97, 1..10) mount level.
function Mounts.migrateLevel(old: number?): number
	local legacy = math.clamp(math.floor(tonumber(old) or 1), 1, MountData.LEGACY_MAX_LEVEL)
	return clampLevel(math.ceil(legacy / 2))
end

-- What the old shoeing of a mount cost (LEGACY_UPGRADE from its old start level to `old`) minus the new shoeing of the
-- levels it keeps (its tier's UPGRADE 2..new level), per currency, never below 0.
function Mounts.refundOf(mountId: string, old: number?): Refund
	local legacy = math.clamp(math.floor(tonumber(old) or 1), 1, MountData.LEGACY_MAX_LEVEL)
	local gold = 0
	local mats: { [string]: number } = {}
	for n = (MountData.LEGACY_START[mountId] or 1) + 1, legacy do
		local s = MountData.LEGACY_UPGRADE[n]
		if s then
			gold += s.gold
			for _, m in s.materials do
				mats[m.id] = (mats[m.id] or 0) + m.n
			end
		end
	end
	for n = 2, Mounts.migrateLevel(legacy) do
		local s = Mounts.upgradeCost(mountId, n)
		if s then
			gold -= s.gold
			for _, m in s.materials do
				mats[m.id] = (mats[m.id] or 0) - m.n
			end
		end
	end
	local materials: { [string]: number } = {}
	for id, n in mats do
		if n > 0 then
			materials[id] = n
		end
	end
	return { gold = math.max(0, gold), materials = materials }
end

-- One-time (v ~= VERSION) move of an old save to the tiers: every owned level becomes ceil(old / 2) with no Condition,
-- the refund of every mount goes to state.refund (added to one still owed), v = VERSION. Changes `state` in place;
-- returns true when it ran. AccountSchema calls it on load before reconcile.
function Mounts.migrateState(state: any): boolean
	if type(state) ~= "table" or state.v == Mounts.VERSION then
		return false
	end
	local owed: Refund = if type(state.refund) == "table"
		then { gold = tonumber(state.refund.gold) or 0, materials = table.clone(state.refund.materials or {}) }
		else { gold = 0, materials = {} }
	if type(state.owned) == "table" then
		for id, entry in state.owned do
			if type(entry) == "table" then
				local refund = Mounts.refundOf(id, entry.lvl)
				owed.gold += refund.gold
				for m, n in refund.materials do
					owed.materials[m] = (owed.materials[m] or 0) + n
				end
				state.owned[id] = { lvl = Mounts.migrateLevel(entry.lvl), cond = 0 }
			end
		end
	end
	state.refund = if owed.gold > 0 or next(owed.materials) ~= nil then owed else nil
	state.v = Mounts.VERSION
	return true
end

-- Boss mounts (S97) -------------------------------------------------------------------------------------------------

export type BossRoll = { mount: string?, skin: string? }

-- Owner 2026-12-15: the kill on which a boss mount of chance `chance` is sure at the latest (BOSS_PITY x the average).
function Mounts.pityKills(chance: number): number
	return if chance > 0 then math.ceil(MountData.BOSS_PITY / chance - 1e-9) else math.huge
end

-- The personal roll of one winner of a kill of `bossId` (Data/Mounts.BOSS_DROPS): one chance for the boss's mount
-- unless the character owns it, then one for its skin unless the account owns it. An owned one is not rolled at all
-- (the rng stays untouched). No luck and no kills-today ladder: apart from the item rolls of Logic/Loot. `kills` =
-- earlier kills of this boss without its mount (MountState.pity): the pityKills-th kill gives it for sure.
function Mounts.rollBossDrop(
	bossId: string,
	ownedMounts: { [string]: any },
	ownedSkins: { [string]: boolean },
	rng: Rng.Rng,
	kills: number?
): BossRoll
	local drop = MountData.BOSS_DROPS[bossId]
	local out: BossRoll = {}
	if not drop then
		return out
	end
	if drop.mount and drop.mountChance and ownedMounts[drop.mount] == nil then
		local sure = (kills or 0) + 1 >= Mounts.pityKills(drop.mountChance)
		if rng:chance(drop.mountChance) or sure then
			out.mount = drop.mount
		end
	end
	if drop.skin and drop.skinChance and not ownedSkins[drop.skin] then
		if rng:chance(drop.skinChance) then
			out.skin = drop.skin
		end
	end
	return out
end

-- The mount a boss drops (nil when none).
function Mounts.bossMountOf(bossId: string): string?
	local drop = MountData.BOSS_DROPS[bossId]
	return if drop then drop.mount else nil
end

-- Kills on average for one drop of chance `chance`.
function Mounts.expectedKills(chance: number): number
	return if chance > 0 then 1 / chance else math.huge
end

-- Whether a mount is something a player can get now (the mounts window's "To obtain"): quest, boss and event mounts
-- always, a premium one only while its product is on sale.
function Mounts.isObtainable(def: MountData.MountDef, premiumEnabled: (id: string) -> boolean): boolean
	if def.source == "premium" then
		return premiumEnabled(def.id)
	end
	return true
end

-- Skins (S97) -------------------------------------------------------------------------------------------------------

-- owner 2026-12-13: whether the mount look `skinId` may show on mount `mountId`: a mountskin made for that mount
-- (Data/Cosmetics `mount`) that the account owns (`owned`; a free one counts).
function Mounts.skinFits(skinId: string?, mountId: string, owned: { [string]: boolean }?): boolean
	local def = if type(skinId) == "string" then Cosmetics.get(skinId) else nil
	if not def or def.kind ~= "mountskin" or def.mount ~= mountId then
		return false
	end
	return def.free == true or (owned ~= nil and owned[def.id] == true)
end

-- The look of a mount with a mount skin: a shallow copy with new colour and material tables (the skin's values win),
-- the mount's parts plus the skin's (no duplicates) and the skin's glow. Never changes the input (Data is frozen). A
-- nil skin or a cosmetic of another kind gives an unchanged copy.
function Mounts.lookWith(look: any, skin: Cosmetics.Def?): any
	local out = table.clone(look)
	out.colors = table.clone(look.colors or {})
	out.materials = if look.materials then table.clone(look.materials) else nil
	out.parts = if look.parts then table.clone(look.parts) else nil
	if not skin or skin.kind ~= "mountskin" or not skin.skin then
		return out
	end
	local over = skin.skin
	for role, color in (over.colors or {}) :: { [string]: string } do
		out.colors[role] = color
	end
	if over.materials then
		local materials = out.materials or {}
		for role, material in over.materials do
			materials[role] = material
		end
		out.materials = materials
	end
	if over.parts then
		local parts = out.parts or {}
		for _, part in over.parts do
			if not table.find(parts, part) then
				table.insert(parts, part)
			end
		end
		out.parts = parts
	end
	if over.glow then
		out.glow = over.glow
	end
	return out
end

-- "#RRGGBB" -> { r, g, b } in 0..255 (nil for anything else).
local function channels(hex: string?): { number }?
	if type(hex) ~= "string" then
		return nil
	end
	local r, g, b = string.match(hex, "^#?(%x%x)(%x%x)(%x%x)$")
	if not r then
		return nil
	end
	return { tonumber(r, 16) :: number, tonumber(g, 16) :: number, tonumber(b, 16) :: number }
end

-- Tints below this on every channel leave the coat as it is (a skin as light as the coat or lighter).
Mounts.TINT_FLOOR = 0.97

-- 2026-11-01 (real mount models): the colour a mount skin multiplies a textured real model by (Util/LookBuild.recolor,
-- the tint of Data/MonsterAssetVariants). `coat` is the base colour of the mount's own look (Data/Mounts look.colors
-- .base, what its texture shows); each channel is min(1, skin / coat), so the coat darkens toward the skin's base
-- colour and never past it. A multiply cannot lighten: a skin lighter than the coat (or one without a base colour, a
-- cosmetic of another kind, no skin) gives nil and the texture stays as it is.
function Mounts.coatTint(coat: string?, skin: Cosmetics.Def?): string?
	local over = if skin and skin.kind == "mountskin" then skin.skin else nil
	if over and over.tint == false then
		return nil
	end
	local want = channels(over and over.colors and over.colors.base)
	local have = channels(coat)
	if not want or not have then
		return nil
	end
	local tint = {}
	local darker = false
	for i = 1, 3 do
		local k = if have[i] <= 0 then 1 else math.min(1, want[i] / have[i])
		darker = darker or k < Mounts.TINT_FLOOR
		tint[i] = math.floor(k * 255 + 0.5)
	end
	if not darker then
		return nil
	end
	return string.format("#%02X%02X%02X", tint[1], tint[2], tint[3])
end

return Mounts
