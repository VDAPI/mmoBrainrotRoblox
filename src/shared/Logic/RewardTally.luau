--!strict
-- walka-C (owner 2026-12-15, audit walka-liczby P1): the rewards of kills that come close together add up into one line
-- over the EXP bar ("+480 EXP · +42 zł ×4") instead of a gold text over the head per kill. A reward within `window`
-- seconds of the previous one joins its batch; a later one starts a new batch. Zero parts are left out (never
-- "+0 zł"). Pure: CombatFxController feeds it, Hud/RewardTicker draws the text.

local Format = require("../Util/Format")
local Locale = require("../Util/Locale")

local RewardTally = {}

-- Seconds between two rewards of one batch, and how long the line stays after the last reward.
RewardTally.WINDOW = 1.5
RewardTally.HOLD = 2.5

export type Tally = {
	exp: number,
	gold: number,
	marks: number,
	kills: number,
	last: number, -- time of the last reward (-inf: nothing yet)
}

function RewardTally.new(): Tally
	return { exp = 0, gold = 0, marks = 0, kills = 0, last = -math.huge }
end

local function whole(value: any): number
	local n = tonumber(value) or 0
	return if n == n and n > 0 then math.floor(n) else 0
end

-- Adds one reward at `now`. Returns true when it started a new batch (the line pops in), false when it joined one.
function RewardTally.add(tally: Tally, now: number, exp: any, gold: any, marks: any, window: number?): boolean
	local fresh = now - tally.last > (window or RewardTally.WINDOW)
	if fresh then
		tally.exp, tally.gold, tally.marks, tally.kills = 0, 0, 0, 0
	end
	tally.exp += whole(exp)
	tally.gold += whole(gold)
	tally.marks += whole(marks)
	tally.kills += 1
	tally.last = now
	return fresh
end

-- Whether the line still shows at `now`.
function RewardTally.visible(tally: Tally, now: number, hold: number?): boolean
	return tally.kills > 0 and now - tally.last <= (hold or RewardTally.HOLD)
end

-- "+480 EXP · +42 zł ×4"; "" when the batch holds nothing to show.
function RewardTally.text(tally: Tally, lang: string?): string
	local parts = {}
	if tally.exp > 0 then
		table.insert(parts, Locale.T("combat.tally.exp", { n = Format.number(tally.exp) }, lang))
	end
	if tally.gold > 0 then
		table.insert(parts, Locale.T("combat.tally.gold", { n = Format.number(tally.gold) }, lang))
	end
	if tally.marks > 0 then
		table.insert(parts, Locale.T("combat.tally.marks", { n = Format.number(tally.marks) }, lang))
	end
	if #parts == 0 then
		return ""
	end
	local text = table.concat(parts, " · ")
	if tally.kills > 1 then
		text ..= " " .. Locale.T("combat.tally.times", { n = tally.kills }, lang)
	end
	return text
end

return RewardTally
