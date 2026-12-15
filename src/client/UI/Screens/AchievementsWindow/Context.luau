--!strict
-- Shared state of the achievements window, since owner 2026-12-09 a book of statistics (Logic/StatsBook; the
-- achievements themselves are paused, Config.Achievements.paused): the achievement counters and the bestiary read from
-- the replicated save at most every Config.Achievements.listRefresh seconds (the kill counters change many times a
-- minute; `tick` also re-reads the character's PvP record), the chosen tab, the chosen bestiary entry and (phone) whether
-- its sheet is open. A focus "best:<entry id>" opens the bestiary on that entry. The window computes no rule of its own.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AchievementView = require(ReplicatedStorage.Shared.Logic.AchievementView)
local Achievements = require(ReplicatedStorage.Shared.Logic.Achievements)
local BestiaryData = require(ReplicatedStorage.Shared.Data.Bestiary)
local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local State = require(script.Parent.Parent.Parent.State)
local StatsBook = require(ReplicatedStorage.Shared.Logic.StatsBook)

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	-- "best:<entry id>" opens the bestiary on that entry (AchievementController.Open); anything else the default tab
	Focus: Fusion.Value<string?>,
	BuildLook: any?, -- MonsterViewController.BuildPreview (WorldMap/Preview.BuildLook): the bestiary's model preview
}

export type Ctx = {
	props: Props,
	tick: Fusion.Value<number>, -- +1 when the save's counters changed (at most every listRefresh seconds)
	st: Fusion.Computed<Achievements.State>,
	tab: Fusion.Value<string>,
	entry: Fusion.Value<string?>, -- the chosen bestiary entry
	sheet: Fusion.Value<boolean>, -- phone: the chosen entry's sheet is open
}

local Context = {}

-- The tabs' glyphs (Logic/StatsBook.TABS).
Context.TAB_GLYPH = table.freeze({
	combat = "⚔",
<<<<<<< HEAD
	bestiary = "🐺",
=======
	bestiary = "🐾",
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
	explore = "◎",
	craft = "⚒",
	social = "☺",
} :: { [string]: string })

-- The bestiary entry of a focus "best:<id>" (nil for anything else).
function Context.bestiaryFocus(focus: string?): BestiaryData.Entry?
	if type(focus) == "string" and string.sub(focus, 1, 5) == "best:" then
		return BestiaryData.get(string.sub(focus, 6))
	end
	return nil
end

function Context.new(scope: Scope, props: Props): Ctx
	local tick = scope:Value(0)
	local pending = false
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	local function bump()
		if pending then
			return
		end
		pending = true
		task.delay(Config.Achievements.listRefresh, function()
			pending = false
			if alive then
				tick:set(Fusion.peek(tick) + 1)
			end
		end)
	end
	scope:Observer(State.Value({ "account", "ach" })):onChange(bump)
	scope:Observer(State.Value({ "character", "ach" })):onChange(bump)
	scope:Observer(State.Value({ "character", "pvp" })):onChange(bump)

	local st = scope:Computed(function(use): Achievements.State
		use(tick)
		return AchievementView.read(State.Get({ "account" }), State.Get({ "character" }))
	end)

	local focusEntry = Context.bestiaryFocus(Fusion.peek(props.Focus))
	local tab = scope:Value(if focusEntry then StatsBook.BESTIARY else StatsBook.DEFAULT)
	local entry = scope:Value(if focusEntry then focusEntry.id else nil :: string?)
	local sheet = scope:Value(focusEntry ~= nil)
	-- a "View" while the window is open: the bestiary on that entry (its sheet on a phone)
	scope:Observer(props.Focus):onChange(function()
		local best = Context.bestiaryFocus(Fusion.peek(props.Focus))
		if best then
			tab:set(StatsBook.BESTIARY)
			entry:set(best.id)
			sheet:set(true)
		end
	end)

	return {
		props = props,
		tick = tick,
		st = st,
		tab = tab,
		entry = entry,
		sheet = sheet,
	}
end

return Context
