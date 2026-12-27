--!strict
-- HUD R02 efekty (art/zespol/hud/efekty, audit P1-P6): what a row of effect icons shows, pure so Lune tests it.
--   * KINDS: each effect kind's fallback glyph (no emoji: the owner's picture of the kind, Logic/UiArt.effect, stands
--     in its place once the atlas is loaded), whether it is good (rounded frame) or bad (cut frame) and whether it
--     lasts until something breaks it (no time wipe).
--   * order: bad first, then good; on a target the local player's own bad ones before everyone else's; inside a group
--     the shortest time left first (lasting ones and counters last), a tie by kind, so icons only move when an effect
--     comes or goes.
--   * fit: how many of them a row of `width` holds (bad `bad` px, good `good` px, `gap` apart) before the '+N' chip,
--     bad ones always first in; a phone row may fold all good ones into one counter chip ("7 ▲").
--   * clock: the time-wipe fraction, the seconds shown (only the last SECONDS_SHOWN, whole) and the end flash.
--   * long buffs: the capsule of the 30-minute blessing, the elixirs and the returning bonus (the blessing leads).

local EffectRow = {}

export type Kind = { glyph: string, good: boolean, lasting: boolean?, count: boolean? }

-- count: a counter, its number shows from a single stack (S80 Arcane Charges, Empowering Invocation, S141 chill).
EffectRow.KINDS = table.freeze({
	-- bad
	stun = { glyph = "※", good = false },
	root = { glyph = "≡", good = false },
	slow = { glyph = "«", good = false },
	freeze = { glyph = "■", good = false },
	bleed = { glyph = "▼", good = false },
	poison = { glyph = "◉", good = false },
	burn = { glyph = "▲", good = false },
	armorBreak = { glyph = "÷", good = false },
	vulnerability = { glyph = "▣", good = false },
	taunt = { glyph = "!", good = false },
	misfortune = { glyph = "×", good = false }, -- S61: misses regular attacks
	attackSlow = { glyph = "‹", good = false }, -- S63: slower attacks
	weaken = { glyph = "↓", good = false }, -- S63: deals less damage
	chill = { glyph = "▽", good = false, count = true }, -- S141: the caster's chill counter
	deepChill = { glyph = "✽", good = false }, -- S141: takes more damage from the source
	frostbite = { glyph = "≠", good = false }, -- S65: takes more damage from the source's ice
	sighted = { glyph = "◎", good = false }, -- S77: the source's hits on the bearer crit more
	exposedCrit = { glyph = "▼", good = false }, -- Kapłan A (pakiet J): Doom, every hit on the bearer crits more
	torment = { glyph = "÷", good = false }, -- Hunter A P4: Dive's Torment, less healing and shields
	-- good
	invuln = { glyph = "✓", good = true },
	damageReduction = { glyph = "□", good = true },
	shield = { glyph = "○", good = true },
	statBuff = { glyph = "↑", good = true },
	hot = { glyph = "+", good = true },
	camouflage = { glyph = "≈", good = true },
	nextShot = { glyph = "↗", good = true },
	guaranteedCrit = { glyph = "❖", good = true },
	manaShield = { glyph = "●", good = true },
	respawnShield = { glyph = "◇", good = true },
	intercept = { glyph = "⇄", good = true }, -- S61: a guard takes part of the blows
	guardianAngel = { glyph = "☆", good = true }, -- S70: a lethal monster blow leaves 1 HP
	emberShield = { glyph = "△", good = true }, -- S140: melee attackers catch fire
	iceBarrier = { glyph = "◊", good = true }, -- S141: melee attackers are slowed
	stormArmor = { glyph = "»", good = true }, -- S142: melee attackers are struck back
	nextBasic = { glyph = "→", good = true }, -- S65: Full Draw
	runeSeal = { glyph = "◈", good = true, lasting = true }, -- S65: glowing Runic Seal
	fury = { glyph = "▶", good = true, lasting = true }, -- S72: Fury stacks (counter, not seconds)
	carnage = { glyph = "◆", good = true }, -- S72: Carnage
	arcaneCharge = { glyph = "∞", good = true, count = true }, -- S80: Arcane Charges
	empowered = { glyph = "★", good = true, count = true }, -- S80: Empowering Invocation (uses left)
	fear = { glyph = "!", good = false }, -- drzewka 2.0 Mag (Runist): cannot act
	silence = { glyph = "×", good = false }, -- drzewka 2.0 Mag (Runist): no skills
	anchor = { glyph = "↓", good = false }, -- drzewka 2.0 Mag (Runist): no dash or blink
	cell = { glyph = "▣", good = false }, -- drzewka 2.0 Mag (Runist's Cell): weaker healing
	-- Hunter A (Data/HunterRules): Focus charges and Momentum stacks (Hud/HunterMeter too), the Trophy Seal's bonus,
	-- Headhunter (+% per Elite); Kapłan A (pakiet C): the Slayer's Embers (merged with main 2026-12-16)
	focus = { glyph = "◎", good = true, count = true },
	momentum = { glyph = "»", good = true, count = true },
	trophySeal = { glyph = "☆", good = true },
	headhunter = { glyph = "❖", good = true, count = true },
	embers = { glyph = "△", good = true, count = true },
} :: { [string]: Kind })

local UNKNOWN: Kind = table.freeze({ glyph = "?", good = true })

function EffectRow.kind(kind: string): Kind
	return EffectRow.KINDS[kind] or UNKNOWN
end

-- The seconds show on an icon only in its last SECONDS_SHOWN (whole seconds); the frame flashes in its last FLASH.
EffectRow.SECONDS_SHOWN = 10
EffectRow.FLASH = 3

export type Entry = {
	kind: string,
	left: number, -- seconds left (0 for a counter such as Fury)
	value: number?,
	stacks: number?,
	skill: string?, -- walka-C: a per-skill icon (EffectStack.decodeSplit)
	count: number?, -- S72: Fury's counter
	max: number?,
	full: boolean?,
	total: number?, -- the whole time from its last (re)application (EffectFrom), nil when unknown
	mine: boolean?, -- applied by the local player (a target's own effects)
	from: { string }?, -- source keys ("p<userId>" / "env")
}

local function timed(entry: Entry): boolean
	return entry.count == nil and not EffectRow.kind(entry.kind).lasting
end

-- The group of an entry: 1 my bad (target), 2 bad, 3 good.
local function group(entry: Entry, target: boolean): number
	if EffectRow.kind(entry.kind).good then
		return 3
	end
	return if target and entry.mine then 1 else 2
end

function EffectRow.order(list: { Entry }, target: boolean?): { Entry }
	local out = table.clone(list)
	local onTarget = target == true
	table.sort(out, function(a, b)
		local ga, gb = group(a, onTarget), group(b, onTarget)
		if ga ~= gb then
			return ga < gb
		end
		local ta, tb = timed(a), timed(b)
		if ta ~= tb then
			return ta
		end
		if ta and a.left ~= b.left then
			return a.left < b.left
		end
		return a.kind < b.kind
	end)
	return out
end

export type FitOptions = {
	width: number,
	bad: number, -- a bad icon's side
	good: number, -- a good icon's side
	gap: number,
	chip: number, -- the '+N' chip's (and the good counter's) width
	foldGood: boolean?, -- a phone: every good one goes into one counter chip (a single one keeps its icon)
	target: boolean?, -- big icons only for my bad ones; everyone else's are `good` px
	max: number?, -- at most this many icons (the row's pool)
}

export type Fit = {
	shown: { Entry }, -- in order
	sizes: { number }, -- each shown icon's side
	rest: { Entry }, -- behind the '+N' chip
	good: { Entry }, -- folded into the counter (foldGood)
	width: number, -- the row's width as laid out (icons, counter, chip)
}

-- The side of an entry's icon in a row.
function EffectRow.side(entry: Entry, opts: FitOptions): number
	if EffectRow.kind(entry.kind).good then
		return opts.good
	end
	if opts.target and not entry.mine then
		return opts.good
	end
	return opts.bad
end

-- `ordered` comes from EffectRow.order.
function EffectRow.fit(ordered: { Entry }, opts: FitOptions): Fit
	local candidates: { Entry } = {}
	local folded: { Entry } = {}
	for _, entry in ordered do
		if opts.foldGood and EffectRow.kind(entry.kind).good then
			table.insert(folded, entry)
		else
			table.insert(candidates, entry)
		end
	end
	if #folded == 1 then
		-- UI review 2: one good effect shows its own icon, a counter "1" says less in the same room
		table.insert(candidates, folded[1])
		folded = {}
	end
	local room = opts.width
	if #folded > 0 then
		room -= opts.chip + opts.gap
	end
	local total = 0
	for i, entry in candidates do
		total += EffectRow.side(entry, opts) + (if i > 1 then opts.gap else 0)
	end
	local shown: { Entry } = {}
	local sizes: { number } = {}
	local rest: { Entry } = {}
	local used = 0
	local most = opts.max or math.huge
	if total <= room and #candidates <= most then
		for _, entry in candidates do
			table.insert(shown, entry)
			table.insert(sizes, EffectRow.side(entry, opts))
		end
		used = total
	else
		local limit = room - opts.chip - opts.gap
		for _, entry in candidates do
			local side = EffectRow.side(entry, opts)
			local next = used + side + (if #shown > 0 then opts.gap else 0)
			if #rest == 0 and next <= limit and #shown < most then
				table.insert(shown, entry)
				table.insert(sizes, side)
				used = next
			else
				table.insert(rest, entry)
			end
		end
		used += (if #shown > 0 then opts.gap else 0) + opts.chip
	end
	if #folded > 0 then
		used += (if used > 0 then opts.gap else 0) + opts.chip
	end
	return { shown = shown, sizes = sizes, rest = rest, good = folded, width = used }
end

-- The dark wipe over an icon: the part of its time gone (0 new .. 1 ended); 0 for lasting ones, counters and unknown
-- totals.
function EffectRow.wipe(entry: Entry): number
	local total = entry.total
	if not timed(entry) or total == nil or total <= 0 then
		return 0
	end
	return math.clamp(1 - entry.left / total, 0, 1)
end

-- The seconds on an icon: "" until its last SECONDS_SHOWN, then whole seconds rounded up; a counter's "7/10".
-- `always` (the player's own row on PC): the time all along, whole minutes ("3m") from 100 s up.
function EffectRow.seconds(entry: Entry, always: boolean?): string
	local count = entry.count
	if count then
		return if entry.max then `{count}/{entry.max}` else tostring(count)
	end
	if not timed(entry) or (always ~= true and entry.left > EffectRow.SECONDS_SHOWN) then
		return ""
	end
	if entry.left >= 100 then
		return `{math.ceil(entry.left / 60)}m`
	end
	return tostring(math.max(1, math.ceil(entry.left)))
end

function EffectRow.flashing(entry: Entry): boolean
	return timed(entry) and entry.left <= EffectRow.FLASH
end

-- The stacks number in an icon's corner ("" when none shows).
function EffectRow.stacks(entry: Entry): string
	local stacks = entry.stacks
	if stacks == nil then
		return ""
	end
	if stacks > 1 or (EffectRow.kind(entry.kind).count and stacks >= 1) then
		return tostring(math.floor(stacks))
	end
	return ""
end

-- Whether a source key list holds the given player.
function EffectRow.mine(from: { string }?, userId: number): boolean
	if from == nil then
		return false
	end
	local key = `p{userId}`
	for _, k in from do
		if k == key then
			return true
		end
	end
	return false
end

-- ------------------------------------------------------------------------------------------------ long buffs

export type Long = {
	id: string, -- "blessing", "returning" or "elixir_<stat>"
	left: number,
	total: number,
}

-- The capsule's minutes "24m" (whole minutes rounded up), its last minute in seconds "45s".
EffectRow.LONG_SOON = 120 -- the capsule's caption brightens in the lead's last 2 minutes (no size pulse)

function EffectRow.longOrder(list: { Long }): { Long }
	local out: { Long } = {}
	for _, item in list do
		if item.left > 0 then
			table.insert(out, item)
		end
	end
	table.sort(out, function(a, b)
		local ba, bb = a.id == "blessing", b.id == "blessing"
		if ba ~= bb then
			return ba
		end
		if a.left ~= b.left then
			return a.left < b.left
		end
		return a.id < b.id
	end)
	return out
end

-- The ring's part still left (1 full .. 0 ended).
function EffectRow.longRing(item: Long): number
	if item.total <= 0 then
		return 0
	end
	return math.clamp(item.left / item.total, 0, 1)
end

-- (amount, unit): ("24", "m") or ("45", "s").
function EffectRow.longTime(left: number): (string, string)
	if left >= 60 then
		return tostring(math.ceil(left / 60)), "m"
	end
	return tostring(math.max(0, math.ceil(left))), "s"
end

return EffectRow
