--!strict
-- Audit lochy R01 "telegrafy" (owner 2026-12-15, WSPOLNE §4): a telegraph's RIM says what to do, its inside and its
-- particles say the element. One command ("cue") per attack, the same on the ground, on the cast bar and in the banner:
--   run        orange rim, 🏃: get out (every blow to dodge, bombs, the fissure)
--   tank       orange rim, 🛡: a blow at the tank (the tank takes it, the rest stand aside); no banner
--   line       orange rim, ↔: a wave or a wall runs along a lane, step off it
--   inside     orange rim and a BLUE safe centre, ◎: a ring with a safe centre, run in
--   jump       ⤒: a low ring wave, jump over it
--   still      orange rim, 🏃: the circle under a fighter who stood still too long (named "Don't stand still!")
--   together   GOLD rim, 👥: the shared circle, everyone in
--   spread     orange DASHED rim, ↗: a mark on a player, walk away from the group
--   interrupt  ⚔: a spell to break, hit the boss
--   lethal     white-black STRIPED rim, ☠: a lethal blow, jump out
-- Gold only for "together", blue only for safety, no dark red anywhere (owner's ban). Pure (Lune).
--   of(info)        the cue of a cast (Info: a "tele" event's mechanic / lethal / shape, the boss attack's target, the
--                   hazard pattern's emitter kinds)
--   rim(cue)        the rim's colour (hex), nil for the lethal stripes
--   icon(cue)       the one big symbol of the cue
--   banner(cue, i)  the banner's Localization key (nil = none)
--   isTank(def, a)  a boss attack aimed at the tank (target "threat")

local Config = require("../Config")

local TelegraphCue = {}

export type Cue = "run" | "tank" | "line" | "inside" | "jump" | "still" | "together" | "spread" | "interrupt" | "lethal"

export type Info = {
	mechanic: string?, -- "avoid" | "split" | "mark" | "channel" | nil
	lethal: boolean?,
	shape: string?, -- the area's shape ("ring" = a safe centre)
	tank: boolean?, -- a boss attack at the tank
	still: boolean?, -- the standing-still circle
	kinds: { string }?, -- a hazard pattern's emitter kinds (Logic/Hazards Kind)
	low: boolean?, -- a hazard ring that can be jumped over
	big: boolean?, -- a big hazard pattern / blow
	regular: boolean?, -- a monster's regular shot: no cue banner
}

-- R02b (owner 2026-12-16: no colour emoji): plain glyphs; ART names the hudicons picture drawn over a glyph (the boss
-- cast bar) once its sheet loads.
TelegraphCue.ICONS = table.freeze({
	run = "»",
	tank = "⬢",
	line = "↔",
	inside = "◎",
	jump = "↑",
	still = "»",
	together = "∴",
	spread = "↗",
	interrupt = "×",
	lethal = "!",
} :: { [Cue]: string })

local function has(list: { string }?, kind: string): boolean
	return list ~= nil and table.find(list, kind) ~= nil
end

function TelegraphCue.of(info: Info): Cue
	local m = info.mechanic
	if m == "channel" then
		return "interrupt"
	elseif m == "split" then
		return "together"
	elseif m == "mark" then
		return "spread"
	elseif info.lethal then
		return "lethal"
	elseif info.still then
		return "still"
	elseif info.shape == "ring" then
		return "inside"
	elseif info.tank then
		return "tank"
	end
	local kinds = info.kinds
	if has(kinds, "ring") and info.low then
		return "jump"
	elseif has(kinds, "wave") or has(kinds, "sweep") then
		return "line"
	end
	return "run"
end

function TelegraphCue.rim(cue: Cue): string?
	local colors = Config.Telegraph.cue
	if cue == "lethal" then
		return nil
	elseif cue == "together" then
		return colors.together
	end
	return colors.run
end

-- The cast bar's and the banner's colour: the rim's, white for the lethal stripes.
function TelegraphCue.color(cue: Cue): string
	return TelegraphCue.rim(cue) or Config.Telegraph.cue.stripes[1]
end

function TelegraphCue.icon(cue: Cue): string
	return TelegraphCue.ICONS[cue]
end

TelegraphCue.ART = table.freeze({
	run = "cue_run",
	still = "cue_run",
	together = "cue_together",
	tank = "sk_shield",
	inside = "target",
	jump = "jump",
	interrupt = "attack",
	lethal = "crest_undead",
} :: { [Cue]: string })

-- The hudicons name (Logic/UiArt.hudIcon) of a cue's picture, nil for a cue that keeps its glyph.
function TelegraphCue.art(cue: Cue): string?
	return TelegraphCue.ART[cue]
end

function TelegraphCue.banner(cue: Cue, info: Info): string?
	if info.regular then
		return nil
	end
	if cue == "lethal" then
		return "boss.cast.lethal"
	elseif cue == "inside" then
		return "boss.cast.inside"
	elseif cue == "jump" then
		return "boss.cast.jump"
	elseif cue == "still" then
		return "boss.cast.still"
	elseif cue == "line" then
		return if info.big or info.mechanic == "avoid" then "boss.cast.line" else nil
	elseif cue == "run" then
		if info.mechanic == "avoid" or (info.big and has(info.kinds, "lob")) then
			return "boss.cast.avoid"
		elseif info.big then
			return "boss.cast.dodge"
		end
	end
	-- tank, together, spread, interrupt: the tank takes it / the party mechanics announce themselves
	return nil
end

function TelegraphCue.isTank(def: { attacks: { any } }?, attackId: string?): boolean
	if not def or not attackId then
		return false
	end
	for _, attack in def.attacks do
		if attack.id == attackId then
			return attack.target == "threat"
		end
	end
	return false
end

-- The emitter kinds of a hazard pattern and whether a ring of it is low (Info.kinds / Info.low).
function TelegraphCue.kindsOf(pattern: { emitters: { any } }?): ({ string }, boolean)
	local kinds: { string } = {}
	local low = false
	if pattern then
		for _, e in pattern.emitters do
			if not table.find(kinds, e.kind) then
				table.insert(kinds, e.kind)
			end
			if e.kind == "ring" and e.low then
				low = true
			end
		end
	end
	return kinds, low
end

-- 2026-12-28: a ColorSequence and a NumberSequence take 20 keypoints; a band is two of them, so a rim has at most 5 pairs
-- (8 and 10 raised an error and the whole circle of a lethal blow stayed unseen).
TelegraphCue.MAX_PAIRS = 5

-- The hard bands of a rim's gradient: { from, to, odd } for every band, `count` pairs of them.
function TelegraphCue.bands(count: number): { { from: number, to: number, odd: boolean } }
	local n = math.clamp(math.floor(count), 1, TelegraphCue.MAX_PAIRS) * 2
	local out = {}
	for i = 1, n do
		table.insert(out, { from = if i == 1 then 0 else (i - 1) / n + 1e-3, to = i / n, odd = i % 2 == 1 })
	end
	return out
end

return TelegraphCue
