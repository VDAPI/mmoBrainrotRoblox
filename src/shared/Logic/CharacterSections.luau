--!strict
-- The backpack window's sections (owner 2026-11-10: the tabs of UI plan phase 3 are gone; the equipment, the backpack
-- and the statistics stand in one window again, as before 2026-10-31, and what is secondary folds under one header:
-- UI/Components/Section, Logic/SectionFold). Pure; tested in tests/charactersections.spec.luau.
--   "charStats": stat points and the derived statistics, open by default; folded, one line: the free points;
--   "charSets": the build sets and the title, only once one of them means something; folded, one line: the active set
--     and the worn title.
-- The columns follow the screen on touch (`columns`): three on a wide tablet, two on a phone (the statistics under the
-- equipment), the stat rows on two lines in a narrow column.
-- A build set means something from Progression.freeRespecLevel (below it a node refund is free, so a second set gives
-- nothing), or when the second set is the active one (never hide what the player uses). A title means something once
-- one is unlocked (UI plan phase 3, Studio review 2026-10-31).

local Progression = require("../Data/Progression")
local Stats = require("../Data/Stats")

local CharacterSections = {}

CharacterSections.SETS_LEVEL = Progression.freeRespecLevel

function CharacterSections.setsShown(level: number?, buildSlot: number?): boolean
	return (level or 1) >= CharacterSections.SETS_LEVEL or buildSlot == 2
end

-- powroty/tytuly 2026-12-15: `titles` = the titles of the catalog (every title the character can wear, locked ones
-- too), so the picker shows from the start; it was the unlocked count.
function CharacterSections.titlesShown(titles: number): boolean
	return titles > 0
end

-- The title key of the sets and title section: what it holds right now (nil: the section does not show).
function CharacterSections.setsLabel(sets: boolean, titles: boolean): string?
	if sets and titles then
		return "character.section.setsTitle"
	elseif sets then
		return "character.section.sets"
	elseif titles then
		return "character.section.title"
	end
	return nil
end

-- The folded statistics' badge: the free stat points, nil without any (the header stays bare).
function CharacterSections.pointsBadge(statPoints: number?): number?
	if statPoints and statPoints > 0 then
		return statPoints
	end
	return nil
end

-- A part of the folded sets and title line: a text key with its arguments, or `title`: the worn title's own name.
export type Part = { key: string?, args: { [string]: any }?, title: string? }

-- The folded sets and title line, in order: the active set while the sets show, the worn title while titles do
-- (`titleId` nil: none worn).
function CharacterSections.setsSummary(sets: boolean, titles: boolean, buildSlot: number?, titleId: string?): { Part }
	local out: { Part } = {}
	if sets then
		table.insert(out, { key = "buildset.set", args = { n = if buildSlot == 2 then 2 else 1 } })
	end
	if titles then
		table.insert(out, if titleId then { title = titleId } else { key = "character.section.noTitle" })
	end
	return out
end

-- The window's columns in virtual px (UI/Screens/CharacterWindow; `pad`, `gutter`, `narrowGutter`: Theme.Padding.Large,
-- Large, Medium): the left column (name, equipment, sets), the backpack, the statistics on the right; `scrollPad` is a
-- (audit 2026-12-15, przedmioty-ekwipunek P1 / przedmioty-plecak: the left column grows from 260 to 400 for the 3D
-- character among the slots; the statistics' column narrows and its rows go on two lines on PC)
-- scrolling column's room for its bar; a stat row stands on one line from `statsOneLine` (the name with its "i" about
-- 170, StatAllocator's controls 214).
CharacterSections.LAYOUT = table.freeze({
	pad = 22,
	left = 400,
	middle = 500,
	gutter = 22,
	narrowGutter = 14,
	narrowLeftMin = 220,
	narrowLeftMax = 400,
	statsMin = 340,
	statsOneLine = 380,
	scrollPad = 8,
})

export type Columns = { wide: boolean, left: number, compact: boolean }

-- PC: always the three columns (the window is 1240 wide; the statistics' rows on two lines since the left column is
-- 400 wide, audit 2026-12-15). Touch: three columns while the statistics keep `statsMin`,
-- else two: the left one (name, equipment, both sections; scrolling) as wide as the backpack leaves. `contentWidth`:
-- the window's content (Logic/WindowFrame.content, virtual px; owner 2026-11-10 via the UI plan: not the screen, whose
-- safe-area insets left a 428-px backpack on an 844x390 phone). `compact`: the statistics' column is too narrow for a
-- stat row on one line (StatAllocator `Compact`: the controls under the name).
function CharacterSections.columns(touch: boolean, contentWidth: number): Columns
	local L = CharacterSections.LAYOUT
	local content = contentWidth
	local right = content - (L.left + L.gutter + L.middle + L.gutter)
	if not touch then
		return { wide = true, left = L.left, compact = right - L.scrollPad < L.statsOneLine }
	end
	if right >= L.statsMin then
		return { wide = true, left = L.left, compact = right - L.scrollPad < L.statsOneLine }
	end
	local left = math.clamp(content - L.middle - L.narrowGutter, L.narrowLeftMin, L.narrowLeftMax)
	return { wide = false, left = left, compact = left - L.scrollPad < L.statsOneLine }
end

-- A stat's row in a wide column (StatAllocator): its name, then the − / + buttons (square, `button` px) round the value
-- while there are free points, or the value alone without them, `gap` apart. The name takes what the controls leave, so
-- the parts fill the row and the name starts at its left edge in both states (review 2026-11-10: without points the
-- names stood 116 px in, pushed right with the value).
CharacterSections.STAT_ROW = table.freeze({ button = 50, height = 50, value = 90, gap = 8 })
-- UI review 2 (2026-12-27): a narrow column keeps the row on one line too, with smaller buttons (PC; a finger's height on
-- touch); its value shows the new number alone, not "(+3)".
CharacterSections.STAT_ROW_NARROW = table.freeze({ button = 30, height = 32, value = 44, gap = 4 })
CharacterSections.STAT_ROW_NARROW_TOUCH = table.freeze({ button = 40, height = 44, value = 44, gap = 4 })

export type StatRow = { button: number, height: number, value: number, gap: number }

function CharacterSections.statRow(compact: boolean?, touch: boolean?): StatRow
	if not compact then
		return CharacterSections.STAT_ROW
	end
	return if touch then CharacterSections.STAT_ROW_NARROW_TOUCH else CharacterSections.STAT_ROW_NARROW
end

-- The width a stat's controls take beside its name, the gap before them included (`points`: the − / + buttons show).
function CharacterSections.statControls(points: boolean, compact: boolean?, touch: boolean?): number
	local R = CharacterSections.statRow(compact, touch)
	return if points then 2 * R.button + R.value + 3 * R.gap else R.value + R.gap
end

-- "Spend as the path suggests" and its plan line: only with free points to spend and a plan to follow.
function CharacterSections.suggestShown(statPoints: number?, hasPlan: boolean): boolean
	return hasPlan and (statPoints or 0) > 0
end

-- Final UI review 2026-11-11: a derived statistic as its row writes it (`def.decimals` places, "5,3%" in Polish) and a
-- part of its breakdown ("+2,5%": at most two decimals, a whole number without any), with the language's decimal
-- mark (`mark`: format.decimal), as the item tooltip writes the same stat (TooltipModel.decimal).
function CharacterSections.statValue(def: Stats.StatDef, value: number, mark: string): string
	local text = string.gsub(string.format(`%.{def.decimals}f`, value), "%.", mark)
	return if def.format == "pct" then text .. "%" else text
end

function CharacterSections.statPart(value: number, pct: boolean?, mark: string): string
	local sign = if value >= 0 then "+" else ""
	local rounded = math.floor(value * 100 + 0.5) / 100
	local text = if rounded == math.floor(rounded) then string.format("%d", rounded) else tostring(rounded)
	return sign .. (string.gsub(text, "%.", mark)) .. (if pct then "%" else "")
end

return CharacterSections
