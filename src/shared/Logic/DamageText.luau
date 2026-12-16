--!strict
-- Floating combat numbers (S29): what a "dmg" / "heal" CombatFx event says and how it looks, who may see it
-- (setting "Damage numbers"), and where it flies so numbers of one target do not overlap. Pure: the client
-- (CombatFxController) draws the result.
--
-- Event fields (CombatService): k ("dmg" | "heal"), e (target entity), s (attacker / healer entity), a (amount),
-- c (crit), d (dodged), ab (absorbed by a shield in full), im (immune), dot + el (damage over time and its
-- element), hot (heal over time), sk (skill id), mi (missed, S61), bl (blocked, S64; d is true too), ev (S162e: the
-- monster evades, Logic/Pursuit: immune on its way home).
-- walka-C (owner 2026-12-15, "good or bad for me"): what saved me (my dodge, my block, a monster's miss on me, a shield
-- that took it all) is "guard" (one light blue); my dodged / missed blow is the grey "dodge"; a party member's damage
-- is "ally" (dim red); `sh` (the part a shield soaked) adds "(🛡120)"; `th` (thorns) marks the number with a spike; a
-- critical heal says "+1 240!" with the crit's pop; merged hits count their blows ("1 240 ×5").

local DamageNumbers = require("../Data/DamageNumbers")
local Format = require("../Util/Format")
local Locale = require("../Util/Locale")

export type Result = {
	text: string,
	style: string, -- key of DamageNumbers.styles ("none": nothing to draw)
	crit: boolean,
	element: string?, -- DoT ticks: their element (the colour)
	amount: number,
}

export type Mode = "all" | "mine" | "off"

-- walka-C: entity ids of the viewer's party members (their damage taken shows as "ally").
export type Allies = { [string]: boolean }

local DamageText = {}

-- Shown before "Absorbed".
DamageText.SHIELD_ICON = "⬢"
-- walka-C: marks a thorns number (damage the attacker took back).
DamageText.THORNS_ICON = "※"

-- Damage-over-time effects -> element of their numbers.
local DOT_ELEMENT: { [string]: string } = {
	burn = "fire",
	poison = "poison",
	bleed = "bleed",
}

function DamageText.dotElement(effectKind: string): string
	return DOT_ELEMENT[effectKind] or effectKind
end

local function attackerOf(event: { [string]: any }): string?
	local s = event.s
	if type(s) == "string" then
		return s
	end
	-- S28 events carried the attacker as `by`.
	return if type(event.by) == "string" then event.by else nil
end

-- Formats one event for the viewer whose entity id is `myEntityId` (nil: not in the world); `allies` (walka-C) are the
-- viewer's party members.
function DamageText.format(event: { [string]: any }, myEntityId: string?, lang: string?, allies: Allies?): Result
	local amount = math.max(0, math.floor(tonumber(event.a) or 0))
	local crit = event.c == true
	local target = if type(event.e) == "string" then event.e else nil
	local attacker = attackerOf(event)
	local received = myEntityId ~= nil and target == myEntityId
	local mine = myEntityId ~= nil and attacker == myEntityId
	local ally = not received and target ~= nil and allies ~= nil and allies[target] == true

	if event.k == "heal" then
		if amount <= 0 then
			return { text = "", style = "none", crit = false, amount = 0 }
		end
		if crit and not event.hot then
			return { text = `+{Format.number(amount)}!`, style = "healCrit", crit = true, amount = amount }
		end
		return {
			text = `+{Format.number(amount)}`,
			style = if event.hot then "hot" else "heal",
			crit = false,
			amount = amount,
		}
	end

	-- what stopped the blow: light blue when it saved me, grey when my own blow came to nothing
	local saved = if received then "guard" else "dodge"
	if event.bl then
		return { text = Locale.T("combat.blocked", nil, lang), style = saved, crit = false, amount = 0 }
	end
	if event.mi then
		return { text = Locale.T("combat.miss", nil, lang), style = saved, crit = false, amount = 0 }
	end
	if event.d then
		return { text = Locale.T("combat.dodge", nil, lang), style = saved, crit = false, amount = 0 }
	end
	if event.ev then
		return { text = Locale.T("combat.evade", nil, lang), style = "immune", crit = false, amount = 0 }
	end
	if event.im then
		return { text = Locale.T("combat.immune", nil, lang), style = "immune", crit = false, amount = 0 }
	end
	if event.ab then
		return {
			text = `{DamageText.SHIELD_ICON} {Locale.T("combat.absorbed", nil, lang)}`,
			style = if received then "guard" else "absorbed",
			crit = false,
			amount = 0,
		}
	end
	if amount <= 0 then
		return { text = "", style = "none", crit = false, amount = 0 }
	end
	local number = Format.number(amount)
	if event.dot then
		return {
			text = number,
			style = "dot",
			crit = false,
			element = if type(event.el) == "string" then event.el else nil,
			amount = amount,
		}
	end
	local soaked = math.floor(tonumber(event.sh) or 0)
	local suffix = if soaked > 0 then ` ({DamageText.SHIELD_ICON}{Format.number(soaked)})` else ""
	local prefix = if event.th then DamageText.THORNS_ICON else ""
	local base = if received then "received" elseif ally then "ally" elseif mine then "mine" else "other"
	if crit then
		return {
			text = Locale.T("combat.crit", { amount = prefix .. number }, lang) .. suffix,
			style = if ally then "ally" else base .. "Crit",
			crit = true,
			amount = amount,
		}
	end
	return { text = prefix .. number .. suffix, style = base, crit = false, amount = amount }
end

-- Text of a number that collected merged hits (fast attacks); walka-C: "×5" when it holds more than one blow.
function DamageText.sumText(style: string, sum: number, hits: number?): string
	local number = Format.number(math.max(0, math.floor(sum)))
	local text = if style == "heal" or style == "hot" then `+{number}` else number
	local count = math.floor(hits or 1)
	return if count > 1 then `{text} ×{count}` else text
end

-- Effective setting: settings.dmgMode, or the old switch (S01–S28 `dmgNumbers = false` means "off").
function DamageText.mode(settings: { [string]: any }?): Mode
	if type(settings) ~= "table" then
		return "all"
	end
	local mode = settings.dmgMode
	if mode == "all" or mode == "mine" or mode == "off" then
		return mode
	end
	return if settings.dmgNumbers == false then "off" else "all"
end

-- walka-C (SPOJNE 11): "all" turns into "mine" by itself while at least `crowdPlayers` other players stand near (a
-- world boss, an Invasion): the strangers' numbers vanish, mine and those on me stay.
function DamageText.effective(mode: Mode, nearbyPlayers: number, config: typeof(DamageNumbers)?): Mode
	local cfg = config or DamageNumbers
	if mode == "all" and nearbyPlayers >= cfg.crowdPlayers then
		return "mine"
	end
	return mode
end

-- Whether the viewer draws the number of this event under `mode`.
function DamageText.visible(event: { [string]: any }, myEntityId: string?, mode: Mode): boolean
	if mode == "off" then
		return false
	end
	if mode == "all" then
		return true
	end
	if myEntityId == nil then
		return false
	end
	return event.e == myEntityId or attackerOf(event) == myEntityId
end

-- Stacking ----------------------------------------------------------------------------------------------------
-- Every number of a target takes the lowest free slot (slot n starts n * stackStep studs higher), at most
-- maxPerTarget fly at once (the oldest gives way), and above mergeRate numbers per second new hits of a
-- mergeable style add to the newest number of that style.

export type Placement = {
	action: "new" | "merge",
	id: number, -- the new number, or the one that takes the merged hit
	slot: number, -- 0-based
	sum: number, -- merged: the total now shown
	hits: number, -- walka-C: blows the number holds (1 for a new one)
	evict: number?, -- new: id of the number that has to vanish first (target full)
}

type Entry = { id: number, slot: number, born: number, style: string, sum: number, hits: number }
type Target = { entries: { Entry }, times: { number } }

export type Stack = {
	add: (self: Stack, targetId: string, now: number, style: string, amount: number) -> Placement,
	release: (self: Stack, targetId: string, id: number) -> (),
	count: (self: Stack, targetId: string, now: number) -> number,
	clear: (self: Stack) -> (),
	-- walka-C: at most this many numbers per target from now on (a phone: fewer; nil = the config's)
	setLimit: (self: Stack, limit: number?) -> (),
}

function DamageText.newStack(config: typeof(DamageNumbers)?): Stack
	local cfg = config or DamageNumbers
	local targets: { [string]: Target } = {}
	local nextId = 0
	local limit: number = cfg.maxPerTarget

	local function prune(t: Target, now: number)
		for i = #t.entries, 1, -1 do
			if now - t.entries[i].born >= cfg.lifetime then
				table.remove(t.entries, i)
			end
		end
		for i = #t.times, 1, -1 do
			if now - t.times[i] > cfg.rateWindow then
				table.remove(t.times, i)
			end
		end
	end

	local stack = {} :: Stack

	function stack.add(_self: Stack, targetId: string, now: number, style: string, amount: number): Placement
		local t = targets[targetId]
		if not t then
			t = { entries = {}, times = {} }
			targets[targetId] = t
		end
		prune(t, now)
		table.insert(t.times, now)
		local styleDef = cfg.styles[style]
		if styleDef and styleDef.mergeable and #t.times > cfg.mergeRate then
			local newest: Entry? = nil
			for _, entry in t.entries do
				if
					entry.style == style
					and now - entry.born <= cfg.mergeAge
					and (newest == nil or entry.born > newest.born)
				then
					newest = entry
				end
			end
			if newest then
				newest.sum += amount
				newest.hits += 1
				return { action = "merge", id = newest.id, slot = newest.slot, sum = newest.sum, hits = newest.hits }
			end
		end
		local evict: number? = nil
		while #t.entries >= limit do
			local oldestIndex = 1
			for i, entry in t.entries do
				if entry.born < t.entries[oldestIndex].born then
					oldestIndex = i
				end
			end
			-- the newest eviction is reported; older ones (a lowered limit) simply leave the stack
			evict = t.entries[oldestIndex].id
			table.remove(t.entries, oldestIndex)
		end
		local used: { [number]: boolean } = {}
		for _, entry in t.entries do
			used[entry.slot] = true
		end
		local slot = 0
		while used[slot] do
			slot += 1
		end
		nextId += 1
		table.insert(t.entries, { id = nextId, slot = slot, born = now, style = style, sum = amount, hits = 1 })
		return { action = "new", id = nextId, slot = slot, sum = amount, hits = 1, evict = evict }
	end

	function stack.release(_self: Stack, targetId: string, id: number)
		local t = targets[targetId]
		if not t then
			return
		end
		for i, entry in t.entries do
			if entry.id == id then
				table.remove(t.entries, i)
				break
			end
		end
		-- Nothing in the air: forget the target (its rate starts over, which is right when the numbers stopped).
		if #t.entries == 0 then
			targets[targetId] = nil
		end
	end

	function stack.count(_self: Stack, targetId: string, now: number): number
		local t = targets[targetId]
		if not t then
			return 0
		end
		prune(t, now)
		return #t.entries
	end

	function stack.clear(_self: Stack)
		table.clear(targets)
	end

	function stack.setLimit(_self: Stack, value: number?)
		limit = math.max(1, math.floor(value or cfg.maxPerTarget))
	end

	return stack
end

return DamageText
