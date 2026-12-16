--!strict
-- Folded groups of the quest tracker (owner 2026-10-21: the tracker took ~40 % of the screen height). The tracker lists
-- its entries in groups under a header with an arrow (quests, hunting contracts, daily, weekly, achievements; "all" =
-- the whole tracker); a click folds or unfolds a group. The state is an account setting
-- (`account.settings.trackerFold`, SetSetting "trackerFold"): group id -> folded, only for the groups the player
-- clicked; the others follow DEFAULTS. Pure (Lune): tests/trackerfold.spec.

local TrackerFold = {}

-- UI plan phase 3: "e2", the Elite II timers (Hud/Elite2Timer), open by default (it shows only while a timer runs)
-- Audit R01 P1: "feast", the guild's running feasts in the Timers panel, open by default too
-- 2026-12-15 turniej_wdr (audit P3): "tourney", the Champion's Tournament line of the timers panel, open by default
-- Audit R01 P1 (world events): "events", the calendar of the Timers panel, folded by default (its header carries the
-- nearest event)
-- Q-cele (2026-12-15): "extras", the tracker's one folding line of the hunting contracts and the tracked achievements
-- ("Łowy 2 · Osiągnięcia 1"), folded by default; "contracts" and "ach" stay known (saved settings) but unused there
-- Owner 2026-12-16 after testing R02 ("I cannot fold the daily contracts, the board opens"): "dailies", the open
-- contracts under the line of Hud/DailyPanel, open by default (its header folds them, a button of its own opens the board)
TrackerFold.GROUPS = table.freeze({
	"all",
	"quests",
	"contracts",
	"daily",
	"weekly",
	"ach",
	"e2",
	"feast",
	"tourney",
	"events",
	"extras",
	"dailies",
})

-- Folded until the player opens them (each header carries its progress): UI plan phase 1 (owner 2026-10-31, too much
-- on one screen) folds the hunting contracts, the daily and weekly sets and the tracked achievements, so only the
-- quests stand open; a group the player once folded or opened keeps the saved choice.
TrackerFold.DEFAULTS = table.freeze(
	{ contracts = true, daily = true, weekly = true, ach = true, events = true, extras = true } :: { [string]: boolean }
)

local KNOWN: { [string]: boolean } = {}
for _, id in TrackerFold.GROUPS do
	KNOWN[id] = true
end

-- Whether `group` is folded under the saved setting (anything else than a table reads as no setting).
function TrackerFold.isFolded(saved: any, group: string): boolean
	local value = if type(saved) == "table" then saved[group] else nil
	if type(value) == "boolean" then
		return value
	end
	return TrackerFold.DEFAULTS[group] == true
end

-- A new setting with `group` folded or not; unknown groups and values equal to the default are dropped.
function TrackerFold.with(saved: any, group: string, folded: boolean): { [string]: boolean }
	local out: { [string]: boolean } = {}
	for _, id in TrackerFold.GROUPS do
		local value = if id == group then folded else TrackerFold.isFolded(saved, id)
		if value ~= (TrackerFold.DEFAULTS[id] == true) then
			out[id] = value
		end
	end
	return out
end

-- Two settings fold the same groups.
function TrackerFold.same(a: any, b: any): boolean
	for _, id in TrackerFold.GROUPS do
		if TrackerFold.isFolded(a, id) ~= TrackerFold.isFolded(b, id) then
			return false
		end
	end
	return true
end

-- Server validator of the setting: a table of known group ids to booleans.
function TrackerFold.valid(value: any): boolean
	if type(value) ~= "table" then
		return false
	end
	for key, folded in value do
		if type(key) ~= "string" or not KNOWN[key] or type(folded) ~= "boolean" then
			return false
		end
	end
	return true
end

return TrackerFold
