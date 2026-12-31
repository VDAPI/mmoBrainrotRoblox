--!strict
-- HUD R02 hud.cel (P13, audit P1-P6): the pure parts of the target frame (Hud/TargetFrame), the dungeon boss bar
-- (Components/BossBar) and the cast line (Components/CastLine). Pure (Lune).
--   frame(w, h)                 the rows of a target frame of that size: the medallion, the name row, the HP bar and
--                               the cast line; a low frame (the add frame under the boss bar, h < LOW_H) has a small
--                               medallion and the cast line over its name row
--   more, aggroMax              the Elite's "More" and the fought one's name share a full frame's cast row
--   bossBar(w, h)               the boss bar's parts: the boss medallion (left), the enrage clock (right), the plate
--                               between them and its rows (name, HP, cast line), the hard limit's line under the clock
--   rank(variant, player, hostile, locked)   the frame's rank: normal | elite | elite2 | boss | pvp | locked
--   tagKey(rank)                the rank's small plaque by the name (nil: none)
--   far(distance)               the distance shows only past FAR (the longest basic attack reach)
--   phaseMarks(thresholds, hp)  the phase thresholds on the boss's HP bar: passed ones dark, the next one bright
--   clock(boss, now)            the enrage clock: the time to the enrage, then to the first fury pulse, then the pulses
--                               and the time to the next one
--   warn(seconds)               the colour step of a running-out time (danger <= 60 s, warn <= 180 s)
--   castShare(cast, now)        the cast line's fill (0..1) and the seconds left: the time gone of a cast, the damage
--                               share dealt of a channel to break

local Combat = require("../Data/Combat")

local TargetHud = {}

export type Box = { x: number, y: number, w: number, h: number }

-- A frame lower than this is the low add frame (Logic/HudZones.ADD_FRAME, 38 tall).
TargetHud.LOW_H = 50
-- The medallion's largest side in a frame, and the rows of a full frame top down (name, HP bar, cast line) with GAP
-- between them; at 66 tall (Logic/HudZones.FRAME_PC.target) they fill it.
TargetHud.MEDAL_MAX = 64
TargetHud.NAME_H = 20
TargetHud.NAME2_H = 38 -- a name in two lines of Caption (the display face is 1.26 tall)
TargetHud.BAR_H = 17
TargetHud.CAST_H = 16
TargetHud.GAP = 3
-- The low frame: the name row and the HP bar.
TargetHud.LOW_NAME_H = 16
TargetHud.LOW_BAR_H = 15
-- Lower still (a phone's line under the boss strip, Logic/PhoneHud.BOSS.target): one row: the medallion, the level, the
-- name, the HP bar (LINE_BAR of the width between the two limits) and, in a wide one, the share after the bar.
TargetHud.LINE_H = 36
TargetHud.LINE_LEVEL = 20
TargetHud.LINE_BAR = 0.26
TargetHud.LINE_BAR_MIN, TargetHud.LINE_BAR_MAX = 80, 108
TargetHud.LINE_SHARE = 32
TargetHud.LINE_WIDE = 350
-- The boss bar: the medallions' sides, the plate's inset from the bar's top, the rows on it.
TargetHud.BOSS_MEDAL = 72
TargetHud.BOSS_CLOCK = 56
TargetHud.BOSS_PLATE_TOP = 12
TargetHud.BOSS_PLATE_IDLE = 54 -- the plate's height while the boss casts nothing (UI review 2: no empty row)
TargetHud.BOSS_NAME_H = 20
TargetHud.BOSS_BAR_H = 20
TargetHud.BOSS_CAST_H = 16
TargetHud.LIMIT_H = 16
-- Past this many studs the frame writes the distance (red): the longest basic attack's reach (Data/Combat).
TargetHud.FAR = Combat.rangedRange + Combat.rangeTolerance
-- A running-out time: red at or under DANGER s, yellow at or under WARN s (the boss bar's time left before R02).
TargetHud.DANGER = 60
TargetHud.WARN = 180

local function box(x: number, y: number, w: number, h: number): Box
	return { x = x, y = y, w = math.max(0, w), h = math.max(0, h) }
end

export type FrameLayout = {
	low: boolean,
	medal: Box,
	plaque: boolean, -- the level's plaque under the medallion (a low frame writes the level after the name)
	name: Box,
	bar: Box,
	cast: Box,
	level: Box?, -- one row: the level after the medallion
	share: Box?, -- one wide row: the HP share after the bar (on the bar otherwise)
}

-- `longName`: the name needs a second line; only a tall frame (a phone's) has the room, a lower one keeps one line.
function TargetHud.frame(w: number, h: number, longName: boolean?): FrameLayout
	if h < TargetHud.LOW_H then
		local side = math.max(0, h - 4)
		local x = 2 + side + 6
		local cw = w - x - 6
		if h < TargetHud.LINE_H then
			local levelX = 2 + side + 4
			local nameX = levelX + TargetHud.LINE_LEVEL + 2
			local barW = math.clamp(math.floor(w * TargetHud.LINE_BAR), TargetHud.LINE_BAR_MIN, TargetHud.LINE_BAR_MAX)
			local shareW = if w >= TargetHud.LINE_WIDE then TargetHud.LINE_SHARE else 0
			local barX = x + cw - shareW - barW
			local rowY = math.floor((h - TargetHud.NAME_H) / 2)
			local name = box(nameX, rowY, barX - 6 - nameX, TargetHud.NAME_H)
			return {
				low = true,
				medal = box(2, 2, side, side),
				plaque = false,
				name = name,
				bar = box(barX, math.floor((h - TargetHud.BAR_H) / 2), barW, TargetHud.BAR_H),
				cast = name,
				level = box(levelX, rowY, TargetHud.LINE_LEVEL, TargetHud.NAME_H),
				share = if shareW > 0 then box(barX + barW, rowY, shareW, TargetHud.NAME_H) else nil,
			}
		end
		return {
			low = true,
			medal = box(2, 2, side, side),
			plaque = false,
			name = box(x, 2, cw, TargetHud.LOW_NAME_H),
			bar = box(x, h - 2 - TargetHud.LOW_BAR_H, cw, TargetHud.LOW_BAR_H),
			cast = box(x, 2, cw, TargetHud.LOW_NAME_H),
		}
	end
	-- at most a quarter of the width, so a phone's narrow frame keeps room for the name
	local side = math.min(h - 8, TargetHud.MEDAL_MAX, math.floor(w / 4))
	local mx = 4
	local x = mx + side + 8
	local cw = w - x - 8
	local rest = TargetHud.BAR_H + TargetHud.CAST_H + 2 * TargetHud.GAP
	local nameH = if longName and h >= TargetHud.NAME2_H + rest then TargetHud.NAME2_H else TargetHud.NAME_H
	local rows = nameH + rest
	local top = math.max(1, math.floor((h - rows) / 2))
	local barTop = top + nameH + TargetHud.GAP
	return {
		low = false,
		-- the medallion a little over the middle: its level plaque hangs on its bottom rim
		medal = box(mx, math.max(2, math.floor((h - side) / 2) - 2), side, side),
		plaque = true,
		name = box(x, top, cw, nameH),
		bar = box(x, barTop, cw, TargetHud.BAR_H),
		cast = box(x, barTop + TargetHud.BAR_H + TargetHud.GAP, cw, TargetHud.CAST_H),
	}
end

-- The Elite's "More" (text `textW` wide, 0: none) on the left of a full frame's cast row; the swords and the name of who
-- the monster fights stand on its right, at most `aggroMax` wide.
function TargetHud.more(layout: FrameLayout, textW: number): Box
	local c = layout.cast
	return box(c.x, c.y, if layout.low then 0 else math.min(textW, c.w), c.h)
end

function TargetHud.aggroMax(layout: FrameLayout, more: Box): number
	return math.max(0, layout.cast.w - (if more.w > 0 then more.w + 8 else 0))
end

export type BossLayout = {
	medal: Box,
	clock: Box,
	plate: Box,
	name: Box,
	bar: Box,
	cast: Box,
	limit: Box,
}

function TargetHud.bossBar(w: number, h: number): BossLayout
	local medal = math.min(TargetHud.BOSS_MEDAL, h)
	local clock = math.min(TargetHud.BOSS_CLOCK, h)
	local top = TargetHud.BOSS_PLATE_TOP
	-- the plate starts under the medallions' middles, so they sit on its ends
	local plate = box(medal / 2, top, w - medal / 2 - clock / 2, math.min(h - top, 70))
	local x = medal + 8
	local cw = w - x - clock - 8
	local nameTop = top + 4
	local barTop = nameTop + TargetHud.BOSS_NAME_H + 3
	local clockBox = box(w - clock, math.floor((h - clock) / 2) - 6, clock, clock)
	return {
		medal = box(0, math.floor((h - medal) / 2), medal, medal),
		clock = clockBox,
		plate = plate,
		name = box(x, nameTop, cw, TargetHud.BOSS_NAME_H),
		bar = box(x, barTop, cw, TargetHud.BOSS_BAR_H),
		cast = box(x, barTop + TargetHud.BOSS_BAR_H + 3, cw, TargetHud.BOSS_CAST_H),
		limit = box(w - 120, clockBox.y + clock + 2, 120, TargetHud.LIMIT_H),
	}
end

export type Rank = "normal" | "elite" | "elite2" | "boss" | "pvp" | "locked"

-- `hostile`: another player that may be attacked now (the PvP rules); `locked`: a monster over the player's level cap.
function TargetHud.rank(variant: string?, player: boolean, hostile: boolean, locked: boolean): Rank
	if locked then
		return "locked"
	end
	if player then
		return if hostile then "pvp" else "normal"
	end
	if variant == "elite" or variant == "elite2" or variant == "boss" then
		return variant
	end
	return "normal"
end

local TAGS: { [string]: string } = {
	elite = "hud.target.rank.elite",
	elite2 = "hud.target.rank.elite2",
	boss = "hud.target.rank.boss",
	pvp = "hud.target.rank.pvp",
}

function TargetHud.tagKey(rank: Rank): string?
	return TAGS[rank]
end

function TargetHud.far(distance: number): boolean
	return distance > TargetHud.FAR
end

export type Mark = { at: number, passed: boolean, next: boolean }

-- `thresholds`: Data/Bosses phases (HP shares, e.g. { 0.7, 0.35 }); `hp`: the HP share now.
function TargetHud.phaseMarks(thresholds: { number }, hp: number): { Mark }
	local marks: { Mark } = {}
	for _, at in thresholds do
		table.insert(marks, { at = at, passed = hp <= at, next = false })
	end
	-- the next threshold is the highest one not passed yet (thresholds may come in any order)
	local best: Mark? = nil
	for _, mark in marks do
		if not mark.passed and (best == nil or mark.at > best.at) then
			best = mark
		end
	end
	if best then
		best.next = true
	end
	return marks
end

export type Clock = {
	mode: "enrage" | "fury" | "pulse" | "none",
	seconds: number,
	pulses: number,
}

-- `boss`: the state branch `boss` (DungeonService.publish): enrageAt, enraged, furyPulses, nextFury in server time.
function TargetHud.clock(boss: any, now: number): Clock
	if type(boss) ~= "table" then
		return { mode = "none", seconds = 0, pulses = 0 }
	end
	local pulses = tonumber(boss.furyPulses) or 0
	local nextFury = tonumber(boss.nextFury)
	if pulses > 0 then
		return { mode = "pulse", seconds = if nextFury then math.max(0, nextFury - now) else 0, pulses = pulses }
	end
	if boss.enraged then
		if nextFury then
			return { mode = "fury", seconds = math.max(0, nextFury - now), pulses = 0 }
		end
		return { mode = "none", seconds = 0, pulses = 0 }
	end
	local enrageAt = tonumber(boss.enrageAt)
	if enrageAt then
		return { mode = "enrage", seconds = math.max(0, enrageAt - now), pulses = 0 }
	end
	return { mode = "none", seconds = 0, pulses = 0 }
end

function TargetHud.warn(seconds: number): "danger" | "warn" | "none"
	if seconds <= TargetHud.DANGER then
		return "danger"
	end
	if seconds <= TargetHud.WARN then
		return "warn"
	end
	return "none"
end

-- `cast`: { start, seconds } (a cast, clock seconds) or { endsAt, need, done } (a channel to break, server time);
-- `now` in the cast's clock.
function TargetHud.castShare(cast: any, now: number): (number, number)
	if type(cast) ~= "table" then
		return 0, 0
	end
	local need = tonumber(cast.need)
	if need then
		local left = math.max(0, (tonumber(cast.endsAt) or 0) - now)
		return math.clamp((tonumber(cast.done) or 0) / math.max(1e-9, need), 0, 1), left
	end
	local start = tonumber(cast.start) or now
	local seconds = math.max(1e-9, tonumber(cast.seconds) or 1)
	local gone = math.clamp((now - start) / seconds, 0, 1)
	return gone, math.max(0, start + seconds - now)
end

return TargetHud
