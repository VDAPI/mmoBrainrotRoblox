--!strict
-- Quest tracker (DESIGN §20, right side under the minimap): the tracked side quest (S27, QuestTrack.Focus) and the
-- main quest with their objectives and an arrow towards the tracked one's target (an NPC or a place on this map, or the portal leading to the target map), plus the
-- daily contracts. The header collapses it. Elite II timers moved to Hud/Elite2Timer (FIX 2026-10-09); UI plan phase 3:
-- they are back as the tracker's last group ("e2", Hud/Elite2Timer lines). S99: the hunting
-- contract between the story and the daily contracts (on top with the arrow when tracked; the next one to take with
-- "From: Contract board"; nothing while waiting for a level or after the 99th; S134k: up to three active ones and "+N").
-- S101b: targets follow the saved
-- answers (QuestText `quests`), and a quest with a companion shows "<NPC> is waiting for you" / "went back".
-- S151b, powroty-kronika 2026-12-15: under the quests the tracker offers ONE deed by itself (no star to press): the
-- closest counter deed at Config.Achievements.hudPct of its goal or more (AchievementView.suggestion), one line "◆ name
-- value / goal" over a thin bar in its rank's colour, in the folding extras line of Q-cele (Logic/TrackerFold "extras");
-- a click opens the Kronika on it. Collapses with the tracker.
-- S159 (owner 2026-10-20): the daily contracts under one line with the set's progress and the time to the new set
-- (minutes), one row per open contract, "Done: collect at the board" once all are done, and the weekly set's progress
-- while it has open contracts.
-- S156 (owner 2026-10-20): the player moves the tracker by the grip in its header and sizes it by the corner grip
-- (Logic/HudLayout, account.settings.hud.questTracker; "Reset HUD layout" in the menu); the quest list scrolls inside
-- it when it is longer than the tracker (the screen's height at most without a saved size).
-- Owner 2026-10-21 (the tracker took ~40 % of the screen): groups under a header with an arrow (Quests, Hunting
-- contracts, Daily, Weekly, Achievements) that fold, remembered on the account (Logic/TrackerFold,
-- account.settings.trackerFold); one line per entry (name, progress on the right), the full text in its tooltip, a
-- click unfolds an entry's objectives (the story and the tracked side quest start unfolded).
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"; UI plan package A): the tracker's
-- header and every group's header are Hud/PanelHeader lines (the arrow drawn by it, the name, one value; the whole
-- line folds), the groups keep their own fold (Logic/TrackerFold, defaults unchanged), an objective is one line of at
-- most 32 characters (QuestRows.short, the whole one in its tooltip), and the column folds the tracker to its header
-- line or puts it behind the '+N' chip while it has no room (UI/HudSlots.forced, Hud/StackChip).
-- Owner 2026-12-10 ("a separate window for the quests and for the timers"): the daily and weekly sets and the Elite II
-- timers left the tracker for Hud/TimerPanel; the tracker lists the quests, the hunting contracts and the tracked
-- Kronika suggestion only, each group from the highest level to the lowest (the tracked one first).
-- Package A review (owner 2026-11-10): an objective's count stays whole ("0/12" read "0/1…"): only the name before it
-- is cut (QuestRows.oneLine), the count stands in a label of its own after it, so a narrow tracker cuts the name in
-- pixels too, never the count, and the area after the count is in the tooltip with the whole line.

-- Q-cele (2026-12-15, docs/zespol/questy/R01/cele.md, SPOJNE §4): "what now" first. On top the "Now" line of the led
-- quest (QuestTrack.Lead: QuestText.goalLine, its `.goal` sentence with the current step's count, or "Return to: NPC"),
-- the distance to its target and a small compass. Under it the quests of QuestTrack.Shown (the story, the led one and
-- every other one under way: 2026-12-27, the owner's tester: "all the active quests should be there"), one folded line
-- each; past TrackerPlan.ROWS_MAX lines the list scrolls. Last one folding line for the Kronika's suggested deed
-- (TrackerFold "extras"). A click on a quest's name leads to it (QuestController.Track); the triangle
-- only unfolds it (a touch target of its own); the one "Prowadź" button of the header walks to the led quest's target
-- (it replaced the four "→" / "Idź do" buttons). An unfolded entry shows "✓ Done: n", the current step and the next
-- ones dimmed. A finished step flashes its entry gold with a ✓ and a short chime, paced by TrackerPlan.flashAt. On a
-- phone the header line is the "Now" pill (one stack line); a tap opens the list under it.
-- Owner 2026-12-29: every quest's line has its own "Prowadź" icon (`leadIcon`).
-- Owner 2026-12-31 ("the main pinned quest should stand out more than the rest to choose from"): the led quest is one
-- gold-framed card on top (`cardContent`: a bigger name, what to do, the arrow over its metres, its own icon and
-- triangle) with its unfolded steps right under it, and has no second line in the list (a phone's pill has no room for
-- them, so there it keeps its line). The others stand under a rule, their names grey: the colour is their picture's.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local IconLabel = require(script.Parent.Parent.Parent.Components.IconLabel)
local AchievementView = require(ReplicatedStorage.Shared.Logic.AchievementView)
local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local ChatChannels = require(ReplicatedStorage.Shared.Logic.ChatChannels)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.Parent.Device)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local GuidePointer = require(ReplicatedStorage.Shared.Logic.GuidePointer)
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local HudDrag = require(script.Parent.Parent.Parent.HudDrag)
local HudLayout = require(ReplicatedStorage.Shared.Logic.HudLayout)
local HudReveal = require(ReplicatedStorage.Shared.Logic.HudReveal)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local MapRoute = require(ReplicatedStorage.Shared.Logic.MapRoute)
local MapSketch = require(script.Parent.Parent.Parent.MapSketch)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Net = require(ReplicatedStorage.Shared.Net)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PanelHeader = require(script.Parent.PanelHeader)
local QuestFocus = require(ReplicatedStorage.Shared.Logic.QuestFocus)
local QuestGoal = require(ReplicatedStorage.Shared.Logic.QuestGoal)
local QuestLogic = require(ReplicatedStorage.Shared.Logic.QuestLogic)
local StoryGuide = require(ReplicatedStorage.Shared.Logic.StoryGuide)
local StoryGuideState = require(script.Parent.Parent.Parent.StoryGuideState)
local QuestRows = require(ReplicatedStorage.Shared.Logic.QuestRows)
local QuestSpawns = require(ReplicatedStorage.Shared.Logic.QuestSpawns)
local QuestText = require(script.Parent.Parent.Parent.QuestText)
local QuestTrack = require(script.Parent.Parent.Parent.QuestTrack)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local TrackerFold = require(ReplicatedStorage.Shared.Logic.TrackerFold)
local TrackerPlan = require(ReplicatedStorage.Shared.Logic.TrackerPlan)

local Children, OnChange, OnEvent = Fusion.Children, Fusion.OnChange, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local KIND = 18 -- the picture of an entry's kind

local WIDTH = HudStack.TRACKER -- UI review 2: the column's width
-- S156: the frame of the tracker around its scrolling body (PC; touch: `header` in the function)
local HEADER = 28
local GAP = 3
local SCROLL_BAR = 4
local PAD_TOP, PAD_BOTTOM = 6, 8
local GRIP, GRIP_TOUCH, GRIP_PHONE = 22, 30, 26
local GUIDE_W, GUIDE_H = 76, 26 -- Q-cele: the one "Prowadź" button of the header
local ELEMENT = "questTracker"
-- Q-cele: one line per entry (PC / touch: UI-ZASADY §5, a 44-px target), the indent of an unfolded entry's lines
local ROW_PC, ROW_TOUCH = 24, 44
local INDENT = 12
-- an objective's line (Theme.TextSize.Small and a little room)
local OBJECTIVE = 20
local OBJECTIVE_LONG = 36 -- 2026-12-28: a long objective takes two lines instead of ending in "…"
local OBJECTIVE_CHARS = 32 -- letters (with the count) that fit one line
local LONG_PRESS = 0.45 -- Components/Tooltip: a touch held this long shows the tooltip
-- 2026-12-31: the led quest's card: its name's line (PC / touch), one line of its goal and the second one, the column
-- of the arrow over the metres, the paddings
local CARD_NAME_PC, CARD_NAME_TOUCH = 26, 40
local CARD_GOAL = 20
local CARD_MORE = 18
local CARD_WAY = 50
local CARD_PAD_X, CARD_PAD_Y = 10, 5
local CARD_CHARS, CARD_CHARS_WAY = 29, 22 -- letters (with the count) in one line of the goal, alone / beside the arrow
local RULE = 9 -- the thin line between the card and the other quests, with its room
local COMPASS = 20
-- the triangle that unfolds an entry (PC; touch: Theme.Size.MinTouch)
local FOLD_PC = 20
-- owner 2026-12-29: the "lead me there" icon every quest's line has (PC / touch), and its picture
local LEAD_PC, LEAD_TOUCH = 24, 40
local PLACE_LINE = 14 -- a second line under a name: the only place its kills count in
local LEAD_ICON = 18
-- the soft green of a finished objective (S29)
local GLOW_TRANSPARENCY = 0.6
-- the background of the led entry
local LED_TRANSPARENCY = 0.55

-- World position the arrow points to for a character at `from` (nil = hide the arrow).
local function aimPoint(target: QuestTrack.Target?, from: Vector3): Vector3?
	if not target then
		return nil
	end
	local mapId = State.Get({ "character", "location", "map" })
	local here = Maps.get(mapId or "")
	if not here then
		return nil
	end
	if target.map == here.id and not (target.x and target.z) then
		return nil
	end
	-- Another map, or a land of this one behind the city (Mill Vale): the next way out on the route there from here
	-- (S25: Logic/MapRoute over Data/Portals and the walked ways).
	local place = { map = here.id, x = from.X - here.offset.x, z = from.Z - here.offset.z }
	local exit = MapRoute.wayOut(place, target.map, target.x, target.z, MapSketch.isBuilt)
	if exit then
		return Vector3.new(here.offset.x + exit.x, 0, here.offset.z + exit.z)
	end
	if target.map == here.id and target.x and target.z then
		return Vector3.new(here.offset.x + target.x, 0, here.offset.z + target.z)
	end
	return nil
end

export type Props = {
	-- S25: the way to the tracked quest's target (NavController). Q-cele: the header's one "Prowadź" button.
	GoTo: ((target: QuestTrack.Target) -> ())?,
	-- Owner 2026-12-08 (POPRAWKI1 #8) / Q-cele: a click on an entry's name leads to that quest (QuestController.Track;
	-- nil = the story quest).
	Track: ((focus: QuestTrack.Focus) -> ())?,
	-- Owner 2026-12-29: the second click on the led quest's own icon switches its way off.
	Unguide: (() -> ())?,
	-- 2026-12-29: the journal, where the column has no room to open the list (a phone; its quests have "Prowadź" too).
	OpenList: (() -> ())?,
	-- S151b: a tracked achievement's row opens the achievements window on it.
	OpenAchievement: ((id: string) -> ())?,
}

-- S151b: the layout order of the Kronika section (after every quest line).
local ACH_ORDER = 100000
local ACH_ROW = 40 -- PC; a phone row is Theme.Size.RowHeight (a tap target)

-- powroty-kronika: the suggested deed: the name and "value / goal" over a thin bar in its rank's colour.
local function deedRow(
	s: Scope,
	row: Fusion.Computed<AchievementView.Row?>,
	id: string,
	height: number,
	props: Props?
): Instance
	return s:New("TextButton")({
		Name = id,
		LayoutOrder = ACH_ORDER + 1,
		Size = UDim2.new(1, 0, 0, height),
		AutoButtonColor = false,
		BackgroundTransparency = 1,
		Text = "",
		[OnEvent("Activated")] = function()
			if props and props.OpenAchievement then
				props.OpenAchievement(id)
			end
		end,
		[Children] = {
			IconLabel(s, {
				Name = "Name",
				Size = UDim2.new(1, -80, 0, 24),
				Key = UiArt.hudIcon("achievements"),
				Glyph = "◆",
				Icon = KIND,
				Text = Text.T(s, `ach.{id}.name`),
				Font = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				Color = Theme.Iron.Text,
			}) :: any,
			s:New("TextLabel")({
				Name = "Count",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(80, 24),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local r = use(row)
					return if r then `{math.min(r.value, r.goal)}/{r.goal}` else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Brass.Bright,
				TextStrokeTransparency = 0.5,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			Bar(s, {
				Name = "Progress",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 0, 1, -6),
				Size = UDim2.new(1, 0, 0, 5),
				Value = s:Computed(function(use): number
					local r = use(row)
					return if r then r.pct else 0
				end),
				Max = 1,
				Color = s:Computed(function(use): Color3
					local r = use(row)
					local hex = if r then UiPalette.deedRank[r.rank] else nil
					return if hex then Theme.readable(hex, "hud") else Theme.Brass.Bright
				end),
				Surface = "iron",
			}),
		},
	})
end

-- Owner 2026-10-21: one entry, a single line: the mark and name (cut at the end), the progress on the right and, when
-- it unfolds, a triangle (right / down). Final UI review 2026-11-10: the progress stands on the line while the entry is
-- folded (Hud/PanelHeader.showsValue); an open entry says it on its objective rows. Q-cele: a click on the name leads
-- to the quest (`focus`), the triangle unfolds it.
export type Entry = {
	key: string, -- its id (flash and unfolded state)
	text: string, -- its name
	place: string?, -- a second, smaller line under it (a hunting contract's area)
	art: string?, -- 2026-12-24: the kind's picture before it (a Logic/UiArt key) and its plain sign
	glyph: string?,
	progress: string?,
	color: Color3,
	tip: string, -- the full text (tooltip: hover on PC, long press on touch)
	body: (() -> ())?, -- the lines under it while unfolded (the triangle folds and unfolds it)
	openFirst: boolean?, -- unfolded until the player folds it
	below: (() -> ())?, -- lines that always stand under it (the companion waits)
	-- the focus a click on its name leads to (nil focus = the story quest), and whether it is led now
	focus: QuestTrack.Focus?,
	focusable: boolean?,
	focused: boolean?,
}

-- Entries unfolded or folded by the player this session (key -> open).
local openRows: { [string]: boolean } = {}

-- Q-cele: what the "Now" line says.
type Now = {
	key: string?, -- its entry's key (steps, flash); nil: a quest still to take
	title: string, -- the led quest's name (tooltip)
	text: string, -- the goal sentence / current step / "Return to: NPC"
	progress: string?, -- its count, kept whole after the cut text
	tip: string,
	color: Color3,
}

local function QuestTracker(scope: Scope, props: Props?): Instance
	local quests = State.Value({ "character", "quests" })
	local levelValue = State.Value({ "character", "level" })
	local mapValue = State.Value({ "character", "location", "map" })
	-- UI plan phase 4 (Logic/HudReveal): during the tutorial only the story quests' group shows
	local tutorial = State.Value({ "character", "tutorial" })
	-- Owner 2026-10-21: the folded groups (Logic/TrackerFold, account.settings.trackerFold); a click shows its result at
	-- once (`liveFold`) and keeps it until the save comes back.
	local savedFold = State.Value({ "account", "settings", "trackerFold" })
	local liveFold = scope:Value(nil :: { [string]: boolean }?)
	scope:Observer(savedFold):onChange(function()
		local live = Fusion.peek(liveFold)
		if live and TrackerFold.same(live, Fusion.peek(savedFold)) then
			liveFold:set(nil)
		end
	end)
	local fold = scope:Computed(function(use): any
		local live = use(liveFold)
		return if live then live else use(savedFold)
	end)
	local function toggleFold(group: string)
		local now = Fusion.peek(fold)
		local nextFold = TrackerFold.with(now, group, not TrackerFold.isFolded(now, group))
		liveFold:set(nextFold)
		Net.Send("SetSetting", "trackerFold", nextFold)
	end
	local collapsed = scope:Computed(function(use): boolean
		return TrackerFold.isFolded(use(fold), "all")
	end)
	-- bumped when the player folds or unfolds one entry (openRows)
	local openTick = scope:Value(0)
	-- S29: which objective rows were already seen done; kept outside the Computed, so a recompute (progress,
	-- language) does not flash them again. Q-cele: the entries' flashes (Logic/TrackerPlan) and their start times.
	local seen: QuestRows.Seen = {}
	local flashes = TrackerPlan.flashes()
	local flashStart: { [string]: number } = {}
	local arrow = scope:Value(nil :: number?)
	local metres = scope:Value(nil :: number?)
	table.insert(
		scope,
		RunService.RenderStepped:Connect(function()
			local character = Players.LocalPlayer.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			local point = if root then aimPoint(Fusion.peek(QuestTrack.Target), root.Position) else nil
			local camera = Workspace.CurrentCamera
			if not point or not root or not camera then
				arrow:set(nil)
				metres:set(nil)
				return
			end
			-- W28: the same maths as the world guide (Logic/GuidePointer)
			local dx, dz = point.X - root.Position.X, point.Z - root.Position.Z
			local distance = GuidePointer.flat(0, 0, dx, dz)
			local m = TrackerPlan.metres(distance)
			if m ~= Fusion.peek(metres) then
				metres:set(m)
			end
			if GuidePointer.reached(distance, 8) then
				arrow:set(nil)
				return
			end
			local look = camera.CFrame.LookVector
			local angle = GuidePointer.bearing(dx, dz, look.X, look.Z)
			if angle then
				arrow:set(math.round(angle)) -- whole degrees: a hair's turn of the camera redraws nothing
			end
		end)
	)

	-- Q-cele: " · in the area 4" after an open kill / collect step's count (the living targets where the player stands,
	-- QuestSpawnService; QuestText.objective says it in the whole line, which the tracker only shows in the tooltip)
	local questLive = State.Value({ "questLive" })
	local function liveOf(use: Fusion.Use, row: QuestRows.Row?): string
		if row == nil or row.done then
			return ""
		end
		local key = QuestSpawns.liveKey(row.objective)
		local all = if key then use(questLive) else nil
		local n = if type(all) == "table" and key then all[key] else nil
		return if type(n) == "number" then Text.get(use, "quest.obj.live", { n = n }) else ""
	end
	local function npcNameOf(use: Fusion.Use, npcId: string?): string
		local npc = npcId and Npcs.get(npcId)
		return if npc then Text.get(use, npc.nameKey) else ""
	end
	local function lookupOf(use: Fusion.Use): (key: string, args: { [string]: any }?) -> string
		return function(key: string, args: { [string]: any }?): string
			return Text.get(use, key, args)
		end
	end
	-- the active hunting contract of a key ("contract:<id>", or "contract": the first unfinished)
	local function contractOf(use: Fusion.Use, q: any, key: string): Contracts.Taken?
		local ref = QuestFocus.parse(key)
		if ref == nil or ref.kind ~= "contract" then
			return nil
		end
		local t = QuestText.contractLed(Contracts.stateOf(q), ref.id, use(mapValue))
		return if t and (ref.id == nil or t.contract.id == ref.id) then t else nil
	end

	-- Q-cele: the "Now" line of the led quest (QuestTrack.Lead). The story waiting to be taken or waiting for a level
	-- says so; nothing when there is nothing to do.
	local now = scope:Computed(function(use): Now?
		local q = use(quests)
		if type(q) ~= "table" then
			return nil
		end
		local key = use(QuestTrack.Lead)
		local level = use(levelValue) or 1
		local ref = QuestFocus.parse(key)
		local function fromLine(
			entryKey: string,
			title: string,
			line: QuestGoal.Line,
			kind: Color3,
			rowList: QuestRows.List
		): Now
			local tip = { title }
			if line.step and line.step ~= line.text then
				table.insert(tip, line.step)
			end
			local live = if line.index and line.progress then liveOf(use, rowList.rows[line.index]) else ""
			return {
				key = entryKey,
				title = title,
				text = QuestRows.withoutTail(line.text, live), -- the step's own line ends with it too
				progress = if line.progress then line.progress .. live else nil,
				tip = table.concat(tip, "\n"),
				color = if line.ready then Theme.Mark.Ready else kind,
			}
		end
		if ref and ref.kind == "side" then
			local side = Quests.npcQuest(ref.id :: string) :: any
			local entry = SideQuests.activeOf(q)[ref.id :: string]
			if side and type(entry) == "table" then
				local title = Text.get(use, `quest.{side.id}.title`)
				local rowList = QuestText.rows(use, side.objectives, entry.progress, side.turnIn)
				local line = QuestText.goalLine(use, side, entry.progress, q)
				return fromLine(`side:{side.id}`, title, line, Theme.Mark.Side, rowList)
			end
		elseif ref and ref.kind == "contract" then
			local t = contractOf(use, q, key)
			if t then
				local target = QuestText.contractTarget(t.contract, t.entry, level, use(mapValue))
				local turnIn = if target and target.npc then target.npc else Contracts.BOARD
				local list = QuestText.rows(use, t.contract.objectives, t.entry.progress, turnIn)
				local title = QuestText.contractTitle(lookupOf(use), t.contract)
				local line = QuestGoal.now(list, nil, QuestText.returnTo(use, list))
				return fromLine(`contract:{t.contract.id}`, title, line, Theme.Mark.Repeat, list)
			end
		end
		local main = q.main
		local quest = if type(main) == "table" then Quests.Main.get(main.id) else nil
		if quest and main then
			if QuestFocus.isHidden(QuestFocus.read(q.focus), QuestFocus.MAIN, q) then
				return nil -- the player took the story off the tracker (the journal)
			end
			local title = Text.get(use, `quest.{quest.id}.title`)
			local rowList = QuestText.rows(use, quest.objectives, main.progress, quest.turnIn)
			local line = QuestText.goalLine(use, quest, main.progress, q)
			return fromLine(`main:{quest.id}`, title, line, Theme.Mark.Story, rowList)
		end
		local nextQuest, ready = QuestLogic.nextMain(q.mainDone or 0, level)
		if nextQuest and ready then
			local title = Text.get(use, `quest.{nextQuest.id}.title`)
			-- a phone's pill: the name alone fits
			local npc = npcNameOf(use, nextQuest.giver)
			local from = Text.get(
				use,
				if use(PhoneLayout.Compact) then "quest.tracker.from" else "quest.obj.talk",
				{ npc = npc }
			)
			return {
				key = nil,
				title = title,
				text = from,
				progress = nil,
				tip = `{title}\n{from}`,
				color = Theme.Mark.Story,
			}
		end
		-- the story waits for a level: its entry in the list says so (it stood here too, over the arrow to a side quest)
		return nil
	end)
	local canGuide = scope:Computed(function(use): boolean
		local target = use(QuestTrack.Target)
		return props ~= nil and props.GoTo ~= nil and target ~= nil and target.x ~= nil
	end)
	local function guide()
		local target = Fusion.peek(QuestTrack.Target)
		if props and props.GoTo and target and target.x ~= nil then
			props.GoTo(target)
		end
	end

	-- 2026-12-31: whether the card keeps the arrow's column: while the led quest has a place at all, so the card does not
	-- change its height when the player reaches it
	local hasWay = scope:Computed(function(use): boolean
		return use(QuestTrack.Tracked) and use(QuestTrack.Target) ~= nil
	end)
	-- how many lines the goal takes: the whole sentence is read here (at least two beside the arrow's column, that tall)
	local goalLines = scope:Computed(function(use): number
		local n = use(now)
		if not n then
			return 1
		end
		local way = use(hasWay)
		-- the count stands beside the text, so it takes its letters from every line
		local room = (if way then CARD_CHARS_WAY else CARD_CHARS) - (if n.progress then #n.progress + 1 else 0)
		-- whole words go to the next line, as the label wraps them
		local need, filled = 1, 0
		for word in string.gmatch(n.text, "%S+") do
			local letters = utf8.len(word) or #word
			if filled > 0 and filled + 1 + letters > room then
				need += 1
				filled = letters
			else
				filled += (if filled > 0 then 1 else 0) + letters
			end
		end
		return math.clamp(need, if way then 2 else 1, 3)
	end)
	local function goalHeight(use: Fusion.Use): number
		return CARD_GOAL + (use(goalLines) - 1) * CARD_MORE
	end
	local function cardHeight(use: Fusion.Use): number
		return (if use(Device.Touch) then CARD_NAME_TOUCH else CARD_NAME_PC) + goalHeight(use) + 2 * CARD_PAD_Y
	end
	-- owner 2026-12-29 ("an icon at each quest, so I can lead to whichever I want"): leads to a quest and never moves the
	-- character or unfolds the line; lit on the led one, where a second click switches the way off
	local function leadIcon(s: Scope, on: Fusion.UsedAs<boolean>, focus: () -> QuestTrack.Focus): GuiObject
		local function face(off: number, lit: number): Fusion.Computed<number>
			return s:Computed(function(use): number
				return if use(on) then lit else off
			end)
		end
		return s:New("TextButton")({
			Name = "Lead",
			LayoutOrder = 3,
			Size = s:Computed(function(use): UDim2
				return UDim2.new(0, if use(Device.Touch) then LEAD_TOUCH else LEAD_PC, 1, 0)
			end),
			AutoButtonColor = false,
			BackgroundTransparency = 1,
			Text = "",
			[OnEvent("Activated")] = function()
				Sounds.play("click")
				if Fusion.peek(on) then
					if props and props.Unguide then
						props.Unguide()
					end
				elseif props and props.Track then
					props.Track(focus())
				end
			end,
			[Children] = {
				s:New("Frame")({
					Name = "Face",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.fromOffset(LEAD_ICON + 4, LEAD_ICON + 4),
					BackgroundColor3 = Theme.Brass.Bright,
					BackgroundTransparency = face(1, 0.62),
					Interactable = false,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({
							Color = Theme.Brass.Bright,
							Thickness = Theme.Stroke.Thin,
							Transparency = face(1, 0),
						}),
						ArtIcon(s, {
							Name = "Icon",
							Key = UiArt.hudIcon("guide"),
							Glyph = "▶",
							GlyphColor = s:Computed(function(use): Color3
								return if use(on) then Theme.Brass.Bright else Theme.Iron.TextMuted
							end),
							AnchorPoint = Vector2.new(0.5, 0.5),
							Position = UDim2.fromScale(0.5, 0.5),
							Size = UDim2.fromOffset(LEAD_ICON, LEAD_ICON),
							Transparency = face(0.35, 0),
						}),
					},
				}),
			},
		}) :: GuiObject
	end
	-- the triangle that says whether steps are unfolded: one the font draws (Builder Sans lacks ▾ / ▸): down when open,
	-- right when folded
	local function foldMark(s: Scope, open: Fusion.UsedAs<boolean>): Instance
		return s:New("TextLabel")({
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			Text = "▲",
			Rotation = s:Computed(function(use): number
				return if use(open) then 180 else 90
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = Theme.Iron.TextMuted,
		})
	end

	-- 2026-12-31: the card of the led quest (PC, tablet)
	local cardCheck: TextLabel? = nil
	local COUNT_HEX = Theme.hex(Theme.Brass.Bright)
	local function cardContent(s: Scope): { Instance }
		local nameHeight = s:Computed(function(use): number
			return if use(Device.Touch) then CARD_NAME_TOUCH else CARD_NAME_PC
		end)
		local taken = s:Computed(function(use): boolean
			local n = use(now)
			return n ~= nil and n.key ~= nil
		end)
		-- the goal in cream, green once it only waits to be handed in
		local goalColor = s:Computed(function(use): Color3
			local n = use(now)
			return if n and n.color == Theme.Mark.Ready then n.color else Theme.Iron.Text
		end)
		local open = s:Computed(function(use): boolean
			use(openTick)
			local n = use(now)
			return n ~= nil and n.key ~= nil and openRows[n.key] == true
		end)
		local function toggle()
			local n = Fusion.peek(now)
			if n and n.key then
				openRows[n.key] = openRows[n.key] ~= true
				openTick:set(Fusion.peek(openTick) + 1)
			end
		end
		local lead = leadIcon(s, QuestTrack.Guiding, function(): QuestTrack.Focus
			return Fusion.peek(QuestTrack.Focus)
		end)
		s:Hydrate(lead)({ Visible = taken })
		Tooltip.attach(
			s,
			lead,
			s:Computed(function(use): string
				return Text.get(use, if use(QuestTrack.Guiding) then "tracker.pick.off" else "tracker.pick.walk")
			end)
		)
		local check = s:New("TextLabel")({
			Name = "Check",
			LayoutOrder = 0,
			Size = UDim2.fromScale(0, 1),
			BackgroundTransparency = 1,
			Text = QuestRows.DONE_MARK,
			TextTransparency = 1,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Mark.Ready,
			[Children] = s:New("UIScale")({ Scale = 1 }),
		}) :: TextLabel
		cardCheck = check
		local name = s:New("TextButton")({
			Name = "Quest",
			LayoutOrder = 1,
			Size = UDim2.fromScale(0, 1),
			AutoButtonColor = false,
			BackgroundTransparency = 1,
			Text = s:Computed(function(use): string
				local n = use(now)
				return if n then n.title else ""
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
			TextColor3 = s:Computed(function(use): Color3
				local n = use(now)
				return if n then n.color else Theme.Iron.Text
			end),
			TextStrokeTransparency = 0.5,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
			[OnEvent("Activated")] = toggle,
			[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
		}) :: TextButton
		Tooltip.attach(
			s,
			name,
			s:Computed(function(use): string
				local n = use(now)
				return if n then n.tip else ""
			end)
		)
		return {
			s:New("Frame")({
				Name = "Caption",
				-- the check has no width but the list's gap after it (4)
				Position = UDim2.fromOffset(CARD_PAD_X - 4, CARD_PAD_Y),
				Size = s:Computed(function(use): UDim2
					return UDim2.new(1, 4 - CARD_PAD_X, 0, use(nameHeight))
				end),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, 4),
					}),
					check,
					name,
					lead,
					s:New("TextButton")({
						Name = "Fold",
						LayoutOrder = 4,
						Size = s:Computed(function(use): UDim2
							return UDim2.new(0, if use(Device.Touch) then Theme.Size.MinTouch else FOLD_PC, 1, 0)
						end),
						AutoButtonColor = false,
						BackgroundTransparency = 1,
						Text = "",
						Visible = taken,
						[OnEvent("Activated")] = toggle,
						[Children] = foldMark(s, open),
					}),
				},
			}),
			s:New("Frame")({
				Name = "Line",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, CARD_PAD_X, 1, -CARD_PAD_Y),
				Size = s:Computed(function(use): UDim2
					return UDim2.new(
						1,
						-(CARD_PAD_X + (if use(hasWay) then CARD_WAY + 4 else CARD_PAD_X)),
						0,
						goalHeight(use)
					)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 5),
					}),
					s:New("TextLabel")({
						Name = "Text",
						LayoutOrder = 1,
						Size = UDim2.fromScale(0, 1),
						BackgroundTransparency = 1,
						-- Studio check 2026-12-31: the count ends the sentence (beside its first line it stood in the middle)
						RichText = true,
						Text = s:Computed(function(use): string
							local n = use(now)
							if not n then
								return ""
							end
							local text = ChatChannels.escape(n.text)
							if not n.progress then
								return text
							end
							local count = string.gsub(ChatChannels.escape(n.progress), " ", "\u{A0}")
							return `{text} <font color="{COUNT_HEX}"><b>{count}</b></font>`
						end),
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = goalColor,
						TextStrokeTransparency = 0.4,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextYAlignment = Enum.TextYAlignment.Top,
						TextTruncate = Enum.TextTruncate.AtEnd,
						TextWrapped = true,
						[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
					}),
				},
			}),
			-- the way: the arrow over the metres left
			s:New("Frame")({
				Name = "Way",
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.new(1, 0, 1, -CARD_PAD_Y),
				Size = UDim2.fromOffset(CARD_WAY, CARD_GOAL + CARD_MORE),
				BackgroundTransparency = 1,
				Visible = hasWay,
				[Children] = {
					s:New("TextLabel")({
						Name = "Arrow",
						AnchorPoint = Vector2.new(0.5, 0),
						Position = UDim2.fromScale(0.5, 0),
						Size = UDim2.fromOffset(COMPASS, COMPASS),
						BackgroundTransparency = 1,
						Text = "▲", -- W28: the glyph the tutorial hint draws too ("⬆" is not in Builder Sans)
						TextScaled = true,
						FontFace = Theme.Fonts.BodyBold,
						TextColor3 = Theme.Brass.Bright,
						TextStrokeTransparency = 0.3,
						Visible = s:Computed(function(use): boolean
							return use(arrow) ~= nil
						end),
						Rotation = s:Computed(function(use): number
							return use(arrow) or 0
						end),
					}),
					s:New("TextLabel")({
						Name = "Metres",
						AnchorPoint = Vector2.new(0, 1),
						Position = UDim2.fromScale(0, 1),
						Size = UDim2.new(1, 0, 0, 16),
						BackgroundTransparency = 1,
						Text = s:Computed(function(use): string
							local m = use(metres)
							return if m then Text.get(use, "tracker.metres", { n = m }) else ""
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = Theme.Iron.Text,
					}),
				},
			}),
		}
	end
	local CARD_COLOR, CARD_ALPHA = Theme.Iron.Raised:Lerp(Theme.Mark.Story, 0.1), 0.1
	local card = scope:New("Frame")({
		Name = "Now",
		LayoutOrder = -2,
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, -2, 0, cardHeight(use))
		end),
		Visible = scope:Computed(function(use): boolean
			return not use(PhoneLayout.Compact) and use(now) ~= nil
		end),
		BackgroundColor3 = CARD_COLOR,
		BackgroundTransparency = CARD_ALPHA,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				Color = Theme.Mark.Story,
				Thickness = Theme.Stroke.Thin,
				Transparency = 0.15,
				BorderStrokePosition = Enum.BorderStrokePosition.Inner,
			}),
			cardContent(scope) :: any,
		},
	}) :: Frame

	-- the phone's pill: the led quest's name and metres and the compass over what to do now
	local function nowContent(s: Scope): { Instance }
		local caption = s:Computed(function(use): string
			local m = use(metres)
			return if m then Text.get(use, "tracker.metres", { n = m }) else ""
		end)
		local textColor = s:Computed(function(use): Color3
			local n = use(now)
			return if n then n.color else Theme.Iron.Text
		end)
		-- the action in cream, in the goal's colour once it is done
		local actionColor = s:Computed(function(use): Color3
			local n = use(now)
			return if n and n.color == Theme.Mark.Ready then n.color else Theme.Iron.Text
		end)
		local compassShown = s:Computed(function(use): boolean
			return use(arrow) ~= nil and use(QuestTrack.Tracked)
		end)
		-- UI review 2: the name takes the compass's room while none shows (round 7: the compass stands by the metres, the
		-- goal under them has the whole line)
		local textInset = s:Computed(function(use): number
			return if use(compassShown) then 9 + COMPASS + 4 else 9
		end)
		return {
			s:New("Frame")({
				Name = "Caption",
				Position = UDim2.fromOffset(7, 3),
				Size = s:Computed(function(use): UDim2
					return UDim2.new(1, -use(textInset), 0, 18)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, 8),
					}),
					s:New("TextLabel")({
						Name = "Quest",
						LayoutOrder = 1,
						Size = UDim2.fromScale(0, 1),
						BackgroundTransparency = 1,
						Text = s:Computed(function(use): string
							local n = use(now)
							return if n then n.title else ""
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = textColor,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
					}),
					s:New("TextLabel")({
						Name = "Metres",
						LayoutOrder = 2,
						Size = UDim2.fromScale(0, 1),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						Text = caption,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = Theme.Iron.TextMuted,
					}),
				},
			}),
			s:New("Frame")({
				Name = "Line",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 7, 1, -3),
				Size = UDim2.new(1, -8, 0, 22),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, 5),
					}),
					s:New("TextLabel")({
						Name = "Text",
						LayoutOrder = 1,
						Size = UDim2.fromScale(0, 1),
						BackgroundTransparency = 1,
						Text = s:Computed(function(use): string
							local n = use(now)
							return if n then n.text else ""
						end),
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = actionColor,
						TextStrokeTransparency = 0.4,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
					}),
					s:New("TextLabel")({
						Name = "Count",
						LayoutOrder = 2,
						Size = UDim2.fromScale(0, 1),
						AutomaticSize = Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						Text = s:Computed(function(use): string
							local n = use(now)
							return if n and n.progress then n.progress else ""
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = actionColor,
						TextStrokeTransparency = 0.4,
					}),
				},
			}),
			s:New("TextLabel")({
				Name = "Arrow",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -2, 0, 3),
				Size = UDim2.fromOffset(COMPASS, COMPASS),
				BackgroundTransparency = 1,
				Text = "▲", -- W28: the glyph the tutorial hint draws too ("⬆" is not in Builder Sans)
				TextScaled = true,
				FontFace = Theme.Fonts.BodyBold,
				TextColor3 = Theme.Brass.Bright,
				TextStrokeTransparency = 0.3,
				Visible = compassShown,
				Rotation = s:Computed(function(use): number
					return use(arrow) or 0
				end),
			}),
		}
	end

	-- Owner 2026-10-21: a group header with its arrow, the name and a short summary on the right; a click folds or
	-- unfolds the group. Returns whether the group is open. Package A (owner 2026-11-10): a Hud/PanelHeader line.
	local function groupHeader(
		s: Scope,
		out: { Instance },
		order: number,
		group: string,
		label: string,
		summary: string?,
		foldNow: any
	): boolean
		local isFolded = TrackerFold.isFolded(foldNow, group)
		table.insert(
			out,
			PanelHeader.new(s, {
				Name = `Group_{group}`,
				LayoutOrder = order,
				Title = label,
				Value = summary or "",
				-- package A review: the group's summary is said nowhere else, so it stays while the group is open
				KeepValue = true,
				Open = not isFolded,
				Color = Theme.Iron.Heading,
				OnClick = function()
					toggleFold(group)
				end,
			})
		)
		return not isFolded
	end

	-- Q-cele: the flash of an entry whose step was just finished (TrackerPlan): the row lights gold and fades back, a
	-- "✓" pops in front of the name and fades; a rebuild during it carries on from where it is.
	local function runFlash(row: GuiObject, check: TextLabel, start: number, baseColor: Color3, baseAlpha: number)
		local function play()
			if not row.Parent then
				return
			end
			local left = start + TrackerPlan.FLASH_TIME - os.clock()
			if left <= 0 then
				return
			end
			local t = 1 - left / TrackerPlan.FLASH_TIME
			row.BackgroundColor3 = Theme.Mark.Story:Lerp(baseColor, t)
			row.BackgroundTransparency = 0.25 + (baseAlpha - 0.25) * t
			check.TextTransparency = 0
			local scale = check:FindFirstChildOfClass("UIScale")
			if scale and t < 0.3 then
				scale.Scale = 1.6
				TweenService:Create(scale, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
					Scale = 1,
				}):Play()
			end
			local info = TweenInfo.new(left, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
			TweenService:Create(row, info, { BackgroundColor3 = baseColor, BackgroundTransparency = baseAlpha }):Play()
			TweenService:Create(check, info, { TextTransparency = 1 }):Play()
		end
		local wait = start - os.clock()
		if wait > 0 then
			task.delay(wait, play)
		else
			task.defer(play)
		end
	end

	-- Q-cele: the quests of QuestTrack.Shown under the "Now" line, at most TrackerPlan.ROWS_MAX lines, then "+N in
	-- Quests" and the folding "Hunts · Achievements" line.
	-- powroty-kronika: the deed the Kronika offers by itself (AchievementView.suggestion); the row's numbers follow the
	-- counters
	local achCounters = State.Value({ "account", "ach" })
	local achState = scope:Computed(function(use): any
		use(achCounters)
		return AchievementView.read(State.Get({ "account" }), State.Get({ "character" }))
	end)
	local suggested = scope:Computed(function(use): string?
		local row = AchievementView.suggestion(use(achState), Config.Achievements.hudPct)
		return if row then row.id else nil
	end)
	-- 2026-12-27: the list is built again only when something it shows changes. It followed the whole quest branch, the
	-- companion's place, the monsters alive nearby and every point of EXP, so in a fight it was rebuilt all the time: a
	-- click on a quest got lost, an open tooltip vanished, a scrolled list jumped.
	local companionState = State.Value({ "companion" })
	local companionKey = scope:Computed(function(use): string
		local c = use(companionState)
		if type(c) ~= "table" or c.mode ~= "lead" or (c.phase ~= "wait" and c.phase ~= "back") then
			return ""
		end
		return `{c.quest}|{if c.phase == "wait" then "companion.waiting" else "companion.back"}|{c.npc}`
	end)
	-- the EXP missing to the story's level, in whole percent (nil: it does not wait)
	local expValue = State.Value({ "character", "exp" })
	local questParts = {
		State.Value({ "character", "quests", "main" }),
		State.Value({ "character", "quests", "mainDone" }),
		State.Value({ "character", "quests", "side" }),
		State.Value({ "character", "quests", "contract" }),
		State.Value({ "character", "quests", "said" }),
	}
	local waitPct = scope:Computed(function(use): number?
		local q = use(quests)
		local level = use(levelValue) or 1
		if type(q) ~= "table" or type(q.main) == "table" then
			return nil
		end
		local nextQuest, ready = QuestLogic.nextMain(q.mainDone or 0, level)
		if not nextQuest or ready then
			return nil
		end
		local waitLevel = StoryGuide.waitLevel(q, level) or nextQuest.level
		local missing = StoryGuide.waitMissing(level, tonumber(use(expValue)) or 0, waitLevel)
		return math.clamp(math.ceil(missing * 100), 1, 100)
	end)
	local hasCard = scope:Computed(function(use): boolean
		return use(now) ~= nil
	end)
	local lines = scope:Computed(function(use, s: Scope): { Instance }
		for _, part in questParts do
			use(part)
		end
		local q = State.Get({ "character", "quests" })
		local list = {}
		if type(q) ~= "table" or use(collapsed) then
			return list
		end
		local foldNow = use(fold)
		use(openTick)
		local touch = use(Device.Touch)
		local stage: HudReveal.Stage = HudReveal.stage(use(tutorial))
		local function revealed(id: string): boolean
			return HudReveal.trackerGroup(id, stage)
		end
		local rowHeight = if touch then ROW_TOUCH else ROW_PC
		local foldSide = if touch then Theme.Size.MinTouch else FOLD_PC
		local order = 0
		local function line(text: string, color: Color3, size: number, font: Font, indent: number?): TextLabel
			order += 1
			local label = s:New("TextLabel")({
				LayoutOrder = order,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				TextWrapped = true,
				Text = text,
				FontFace = font,
				TextSize = size,
				TextColor3 = color,
				TextStrokeTransparency = 0.5,
				TextXAlignment = Enum.TextXAlignment.Left,
				[Children] = if indent then s:New("UIPadding")({ PaddingLeft = UDim.new(0, indent) }) :: any else nil,
			}) :: TextLabel
			table.insert(list, label)
			return label
		end
		local function gap()
			order += 1
			table.insert(
				list,
				s:New("Frame")({
					LayoutOrder = order,
					Size = UDim2.new(1, 0, 0, 4),
					BackgroundTransparency = 1,
				})
			)
		end
		local function npcName(npcId: string?): string
			return npcNameOf(use, npcId)
		end
		-- S101b: the quest companion's state under its quest
		local companion = string.split(use(companionKey), "|")
		local function companionLine(questId: string)
			if companion[1] == questId and companion[3] then
				line(
					Text.get(use, companion[2], { npc = npcName(companion[3]) }),
					Theme.Brass.Bright,
					Theme.TextSize.Small,
					Theme.Fonts.BodyMedium,
					INDENT
				)
			end
		end
		-- S29 / Q-cele: the steps that turned done since the last build flash their entry once (TrackerPlan paces
		-- them: one entry after another, not again within its cooldown), with a short chime
		local function track(key: string, rowList: QuestRows.List)
			local fresh = QuestRows.newlyDone(seen, key, rowList)
			if #fresh == 0 then
				return
			end
			local clockNow = os.clock()
			local start = TrackerPlan.flashAt(flashes, key, clockNow)
			if start == nil then
				return
			end
			flashStart[key] = start
			task.delay(math.max(0, start - clockNow), function()
				Sounds.key("ui.quest.accept", 0.5)
			end)
		end

		-- Q-cele: an unfolded entry shows "✓ Done: n", the current step (with its count in a label of its own) and the
		-- next ones dimmed (TrackerPlan.steps); a complete quest says "Return to: <NPC>" in gold.
		local function objectives(rowList: QuestRows.List, focusStep: number?)
			local steps = TrackerPlan.steps(rowList.rows, focusStep)
			if steps.done > 0 and not rowList.complete then
				line(
					`{QuestRows.DONE_MARK} {Text.get(use, "tracker.steps.done", { n = steps.done })}`,
					Theme.Iron.Success,
					Theme.TextSize.Small,
					Theme.Fonts.BodyMedium,
					INDENT
				)
			end
			for _, step in steps.rows do
				local row = rowList.rows[step.index]
				local full = QuestRows.line(row)
				local head, count = QuestRows.oneLine(full, row.have, row.need)
				local color = if step.state == "now" then Theme.Iron.Text else Theme.Iron.TextMuted
				local long = (utf8.len(head) or #head) + (if count then #count + 1 else 0) > OBJECTIVE_CHARS
				local function part(name: string, text: Fusion.UsedAs<string>, fill: boolean): TextLabel
					return s:New("TextLabel")({
						Name = name,
						LayoutOrder = if fill then 1 else 2,
						Size = UDim2.fromScale(0, 1),
						AutomaticSize = if fill then Enum.AutomaticSize.None else Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						Text = text,
						FontFace = if step.state == "now" then Theme.Fonts.BodyMedium else Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = if not fill and step.state == "now" then Theme.Brass.Bright else color,
						TextStrokeTransparency = 0.5,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = if fill then Enum.TextTruncate.AtEnd else Enum.TextTruncate.None,
						TextWrapped = fill and long,
						[Children] = if fill
							then s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }) :: any
							else nil,
					}) :: TextLabel
				end
				local name = part("Name", head, true)
				local labels = { name }
				if count then
					-- Q-cele: "3/8 · in the area 4" (the count stays whole, the name is cut)
					table.insert(
						labels,
						part(
							"Count",
							s:Computed(function(u): string
								return count .. liveOf(u, row)
							end),
							false
						)
					)
				end
				order += 1
				table.insert(
					list,
					s:New("Frame")({
						Name = "Objective",
						LayoutOrder = order,
						Size = UDim2.new(1, 0, 0, if long then OBJECTIVE_LONG else OBJECTIVE),
						BackgroundTransparency = 1,
						[Children] = {
							s:New("UIPadding")({ PaddingLeft = UDim.new(0, INDENT) }),
							s:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								SortOrder = Enum.SortOrder.LayoutOrder,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								Padding = UDim.new(0, 4),
							}),
							labels :: any,
						},
					})
				)
				-- package A: a cut objective, and one whose area the line leaves out, keeps its whole text in the
				-- tooltip (a phone's narrow tracker cuts the name in pixels too)
				local shown = if count then `{head} {count}` else head
				if shown ~= full or touch then
					Tooltip.attach(s, name, full)
				end
			end
			if rowList.complete then
				local back = QuestText.returnTo(use, rowList)
				if back ~= "" then
					local label = line(back, Theme.Mark.Ready, Theme.TextSize.Small, Theme.Fonts.BodyBold, INDENT)
					s:New("UIStroke")({ Color = Theme.Iron.Success, Transparency = GLOW_TRANSPARENCY, Parent = label })
				end
			end
		end

		-- one entry: a single line; a click on its name leads to it (or, led already, folds / unfolds it); the triangle
		-- folds / unfolds it (openRows, this session)
		local level = use(levelValue) or 1
		local leadKey = use(QuestTrack.Lead)
		local guiding = use(QuestTrack.Guiding)
		-- 2026-12-31: PC and tablet: the led quest is the card on top, here only its unfolded steps
		local cards = not use(PhoneLayout.Compact)
		local function entry(e: Entry)
			order += 1
			local key = e.key
			local isOpen = e.body ~= nil and (if openRows[key] ~= nil then openRows[key] else e.openFirst == true)
			local hasBody = e.body ~= nil
			local focused = e.focused == true
			if focused and cards then
				local start = flashStart[key]
				if start and cardCheck and TrackerPlan.flashPhase(start, os.clock()) ~= nil then
					runFlash(card, cardCheck, start, CARD_COLOR, CARD_ALPHA)
				elseif start then
					flashStart[key] = nil
				end
				if e.body and openRows[key] == true then
					e.body()
				end
				if e.below then
					e.below()
				end
				return
			end
			local lead = if e.focusable
					and props
					and props.Track
				then leadIcon(s, focused and guiding, function(): QuestTrack.Focus
					return e.focus
				end)
				else nil
			local baseColor = Theme.Iron.Raised
			local baseAlpha = if focused then LED_TRANSPARENCY else 1
			local function toggle()
				openRows[key] = not isOpen
				openTick:set(Fusion.peek(openTick) + 1)
			end
			local check = s:New("TextLabel")({
				Name = "Check",
				LayoutOrder = 0,
				-- 2026-12-29: over the kind's picture where the line has one (its room went to the lead icon)
				Size = UDim2.new(0, if e.art then 0 else 14, 1, 0),
				BackgroundTransparency = 1,
				Text = QuestRows.DONE_MARK,
				TextTransparency = 1,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Mark.Ready,
				[Children] = s:New("UIScale")({ Scale = 1 }),
			}) :: TextLabel
			-- touch: a long press shows the tooltip, so its release does not lead
			local pressedAt: number? = nil
			local name = s:New("TextButton")({
				Name = "Name",
				LayoutOrder = 1,
				Size = UDim2.fromScale(0, 1),
				AutoButtonColor = false,
				BackgroundTransparency = 1,
				Text = e.text,
				TextYAlignment = if e.place then Enum.TextYAlignment.Top else Enum.TextYAlignment.Center,
				FontFace = if focused then Theme.Fonts.BodyBold else Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				-- 2026-12-31: a quest to choose from stays quiet; one ready to hand in keeps its green
				TextColor3 = if focused or e.color == Theme.Mark.Ready then e.color else Theme.Iron.TextMuted,
				TextStrokeTransparency = 0.5,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				[OnEvent("InputBegan")] = function(input: InputObject)
					pressedAt = if input.UserInputType == Enum.UserInputType.Touch then os.clock() else nil
				end,
				[OnEvent("Activated")] = function()
					local heldFor = if pressedAt then os.clock() - pressedAt else 0
					pressedAt = nil
					if heldFor >= LONG_PRESS then
						return
					end
					if e.focusable and not focused and props and props.Track then
						Sounds.play("click")
						props.Track(e.focus)
					elseif hasBody then
						toggle()
					end
				end,
				[Children] = {
					s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
					s:New("UIPadding")({
						PaddingLeft = UDim.new(0, if e.art then KIND + 4 else 0),
						PaddingTop = UDim.new(0, if e.place then 2 else 0),
						PaddingBottom = UDim.new(0, if e.place then 2 else 0),
					}),
					if e.place
						then s:New("TextLabel")({
							Name = "Place",
							AnchorPoint = Vector2.new(0, 1),
							Position = UDim2.fromScale(0, 1),
							Size = UDim2.new(1, 0, 0, PLACE_LINE + 2),
							BackgroundTransparency = 1,
							Text = e.place,
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Caption,
							TextColor3 = Theme.Iron.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}) :: any
						else nil,
					if e.art
						then ArtIcon(s, {
							Name = "Kind",
							Key = e.art,
							Glyph = e.glyph or "◆",
							GlyphColor = e.color,
							AnchorPoint = Vector2.new(0, 0.5),
							Position = UDim2.new(0, -(KIND + 4), 0.5, 0),
							Size = UDim2.fromOffset(KIND, KIND),
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
						}) :: any
						else nil,
				},
			}) :: TextButton
			Tooltip.attach(
				s,
				name,
				if e.focusable and not focused then `{e.tip}\n{Text.get(use, "tracker.pick.walk")}` else e.tip
			)
			local row = s:New("Frame")({
				Name = key,
				LayoutOrder = order,
				Size = UDim2.new(1, 0, 0, rowHeight + (if e.place then PLACE_LINE else 0)),
				BackgroundColor3 = baseColor,
				BackgroundTransparency = baseAlpha,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIPadding")({ PaddingLeft = UDim.new(0, 2) }),
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, 4),
					}),
					check,
					name,
					if PanelHeader.showsValue(e.progress, isOpen)
						then s:New("TextLabel")({
							Name = "Progress",
							LayoutOrder = 2,
							Size = UDim2.fromScale(0, 1),
							AutomaticSize = Enum.AutomaticSize.X,
							BackgroundTransparency = 1,
							Text = e.progress,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = if e.progress == QuestRows.DONE_MARK
								then Theme.Mark.Ready
								elseif focused then Theme.Brass.Bright
								else Theme.Iron.TextMuted,
							TextStrokeTransparency = 0.5,
						}) :: any
						else nil,
					lead :: any,
					if hasBody
						then s:New("TextButton")({
							Name = "Fold",
							LayoutOrder = 4,
							Size = UDim2.new(0, foldSide, 1, 0),
							AutoButtonColor = false,
							BackgroundTransparency = 1,
							Text = "",
							[OnEvent("Activated")] = toggle,
							[Children] = foldMark(s, isOpen),
						}) :: any
						else nil,
				},
			}) :: Frame
			local start = flashStart[key]
			if start and TrackerPlan.flashPhase(start, os.clock()) ~= nil then
				runFlash(row, check, start, baseColor, baseAlpha)
			elseif start then
				flashStart[key] = nil
			end
			if lead then
				Tooltip.attach(
					s,
					lead,
					Text.get(use, if e.focused and guiding then "tracker.pick.off" else "tracker.pick.walk")
				)
			end
			table.insert(list, row)
			if isOpen and e.body then
				e.body()
			end
			if e.below then
				e.below()
			end
		end

		-- the entry of one shown quest key (nil: nothing to draw for it)
		local main = q.main
		local mainQuest = if type(main) == "table" then Quests.Main.get(main.id) else nil
		local activeSides = SideQuests.activeOf(q)
		local function sideEntry(id: string): Entry?
			local sideQuest = Quests.npcQuest(id) :: any
			local progressEntry = activeSides[id]
			if not sideQuest or type(progressEntry) ~= "table" then
				return nil
			end
			local key = `side:{sideQuest.id}`
			local rowList = QuestText.rows(use, sideQuest.objectives, progressEntry.progress, sideQuest.turnIn)
			track(key, rowList)
			local title = Text.get(use, `quest.{sideQuest.id}.title`)
			local tip = { title }
			for _, row in rowList.rows do
				table.insert(tip, QuestRows.line(row))
			end
			local isLed = leadKey == key
			local goal = QuestText.goalLine(use, sideQuest, progressEntry.progress, q)
			return {
				key = key,
				art = UiArt.mapIcon("quest"),
				glyph = "◆",
				text = title,
				progress = QuestRows.compact(rowList),
				color = if rowList.complete then Theme.Mark.Ready else Theme.Mark.Side,
				tip = table.concat(tip, "\n"),
				focus = { kind = "side", id = id },
				focusable = true,
				focused = isLed,
				body = function()
					objectives(rowList, goal.index)
				end,
				below = function()
					companionLine(sideQuest.id)
				end,
			}
		end
		local function contractEntry(t: Contracts.Taken): Entry
			local map = use(mapValue)
			local target = QuestText.contractTarget(t.contract, t.entry, level, map)
			local turnIn = if target and target.npc then target.npc else Contracts.BOARD
			local key = `contract:{t.contract.id}`
			local rowList = QuestText.rows(use, t.contract.objectives, t.entry.progress, turnIn)
			track(key, rowList)
			local lookup = lookupOf(use)
			local tip = { QuestText.contractTitle(lookup, t.contract) }
			for _, row in rowList.rows do
				table.insert(tip, QuestRows.line(row))
			end
			local back = if rowList.complete then QuestText.returnTo(use, rowList) else ""
			table.insert(tip, if back ~= "" then back else Text.get(use, "contract.whereTurnIn.short"))
			local first = if leadKey == QuestFocus.CONTRACT then contractOf(use, q, leadKey) else nil
			local isLed = leadKey == key or (first ~= nil and first.contract.id == t.contract.id)
			-- owner 2026-12-29: the row names the place too (a second, smaller line), the kills count only there
			local place = Areas.areaById(t.contract.area)
			local name = QuestText.contractMonster(lookup, t.contract)
			return {
				key = key,
				focus = { kind = "contract", id = t.contract.id },
				focusable = true,
				focused = isLed,
				art = UiArt.hudIcon("target"),
				glyph = "◈",
				text = name,
				place = if place then Text.get(use, place.nameKey) else nil,
				progress = QuestRows.compact(rowList),
				color = if rowList.complete then Theme.Mark.Ready else Theme.Mark.Repeat,
				tip = table.concat(tip, "\n"),
				body = function()
					objectives(rowList, nil)
				end,
			}
		end
		local function storyEntry(): Entry?
			if mainQuest and main then
				if not use(QuestTrack.Tracked) or not table.find(use(QuestTrack.Shown), QuestFocus.MAIN) then
					return nil
				end
				local key = `main:{mainQuest.id}`
				local rowList = QuestText.rows(use, mainQuest.objectives, main.progress, mainQuest.turnIn)
				track(key, rowList)
				local title = Text.get(use, `quest.{mainQuest.id}.title`)
				local tip = { title, Text.get(use, "quest.tracker.from", { npc = npcName(mainQuest.giver) }) }
				for _, row in rowList.rows do
					table.insert(tip, QuestRows.line(row))
				end
				local isLed = leadKey == QuestFocus.MAIN
				local goal = QuestText.goalLine(use, mainQuest, main.progress, q)
				return {
					key = key,
					focus = nil,
					focusable = true,
					focused = isLed,
					art = UiArt.service("story"),
					glyph = "★",
					text = title,
					progress = QuestRows.compact(rowList),
					color = if rowList.complete then Theme.Mark.Ready else Theme.Mark.Story,
					tip = table.concat(tip, "\n"),
					body = function()
						objectives(rowList, goal.index)
					end,
					below = function()
						companionLine(mainQuest.id)
					end,
				}
			end
			local nextQuest, ready = QuestLogic.nextMain(q.mainDone or 0, level)
			if nextQuest and ready then
				local title = Text.get(use, `quest.{nextQuest.id}.title`)
				local from = Text.get(use, "quest.obj.talk", { npc = npcName(nextQuest.giver) })
				return {
					key = `next:{nextQuest.id}`,
					art = UiArt.hudIcon("st_new"),
					glyph = "!",
					text = title,
					color = Theme.Mark.Story,
					tip = `{title}\n{from}`,
				}
			elseif nextQuest then
				-- owner 2026-12-10 (the first hour): the story waits for a level; the tip sends the player to the side
				-- quests (the golden guide leads, Logic/StoryGuide).
				-- start-R02 (audit P8): how much EXP is still missing (a thin bar) and what the arrow leads to now
				local waitLevel = StoryGuide.waitLevel(q, level) or nextQuest.level
				local pct = use(waitPct) or 100
				local waitText = Text.get(use, "quest.tracker.storyWait", { level = waitLevel })
				local missText = Text.get(use, "quest.tracker.storyWaitMissing", { pct = pct })
				local lead = use(StoryGuideState.Lead)
				local leadText: string? = nil
				if lead and lead.quest then
					leadText = Text.get(
						use,
						"quest.tracker.storyWaitLead",
						{ quest = Text.get(use, `quest.{lead.quest}.title`) }
					)
				elseif lead and lead.npc then
					leadText = Text.get(use, "quest.tracker.storyWaitLead", { quest = npcName(lead.npc) })
				end
				local tipText = Text.get(use, "quest.tracker.storyWaitTip")
				return {
					key = `wait:{nextQuest.id}`,
					text = `{waitText} · {missText}`,
					color = Theme.Iron.TextMuted,
					tip = `{waitText} · {missText}\n{leadText or tipText}`,
					openFirst = true,
					body = function()
						order += 1
						table.insert(
							list,
							s:New("Frame")({
								Name = "StoryWaitBar",
								LayoutOrder = order,
								Size = UDim2.new(1, 0, 0, 8),
								BackgroundTransparency = 1,
								[Children] = {
									s:New("UIPadding")({
										PaddingLeft = UDim.new(0, INDENT),
										PaddingRight = UDim.new(0, INDENT),
										PaddingTop = UDim.new(0, 2),
										PaddingBottom = UDim.new(0, 2),
									}),
									Bar(s, {
										Name = "Progress",
										Size = UDim2.fromScale(1, 1),
										Value = 1 - pct / 100,
										Max = 1,
										Color = Theme.Brass.Bright,
										Surface = "iron",
									}),
								},
							})
						)
						line(
							leadText or tipText,
							if leadText then Theme.Brass.Bright else Theme.Iron.TextMuted,
							Theme.TextSize.Small,
							Theme.Fonts.Body,
							INDENT
						)
					end,
				}
			end
			return nil
		end

		-- the entries: the story first, then every other quest under way (QuestTrack.Shown), one line each
		if revealed("quests") then
			local story = storyEntry()
			-- UI review 2: a story quest to take stands once, in the "Now" line, while that line shows it
			local lead = QuestFocus.parse(use(QuestTrack.Lead))
			local inNow = story ~= nil
				and string.sub(story.key, 1, 5) == "next:"
				and (lead == nil or lead.kind == "main")
			local entries: { Entry } = {}
			if story and not inNow then
				table.insert(entries, story)
			end
			for _, key in use(QuestTrack.Shown) do
				local ref = QuestFocus.parse(key)
				if ref and ref.kind == "side" then
					local e = sideEntry(ref.id :: string)
					if e then
						table.insert(entries, e)
					end
				elseif ref and ref.kind == "contract" then
					local t = contractOf(use, q, key)
					if t then
						table.insert(entries, contractEntry(t))
					end
				end
			end
			-- the led quest's steps stand right under its card, then the quests to choose from under a rule
			if cards then
				for i, e in entries do
					if e.focused then
						table.remove(entries, i)
						entry(e)
						break
					end
				end
				if #entries > 0 and use(hasCard) then
					order += 1
					table.insert(
						list,
						s:New("Frame")({
							Name = "Rule",
							LayoutOrder = order,
							Size = UDim2.new(1, 0, 0, RULE),
							BackgroundTransparency = 1,
							[Children] = s:New("Frame")({
								AnchorPoint = Vector2.new(0.5, 0.5),
								Position = UDim2.fromScale(0.5, 0.5),
								Size = UDim2.new(1, -8, 0, 1),
								BackgroundColor3 = Theme.Iron.Rule,
								BorderSizePixel = 0,
							}),
						})
					)
				end
			end
			for _, e in entries do
				entry(e)
			end
		end
		-- powroty-kronika: the one deed the Kronika offers by itself (AchievementView.suggestion), folded
		local deedId = if revealed("ach") then use(suggested) else nil
		if deedId then
			if order > 0 then
				gap()
			end
			order += 1
			if groupHeader(s, list, order, "extras", Text.get(use, "tracker.extra.ach", { n = 1 }), nil, foldNow) then
				local row = s:Computed(function(use2): AchievementView.Row?
					return AchievementView.detail(use2(achState), deedId)
				end)
				table.insert(list, deedRow(s, row, deedId, if touch then Theme.Size.RowHeight else ACH_ROW, props))
			end
		end
		return list
	end)

	-- S156: the saved place and size (UI/HudDrag: the entry being dragged until the save comes back)
	local function widthOf(use: Fusion.Use, e: HudLayout.Entry?): number
		return if e and e.w then e.w elseif use(PhoneLayout.Compact) then PhoneHud.TRACKER_WIDTH else WIDTH
	end
	-- Owner 2026-12-08 (POPRAWKI1 #8, "moving and sizing the tracker is buggy"; Studio console: Fusion's
	-- possiblyOutlives warnings from HudDrag's `placed` on every move of a drag): everything the drag handle's place
	-- check reads (through the height below) is made before the handle, so it is never destroyed before the handle's
	-- Computeds (a scope cleans up its last object first), and the height takes the entry being checked, not the
	-- handle's own one.
	local contentHeight = scope:Value(0)
	-- Package A review (owner 2026-11-10): on touch the header line is Hud/PanelHeader's height (44 on a tablet, a
	-- phone's stack line of 52) with its buttons Theme.Size.MinTouch tall; a phone drops the paddings round it, so the
	-- folded tracker is exactly one line of the stack (PhoneHud.LINE). It stood 28 high: a 42-px line, 28-px taps.
	local touch = Device.Touch
	local header = scope:Computed(function(use): number
		return if use(touch) then PanelHeader.height(true, use(PhoneLayout.Compact)) else HEADER
	end)
	local padTop = scope:Computed(function(use): number
		return if use(PhoneLayout.Compact) then 0 else PAD_TOP
	end)
	local padBottom = scope:Computed(function(use): number
		return if use(PhoneLayout.Compact) then 0 else PAD_BOTTOM
	end)
	-- the folded tracker (its header line and the paddings), and the frame round an open one's body
	local function lineOf(use: Fusion.Use): number
		return use(padTop) + use(header) + use(padBottom)
	end
	local function chromeOf(use: Fusion.Use): number
		return lineOf(use) + GAP
	end
	-- the body of a tracker with entry `e` at `top` whose list may reach down to `floor` (a sized one keeps its height,
	-- the list scrolls inside; owner 2026-10-22: never past the floor, HudStack.trackerBody)
	local function bodyTo(use: Fusion.Use, e: HudLayout.Entry?, top: number, floor: number): number
		local isTouch = use(touch)
		local most = TrackerPlan.bodyMax(cardHeight(use) + RULE + GAP, if isTouch then ROW_TOUCH else ROW_PC, GAP)
		local content = math.min(use(contentHeight), most)
		return HudStack.trackerBody(top, floor, chromeOf(use), content, if e then e.h else nil)
	end
	-- the floor of a tracker with entry `e` moved to `at`: the bottom of the screen (a phone: of its stack), at least a
	-- few lines under its top, but above the corner's buttons in its lane (owner 2026-10-22: a tracker moved near its
	-- built-in place ran into the PvP toggle; HudStack.floorUnder)
	local function movedFloor(use: Fusion.Use, e: HudLayout.Entry?, at: Vector2): number
		local size = use(Scale.HudSize)
		local compact = use(PhoneLayout.Compact) == true
		local screen = size.Y - (if compact then PhoneHud.STACK_BOTTOM else 24)
		local bottom = math.max(at.Y + 80 + chromeOf(use), screen)
		-- owner 2026-12-08 (POPRAWKI1 #8): the list also ends over the places the HUD keeps (the message zone, the card
		-- slot; Logic/HudLayout.reserved) under it, so a moved tracker fits where it is dropped instead of being refused
		local under = table.clone(use(HudSlots.Corner))
		for _, r in HudLayout.reserved(size.X, size.Y, use(touch) == true, compact, true) do
			table.insert(under, r)
		end
		return HudStack.floorUnder(at.X, at.X + widthOf(use, e), at.Y, bottom, under)
	end
	-- the height of a tracker with entry `e` moved to `at`
	local function movedHeight(use: Fusion.Use, e: HudLayout.Entry?, at: Vector2): number
		local folded = use(collapsed)
		local body = if folded then 0 else bodyTo(use, e, at.Y, movedFloor(use, e, at))
		return lineOf(use) + (if folded then 0 else GAP + body)
	end
	-- package A review (owner 2026-11-10): a saved place is checked with the height the tracker has there as the player
	-- folded it, not with the height drawn while the column folds it (UI/HudDrag)
	local handle = HudDrag.new(
		scope,
		ELEMENT,
		widthOf,
		function(use: Fusion.Use, e: HudLayout.Entry, x: number, y: number): number
			return movedHeight(use, e, Vector2.new(x, y))
		end
	)
	local entry = handle.entry
	local width = scope:Computed(function(use): number
		return widthOf(use, use(entry))
	end)
	local corner = handle.corner
	-- owner 2026-10-21: the built-in place in the HUD column (UI/HudSlots): under the event panels, over the corner's
	-- buttons (PC) or the sprint row (touch); a moved tracker is in the panels' way instead (they go round it)
	local slot = HudSlots.join(
		scope,
		"questTracker",
		scope:Computed(function(use): HudSlots.Box
			local w = use(width)
			local folded = use(collapsed)
			local at = use(corner)
			if at then
				local h = movedHeight(use, use(entry), at)
				return { shown = true, w = w, h = h, custom = HudSlots.moved(at, w, h, 1) }
			end
			local line = lineOf(use)
			-- round 3: no taller than its list, so the timers stand right under it
			local want = if folded then line else chromeOf(use) + bodyTo(use, use(entry), 0, math.huge)
			return {
				shown = true,
				w = w,
				h = if folded then line else HudStack.TRACKER_MIN,
				line = line,
				want = want,
			}
		end)
	)
	-- package A: folded by the player or, while it has no room, by the column (its header line); nothing while it waits
	-- behind the column's '+N' chip
	local forced = HudSlots.forced(scope, "questTracker")
	local shut = scope:Computed(function(use): boolean
		return use(collapsed) or (use(forced) and use(corner) == nil)
	end)
	local function headerClick()
		if Fusion.peek(forced) and not Fusion.peek(collapsed) then
			-- the column folded it: it stays open in the column before the others
			HudSlots.bring("questTracker")
			if Fusion.peek(forced) and props and props.OpenList then
				props.OpenList() -- even the first of the column it has no room for the list
			end
			return
		end
		toggleFold("all")
	end
	local bodyHeight = scope:Computed(function(use): number
		if use(shut) then
			return 0
		end
		local at = use(corner)
		local e = use(entry)
		if at then
			return bodyTo(use, e, at.Y, movedFloor(use, e, at))
		end
		local place = use(slot)
		return if place then bodyTo(use, e, place.top, place.bottom) else 0
	end)
	local position = HudSlots.position(scope, slot)

	-- UI review 2, round 3: the header is its title and the fold arrow; the grips and the legend come with the pointer
	-- (always on touch, which has none)
	local pointed = scope:Value(false)
	local tools = scope:Computed(function(use): boolean
		return use(touch) == true or use(pointed)
	end)
	local function gripW(use: Fusion.Use): number
		return if use(PhoneLayout.Compact)
			then GRIP_PHONE
			elseif use(touch) then GRIP_TOUCH
			elseif use(pointed) then GRIP
			else 0
	end
	local frame = scope:New("Frame")({
		Name = "QuestTracker",
		[OnEvent("MouseEnter")] = function()
			pointed:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			pointed:set(false)
		end,
		AnchorPoint = Vector2.zero,
		Position = scope:Computed(function(use): UDim2
			local at = use(corner)
			return if at then UDim2.fromOffset(at.X, at.Y) else use(position)
		end),
		Size = scope:Computed(function(use): UDim2
			local body = use(bodyHeight)
			local height = lineOf(use) + (if use(shut) then 0 else GAP + body)
			return UDim2.fromOffset(use(width), height)
		end),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = PanelHeader.ALPHA,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			-- UI review 2: the same frame as the column's other plates, over the paddings below
			scope:New("Frame")({
				Name = "Trim",
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(-PanelHeader.PAD_LEFT, -use(padTop))
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, PanelHeader.PAD_LEFT + PanelHeader.PAD_RIGHT, 1, use(padTop) + use(padBottom))
				end),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					-- one gold thing at a time: the strip goes plain while the led quest's gold card shows
					PanelHeader.trim(
						scope,
						"quests",
						scope:Computed(function(use): boolean
							return not use(PhoneLayout.Compact) and use(now) ~= nil and not use(shut)
						end)
					) :: any,
				},
			}),
			scope:New("UIPadding")({
				PaddingTop = scope:Computed(function(use): UDim
					return UDim.new(0, use(padTop))
				end),
				PaddingBottom = scope:Computed(function(use): UDim
					return UDim.new(0, use(padBottom))
				end),
				PaddingLeft = UDim.new(0, PanelHeader.PAD_LEFT),
				PaddingRight = UDim.new(0, PanelHeader.PAD_RIGHT),
			}),
			scope:New("Frame")({
				Name = "Header",
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(header))
				end),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("TextButton")({
						Name = "MoveGrip",
						-- HUD R02: the layout editor (UI/HudSlots.Editing) moves the tracker, its own grips step aside
						Visible = scope:Computed(function(use): boolean
							return use(tools) and not use(HudSlots.Editing)
						end),
						Size = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(if use(tools) then gripW(use) else GRIP, use(header))
						end),
						BackgroundTransparency = 1,
						-- a phone's grip is the medallion of the "Cele" header (three bars read as the menu button)
						Text = scope:Computed(function(use): string
							return if use(PhoneLayout.Compact) then "" else "≡"
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Iron.TextMuted,
						AutoButtonColor = false,
						[OnEvent("InputBegan")] = function(input: InputObject)
							handle.begin("move", input)
						end,
						[Children] = PanelHeader.medallion(scope, "quests", 22, {
							AnchorPoint = Vector2.new(0.5, 0.5),
							Position = UDim2.fromScale(0.5, 0.5),
							Interactable = false,
							Visible = PhoneLayout.Compact,
						}),
					}),
					-- package A: the tracker's header line (Hud/PanelHeader at the header's own height); Q-cele: on a
					-- phone the "Now" pill stands there instead while there is something to do
					scope:New("Frame")({
						Name = "Title",
						Position = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(gripW(use), 0)
						end),
						-- what the grip and the "Prowadź" button leave
						Size = scope:Computed(function(use): UDim2
							local grip = gripW(use)
							-- UI review 2: the button's room only while it shows, so the "i" and the arrow stand at the end
							local lead = if not use(canGuide)
								then 0
								elseif use(touch) then math.max(GUIDE_W, Theme.Size.MinTouch) + 8
								else GUIDE_W + 8
							return UDim2.new(1, -(grip + lead), 1, 0)
						end),
						Visible = scope:Computed(function(use): boolean
							return not (use(PhoneLayout.Compact) and use(now) ~= nil)
						end),
						BackgroundTransparency = 1,
						[Children] = PanelHeader.new(scope, {
							Kind = "quests", -- UI review 2: the medallion of the column's other plates
							Title = Text.T(scope, "tracker.title"),
							-- Q-cele: the legend of the marks (cele.md §7)
							Info = Text.T(scope, "questTracker.legend"),
							InfoShown = tools,
							Open = scope:Computed(function(use): boolean
								return not use(shut)
							end),
							Color = Theme.Iron.Heading,
							Height = header,
							OnClick = headerClick,
						}),
					}),
					scope:New("TextButton")({
						Name = "Pill",
						Position = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(gripW(use), 0)
						end),
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(1, -gripW(use), 1, 0)
						end),
						Visible = scope:Computed(function(use): boolean
							return use(PhoneLayout.Compact) == true and use(now) ~= nil
						end),
						AutoButtonColor = false,
						BackgroundColor3 = Theme.Iron.Raised,
						BackgroundTransparency = 0.35,
						Text = "",
						[OnEvent("Activated")] = function()
							Sounds.play("click")
							headerClick()
						end,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
							scope:New("UIPadding")({ PaddingRight = UDim.new(0, 4) }),
							nowContent(scope) :: any,
						},
					}),
					scope:New("TextButton")({
						Name = "Guide",
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.fromScale(1, 0.5),
						Size = scope:Computed(function(use): UDim2
							local side = Theme.Size.MinTouch
							return if use(touch)
								then UDim2.fromOffset(math.max(GUIDE_W, side), side)
								else UDim2.fromOffset(GUIDE_W, GUIDE_H)
						end),
						BackgroundColor3 = Theme.Mark.Primary,
						BackgroundTransparency = 0.1,
						Text = Text.T(scope, "tracker.lead"),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.MarkInk,
						Visible = scope:Computed(function(use): boolean
							return use(canGuide) and not use(PhoneLayout.Compact)
						end),
						[OnEvent("Activated")] = guide,
						[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					}),
				},
			}),
			scope:New("ScrollingFrame")({
				Name = "Body",
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(header) + GAP)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, SCROLL_BAR, 0, use(bodyHeight)) -- the bar in the padding, the lines to its edge
				end),
				Visible = scope:Computed(function(use): boolean
					return not use(shut)
				end),
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				ScrollingDirection = Enum.ScrollingDirection.Y,
				ScrollBarThickness = SCROLL_BAR,
				ScrollBarImageColor3 = Theme.Iron.Rule,
				VerticalScrollBarInset = Enum.ScrollBarInset.Always,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 3),
						[OnChange("AbsoluteContentSize")] = function(size: Vector2)
							contentHeight:set(size.Y / Scale.get())
						end,
					}),
					-- the led quest's card on top (PC, tablet), the phone's "Prowadź" under its pill
					card :: any,
					scope:New("TextButton")({
						Name = "PhoneGuide",
						LayoutOrder = -1,
						Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
						Visible = scope:Computed(function(use): boolean
							return use(PhoneLayout.Compact) == true and use(canGuide)
						end),
						BackgroundColor3 = Theme.Mark.Primary,
						BackgroundTransparency = 0.1,
						Text = Text.T(scope, "tracker.lead"),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.MarkInk,
						[OnEvent("Activated")] = guide,
						[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					}),
					lines :: any,
				},
			}),
			scope:New("TextButton")({
				Name = "SizeGrip",
				-- HUD R02: the layout editor (UI/HudSlots.Editing) moves the tracker, its own grips step aside
				Visible = scope:Computed(function(use): boolean
					return use(tools) and not use(shut) and not use(HudSlots.Editing)
				end),
				AnchorPoint = Vector2.new(1, 1),
				Position = scope:Computed(function(use): UDim2
					return UDim2.new(1, 3, 1, use(padBottom) - 4)
				end),
				Size = UDim2.fromOffset(18, 18),
				BackgroundTransparency = 1,
				Text = "↘",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.TextMuted,
				AutoButtonColor = false,
				[OnEvent("InputBegan")] = function(input: InputObject)
					handle.begin("size", input)
				end,
			}),
		},
	}) :: Frame
	handle.bind(frame)
	-- UI plan phase 2 (Studio audit 2026-10-31): out of sight while an open window covers it (UI/HudCover); Studio
	-- check 2026-10-31: under any open window (the backpack stood beside it), so a window is the one thing to read
	local over = HudCover.covered(scope, frame)
	-- package A: and not while it waits behind the column's '+N' chip
	local placed = HudSlots.visible(scope, slot, true, corner)
	local covered = scope:Computed(function(use): boolean
		return use(over) or use(HudCover.Open) or not use(placed)
	end)
	scope:Observer(covered):onBind(function()
		frame.Visible = not Fusion.peek(covered)
	end)
	return frame
end

return QuestTracker
