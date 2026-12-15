--!strict
-- Quest tracker (DESIGN §20, right side under the minimap): the tracked side quest (S27, QuestTrack.Focus) and the
-- main quest with their objectives and an arrow towards the tracked one's target (an NPC or a place on this map, or the portal leading to the target map), plus the
-- daily contracts. The header collapses it. Elite II timers moved to Hud/Elite2Timer (FIX 2026-10-09); UI plan phase 3:
-- they are back as the tracker's last group ("e2", Hud/Elite2Timer lines). S99: the hunting
-- contract between the story and the daily contracts (on top with the arrow when tracked; the next one to take with
-- "From: Contract board"; nothing while waiting for a level or after the 99th; S134k: up to three active ones and "+N").
-- S101b: targets follow the saved
-- answers (QuestText `quests`), and a quest with a companion shows "<NPC> is waiting for you" / "went back".
-- S151b: the tracked achievements (character.ach.track, at most Config.Achievements.trackMax) under the quests: the
-- name, "value / goal" and a thin bar; a click opens the achievements window on it. A row listens only to its own
-- counter; on a phone Config.Achievements.trackPhone of them show until "+N" unfolds the rest. Collapses with the
-- tracker.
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
-- achievements only, each group from the highest level to the lowest (the tracked one first).
-- Package A review (owner 2026-11-10): an objective's count stays whole ("0/12" read "0/1…"): only the name before it
-- is cut (QuestRows.oneLine), the count stands in a label of its own after it, so a narrow tracker cuts the name in
-- pixels too, never the count, and the area after the count is in the tooltip with the whole line.
-- HUD R02 kolumna (audit hud.kolumna P1, P3, P5; owner 2026-12-15: smaller, the screen free): the tracker is a plate of
-- the column (PanelHeader.plate, Kind "quests": the scroll medallion, the column's one width). One level of folding:
-- the quests stand right under "Goals" (no "Quests" group header; its old fold is ignored), sorted from the highest
-- level, each with a "Lv 38" plaque; the tracked one glows amber. The hunting contracts and the achievements are thin
-- captions ("HUNTING CONTRACTS 1/2", PanelHeader.caption) that fold their rows. The move "≡" and size "↘" grips show
-- only while the pointer is over the tracker on PC (the layout editor moves it on every device, UI/Screens/HudEditor).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local AchData = require(ReplicatedStorage.Shared.Data.Achievements)
local AchievementView = require(ReplicatedStorage.Shared.Logic.AchievementView)
local Achievements = require(ReplicatedStorage.Shared.Logic.Achievements)
local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.Parent.Device)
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
local QuestLogic = require(ReplicatedStorage.Shared.Logic.QuestLogic)
local StoryGuide = require(ReplicatedStorage.Shared.Logic.StoryGuide)
local QuestRows = require(ReplicatedStorage.Shared.Logic.QuestRows)
local QuestText = require(script.Parent.Parent.Parent.QuestText)
local QuestTrack = require(script.Parent.Parent.Parent.QuestTrack)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local TrackerFold = require(ReplicatedStorage.Shared.Logic.TrackerFold)

local Children, OnChange, OnEvent = Fusion.Children, Fusion.OnChange, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- S156: the frame of the tracker around its scrolling body (PC; touch: `header` in the function)
local HEADER = 28
local GAP = 3
local PAD_TOP, PAD_BOTTOM = 6, 8
local GRIP = 22
local GRIP_LINGER = 0.35 -- HUD R02: seconds the grips stay after the pointer leaves (to reach the tab)
local GUIDE_W, GUIDE_H = 30, 28
local ARROW = 28
local ELEMENT = "questTracker"
-- S29: a finished objective pulses for this long (seconds), then keeps a soft green glow.
local PULSE_TIME = 1
local GLOW_TRANSPARENCY = 0.6
-- Owner 2026-10-21: one line per entry, group headers (PC / touch heights), the indent of an unfolded entry's lines
local ROW_PC, ROW_TOUCH = 22, 28
local INDENT = 12
-- an objective's line (Theme.TextSize.Small and a little room)
local OBJECTIVE = 20
local LONG_PRESS = 0.45 -- Components/Tooltip: a touch held this long shows the tooltip
-- owner 2026-12-08: the active side quests the tracker lists (then "+N in Quests")
local SIDE_SHOWN = 5

-- World position the arrow points to (nil = hide the arrow).
local function aimPoint(target: QuestTrack.Target?): Vector3?
	if not target then
		return nil
	end
	local mapId = State.Get({ "character", "location", "map" })
	local here = Maps.get(mapId or "")
	if not here then
		return nil
	end
	if target.map == here.id then
		if target.x and target.z then
			return Vector3.new(here.offset.x + target.x, 0, here.offset.z + target.z)
		end
		return nil
	end
	-- Another map: the next way out on the route there (S25: Logic/MapRoute over Data/Portals).
	local exit = MapRoute.nextExit(here.id, target.map, MapSketch.isBuilt)
	if exit then
		return Vector3.new(here.offset.x + exit.x, 0, here.offset.z + exit.z)
	end
	return nil
end

export type Props = {
	-- S25: "Guide" to the tracked quest's target (NavController).
	Guide: ((target: QuestTrack.Target) -> ())?,
	-- Owner 2026-12-08 (POPRAWKI1 #8): an entry's "→" sets the quest the arrow, the minimap and the map lead to
	-- (QuestController.Track; nil = the story quest).
	Track: ((focus: QuestTrack.Focus) -> ())?,
	-- S151b: a tracked achievement's row opens the achievements window on it.
	OpenAchievement: ((id: string) -> ())?,
}

-- S151b: the layout order of the achievement section (after every quest line).
local ACH_ORDER = 100000
local ACH_ROW = 40 -- PC; a phone row is Theme.Size.RowHeight (a tap target)

-- S151b: one tracked achievement: the name and "value / goal" over a thin bar; the numbers follow only its counter.
local function achievementRow(s: Scope, def: any, order: number, height: number, props: Props?): Instance
	local root = if Achievements.scopeOf(def.counter) == "account" then "account" else "character"
	local count = State.Value({ root, "ach", "c", def.counter })
	local set = State.Value({ root, "ach", "s", def.counter })
	local row = s:Computed(function(use): AchievementView.Row?
		use(count)
		use(set)
		return AchievementView.detail(
			AchievementView.read(State.Get({ "account" }), State.Get({ "character" })),
			def.id
		)
	end)
	return s:New("TextButton")({
		Name = def.id,
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, height),
		AutoButtonColor = false,
		BackgroundTransparency = 1,
		Text = "",
		[OnEvent("Activated")] = function()
			if props and props.OpenAchievement then
				props.OpenAchievement(def.id)
			end
		end,
		[Children] = {
			s:New("TextLabel")({
				Name = "Name",
				Size = UDim2.new(1, -70, 0, 24),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					return `★ {Text.get(use, `ach.{def.id}.name`)}`
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				TextStrokeTransparency = 0.5,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Count",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(70, 24),
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					local r = use(row)
					return if r then `{math.min(r.value, r.goal)} / {r.goal}` else ""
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
				Color = Theme.Brass.Bright,
				Surface = "iron",
			}),
		},
	})
end

-- Owner 2026-10-21 (the tracker took ~40 % of the screen): one entry of a group, a single line: the mark and name
-- (cut at the end), the progress on the right and a triangle (right / down) when it unfolds (its objectives, "Return to" with →).
-- Final UI review 2026-11-10 ("Pokonaj: Wilk 3/8" stood under "3/8"): the progress stands on the line while the entry
-- is folded, as a panel header's value (Hud/PanelHeader.showsValue); an open entry says it on its objective rows.
export type Entry = {
	key: string, -- its id (pulse and unfolded state)
	text: string, -- mark and name
	progress: string?,
	color: Color3,
	tip: string, -- the full text (tooltip: hover on PC, long press on touch)
	pulse: string?, -- the pulse key of the whole entry (it turned done)
	body: (() -> ())?, -- the lines under it while unfolded (a click on the entry folds and unfolds it)
	openFirst: boolean?, -- unfolded until the player folds it
	-- owner 2026-12-08 (POPRAWKI1 #8: "I should pick which quest the arrow leads to"): the focus this entry sets with its
	-- "→" (nil focus = the story quest), and whether the arrow leads to it now
	focus: QuestTrack.Focus?,
	focusable: boolean?,
	focused: boolean?,
	level: number?, -- HUD R02 (audit P5): the "Lv 38" plaque after the name
}

-- HUD R02 (audit P5): the tint of the tracked entry's amber glow
local TRACKED_TINT = 0.8

-- HUD R02 (audit P5): the small "Lv 38" plaque after an entry's name (its width follows the text, never cut).
local function levelPlaque(s: Scope, text: string): Instance
	return s:New("Frame")({
		Name = "Level",
		LayoutOrder = 2,
		Size = UDim2.fromOffset(0, 16),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = 0.2,
		[Children] = {
			s:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
			s:New("UIStroke")({ Color = Theme.Iron.Rule, Thickness = Theme.Stroke.Thin }),
			s:New("UIPadding")({ PaddingLeft = UDim.new(0, 4), PaddingRight = UDim.new(0, 4) }),
			s:New("TextLabel")({
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = text,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Brass.Bright,
			}),
		},
	})
end

-- Entries unfolded or folded by the player this session (key -> open).
local openRows: { [string]: boolean } = {}

local function QuestTracker(scope: Scope, props: Props?): Instance
	local quests = State.Value({ "character", "quests" })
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
	-- S29: which objective rows were already seen done and when their pulse ends; kept outside the Computed, so a
	-- recompute (progress, language) does not pulse them again.
	local seen: QuestRows.Seen = {}
	local pulseUntil: { [string]: number } = {}
	local arrow = scope:Value(nil :: number?)
	table.insert(
		scope,
		RunService.RenderStepped:Connect(function()
			local point = aimPoint(Fusion.peek(QuestTrack.Target))
			local character = Players.LocalPlayer.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			local camera = Workspace.CurrentCamera
			if not point or not root or not camera then
				arrow:set(nil)
				return
			end
			-- W28: the same maths as the world guide (Logic/GuidePointer)
			local dx, dz = point.X - root.Position.X, point.Z - root.Position.Z
			if GuidePointer.reached(GuidePointer.flat(0, 0, dx, dz), 8) then
				arrow:set(nil)
				return
			end
			local look = camera.CFrame.LookVector
			local angle = GuidePointer.bearing(dx, dz, look.X, look.Z)
			if angle then
				arrow:set(angle)
			end
		end)
	)

	-- Owner 2026-10-21: a group header with its arrow, the name and a short summary on the right ("2/5 · 5:12"); a
	-- click folds or unfolds the group. Returns whether the group is open. Package A (owner 2026-11-10): a
	-- Hud/PanelHeader line.
	local function groupHeader(
		s: Scope,
		out: { Instance },
		order: number,
		group: string,
		label: string,
		summary: string?,
		_touch: boolean,
		foldNow: any
	): boolean
		local isFolded = TrackerFold.isFolded(foldNow, group)
		-- HUD R02 (audit P5): a thin caption, the summary beside it (said nowhere else, so also while open)
		table.insert(
			out,
			PanelHeader.caption(s, {
				Name = `Group_{group}`,
				LayoutOrder = order,
				Title = label,
				Value = summary or "",
				Open = not isFolded,
				OnClick = function()
					toggleFold(group)
				end,
			})
		)
		return not isFolded
	end

	-- One block per group (owner 2026-10-21, before: S18 blocks with every objective): the story and the tracked side
	-- quest, the hunting contracts, the daily and the weekly set, each under its folding header; one line per entry.
	local lines = scope:Computed(function(use, s: Scope): { Instance }
		local q = use(quests)
		local list = {}
		if type(q) ~= "table" or use(collapsed) then
			return list
		end
		local foldNow = use(fold)
		use(openTick)
		local touch = use(Device.Touch)
		local stage: HudReveal.Stage = HudReveal.stage(use(tutorial))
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
		local function group(id: string, label: string, summary: string?): boolean
			if not HudReveal.trackerGroup(id, stage) then
				return false
			end
			-- HUD R02 (audit P5): the quests stand right under the tracker's header, no group line (and no fold)
			if id == "quests" then
				return true
			end
			if order > 0 then
				gap()
			end
			order += 1
			return groupHeader(s, list, order, id, label, summary, touch, foldNow)
		end
		local function npcName(npcId: string?): string
			local npc = npcId and Npcs.get(npcId)
			return if npc then Text.get(use, npc.nameKey) else ""
		end
		-- S101b: the quest companion's state under its quest
		local companion = use(State.Value({ "companion" }))
		local function companionLine(questId: string)
			if type(companion) ~= "table" or companion.quest ~= questId then
				return
			end
			local key = if companion.phase == "wait" and companion.mode == "lead"
				then "companion.waiting"
				elseif companion.phase == "back" and companion.mode == "lead" then "companion.back"
				else nil
			if key then
				line(
					Text.get(use, key, { npc = npcName(companion.npc) }),
					Theme.Brass.Bright,
					Theme.TextSize.Small,
					Theme.Fonts.BodyMedium,
					INDENT
				)
			end
		end
		-- S29: a finished line keeps a soft green glow; it pulses once (stronger stroke, white to green) while its pulse
		-- time runs
		local function glow(label: TextLabel, pulseKey: string)
			local clockNow = os.clock()
			local left = (pulseUntil[pulseKey] or 0) - clockNow
			local alpha = math.clamp(left / PULSE_TIME, 0, 1)
			if alpha <= 0 then
				pulseUntil[pulseKey] = nil
			end
			local stroke = s:New("UIStroke")({
				Color = Theme.Iron.Success,
				Thickness = 1 + 2 * alpha,
				Transparency = GLOW_TRANSPARENCY * (1 - alpha),
				Parent = label,
			})
			if alpha > 0 then
				label.TextColor3 = Theme.Iron.Success:Lerp(Theme.Plain, alpha)
				local info = TweenInfo.new(left, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
				task.defer(function()
					if stroke.Parent then
						TweenService:Create(stroke, info, { Thickness = 1, Transparency = GLOW_TRANSPARENCY }):Play()
						TweenService:Create(label, info, { TextColor3 = Theme.Iron.Success }):Play()
					end
				end)
			end
		end
		-- S29: the rows that turned done since the last build pulse (also while their entry is folded, so unfolding it
		-- later does not pulse old ones); the entry itself pulses when the last one is done.
		local function track(key: string, rowList: QuestRows.List)
			local clockNow = os.clock()
			local fresh = QuestRows.newlyDone(seen, key, rowList)
			for _, index in fresh do
				pulseUntil[`{key}#{index}`] = clockNow + PULSE_TIME
			end
			if #fresh > 0 and rowList.complete then
				pulseUntil[`{key}#all`] = clockNow + PULSE_TIME
			end
		end

		-- S29: every objective stays in the list (Logic/QuestRows); finished ones are green with a soft glow and
		-- pulse once when finished; a complete quest adds the gold "Return to: <NPC>" line with its own guide button.
		local function objectives(key: string, rowList: QuestRows.List, guide: QuestTrack.Target?)
			for _, row in rowList.rows do
				local full = QuestRows.line(row)
				local head, count = QuestRows.oneLine(full, row.have, row.need)
				local color = if row.done then Theme.Iron.Success else Theme.Iron.Text
				local function part(name: string, text: string, fill: boolean): TextLabel
					return s:New("TextLabel")({
						Name = name,
						LayoutOrder = if fill then 1 else 2,
						Size = UDim2.fromScale(0, 1),
						AutomaticSize = if fill then Enum.AutomaticSize.None else Enum.AutomaticSize.X,
						BackgroundTransparency = 1,
						Text = text,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = color,
						TextStrokeTransparency = 0.5,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = if fill then Enum.TextTruncate.AtEnd else Enum.TextTruncate.None,
						[Children] = if fill
							then s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }) :: any
							else nil,
					}) :: TextLabel
				end
				local name = part("Name", head, true)
				local labels = { name }
				if count then
					table.insert(labels, part("Count", count, false))
				end
				order += 1
				table.insert(
					list,
					s:New("Frame")({
						Name = "Objective",
						LayoutOrder = order,
						Size = UDim2.new(1, 0, 0, OBJECTIVE),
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
				if row.done then
					for _, label in labels do
						glow(label, `{key}#{row.index}`)
					end
				end
			end
			if rowList.complete then
				local back = QuestText.returnTo(use, rowList)
				if back ~= "" then
					order += 1
					local canGuide = props ~= nil and props.Guide ~= nil and guide ~= nil and guide.x ~= nil
					table.insert(
						list,
						s:New("Frame")({
							LayoutOrder = order,
							Size = UDim2.new(1, 0, 0, 26),
							BackgroundTransparency = 1,
							[Children] = {
								s:New("UIPadding")({ PaddingLeft = UDim.new(0, INDENT) }),
								s:New("TextLabel")({
									Size = UDim2.new(1, if canGuide then -34 else 0, 1, 0),
									BackgroundTransparency = 1,
									TextWrapped = true,
									TextScaled = false,
									Text = back,
									FontFace = Theme.Fonts.BodyBold,
									TextSize = Theme.TextSize.Small,
									TextColor3 = Theme.Brass.Bright,
									TextStrokeTransparency = 0.4,
									TextXAlignment = Enum.TextXAlignment.Left,
								}),
								if canGuide
									then s:New("TextButton")({
										Name = "GuideTurnIn",
										AnchorPoint = Vector2.new(1, 0.5),
										Position = UDim2.fromScale(1, 0.5),
										Size = UDim2.fromOffset(30, 26),
										BackgroundColor3 = Theme.Iron.Raised,
										BackgroundTransparency = 0.2,
										Text = "→",
										FontFace = Theme.Fonts.BodyBold,
										TextSize = Theme.TextSize.Small,
										TextColor3 = Theme.Brass.Bright,
										[OnEvent("Activated")] = function()
											if props and props.Guide and guide then
												props.Guide(guide)
											end
										end,
										[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
									}) :: any
									else nil,
							},
						})
					)
				end
			end
		end

		-- one entry: a single line; a click on an entry with a body folds / unfolds it (openRows, this session)
		local function entry(e: Entry)
			order += 1
			local key = e.key
			local isOpen = e.body ~= nil and (if openRows[key] ~= nil then openRows[key] else e.openFirst == true)
			local hasBody = e.body ~= nil
			local name = s:New("TextLabel")({
				Name = "Name",
				LayoutOrder = 1,
				Size = UDim2.fromScale(0, 1),
				BackgroundTransparency = 1,
				Text = e.text,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = e.color,
				TextStrokeTransparency = 0.5,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
			}) :: TextLabel
			if e.pulse then
				glow(name, e.pulse)
			end
			-- touch: a long press shows the tooltip, so its release does not fold the entry
			local pressedAt: number? = nil
			-- HUD R02 (audit P5): the tracked entry glows amber (a tint and a stripe at its left)
			local glowing = e.focused == true
			local row = s:New("TextButton")({
				Name = key,
				LayoutOrder = order,
				Size = UDim2.new(1, 0, 0, if touch then ROW_TOUCH else ROW_PC),
				AutoButtonColor = false,
				BackgroundColor3 = Theme.Accent.Base,
				BackgroundTransparency = if glowing then TRACKED_TINT else 1,
				Text = "",
				[OnEvent("InputBegan")] = function(input: InputObject)
					pressedAt = if input.UserInputType == Enum.UserInputType.Touch then os.clock() else nil
				end,
				[OnEvent("Activated")] = function()
					local heldFor = if pressedAt then os.clock() - pressedAt else 0
					pressedAt = nil
					if hasBody and heldFor < LONG_PRESS then
						openRows[key] = not isOpen
						openTick:set(Fusion.peek(openTick) + 1)
					end
				end,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, 6),
					}),
					s:New("UIPadding")({
						PaddingLeft = UDim.new(0, if glowing then 4 else 0),
						PaddingRight = UDim.new(0, if glowing then 2 else 0),
					}),
					if glowing then s:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any else nil,
					if glowing
						then s:New("UIStroke")({
							Color = Theme.Glow.Ready,
							Thickness = Theme.Stroke.Thin,
							Transparency = 0.45,
						}) :: any
						else nil,
					name,
					if e.level then levelPlaque(s, Text.get(use, "hud.level", { level = e.level })) :: any else nil,
					if PanelHeader.showsValue(e.progress, isOpen)
						then s:New("TextLabel")({
							Name = "Progress",
							LayoutOrder = 3,
							Size = UDim2.fromScale(0, 1),
							AutomaticSize = Enum.AutomaticSize.X,
							BackgroundTransparency = 1,
							Text = e.progress,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = if e.progress == QuestRows.DONE_MARK
								then Theme.Iron.Success
								else Theme.Brass.Bright,
							TextStrokeTransparency = 0.5,
						}) :: any
						else nil,
					if hasBody
						then s:New("TextLabel")({
								Name = "Fold",
								LayoutOrder = 4,
								Size = UDim2.new(0, 12, 1, 0),
								BackgroundTransparency = 1,
								-- one triangle the font draws (Builder Sans lacks ▾ / ▸): down when open, right when folded
								Text = "▲",
								Rotation = if isOpen then 180 else 90,
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Caption,
								TextColor3 = Theme.Iron.TextMuted,
							}) :: any
						else nil,
				},
			}) :: TextButton
			Tooltip.attach(s, row, e.tip)
			-- owner 2026-12-08 (POPRAWKI1 #8): "→" picks this quest for the arrow; on the one it leads to now it starts
			-- the walk there ("Prowadź", like the header's →)
			if e.focusable and props and props.Track then
				local side = if touch then ROW_TOUCH else ROW_PC
				local focused = e.focused == true
				local pick = s:New("TextButton")({
					Name = "Pick",
					LayoutOrder = 5,
					Size = UDim2.fromOffset(side + 2, side - 2),
					AutoButtonColor = true,
					BackgroundColor3 = if focused then Theme.Brass.Bright else Theme.Iron.Raised,
					BackgroundTransparency = if focused then 0.1 else 0.35,
					Text = "→",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = if focused then Theme.Iron.Surface else Theme.Iron.TextMuted,
					[OnEvent("Activated")] = function()
						if focused then
							local target = Fusion.peek(QuestTrack.Target)
							if props.Guide and target and target.x ~= nil then
								props.Guide(target)
							end
						elseif props.Track then
							props.Track(e.focus)
						end
					end,
					[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				}) :: TextButton
				pick.Parent = row
				Tooltip.attach(s, pick, Text.get(use, if focused then "tracker.pick.walk" else "tracker.pick.arrow"))
			end
			table.insert(list, row)
			if isOpen and e.body then
				e.body()
			end
		end

		-- S27: the tracked side quest first.
		local level = use(State.Value({ "character", "level" })) or 1
		local focus = use(QuestTrack.Focus)

		-- S99: the hunting contracts. S134k: up to Config.Quest.trackerContracts active contracts in the tracker's order
		-- (the tracked one, then the highest level first; QuestText.contractOrder), "+N" under them; none active: how
		-- many to take. Owner 2026-10-21: one line each, the monster kind and the kills.
		local contractState = Contracts.stateOf(q)
		local function contractBlock()
			local map = use(State.Value({ "character", "location", "map" }))
			local focusId = if focus and focus.kind == "contract" then focus.id else nil
			local taken = QuestText.contractOrder(contractState, focusId, map)
			if #taken > 0 then
				local finished = 0
				for _, t in taken do
					if Contracts.isTakenComplete(t) then
						finished += 1
					end
				end
				if not group("contracts", Text.get(use, "tracker.group.contracts"), `{finished}/{#taken}`) then
					return
				end
				local lookup = function(key: string, args: { [string]: any }?): string
					return Text.get(use, key, args)
				end
				local shown = math.min(#taken, Config.Quest.trackerContracts)
				for i = 1, shown do
					local t = taken[i]
					local target = QuestText.contractTarget(t.contract, t.entry, level, map)
					local turnIn = if target and target.npc then target.npc else Contracts.BOARD
					local key = `contract:{t.contract.id}`
					local rowList = QuestText.rows(use, t.contract.objectives, t.entry.progress, turnIn)
					track(key, rowList)
					local tip = { QuestText.contractTitle(lookup, t.contract) }
					for _, row in rowList.rows do
						table.insert(tip, QuestRows.line(row))
					end
					local back = if rowList.complete then QuestText.returnTo(use, rowList) else ""
					table.insert(tip, if back ~= "" then back else Text.get(use, "contract.whereTurnIn.short"))
					entry({
						key = key,
						focus = { kind = "contract", id = t.contract.id },
						focusable = true,
						focused = focus ~= nil
							and focus.kind == "contract"
							and (focus.id == t.contract.id or (focus.id == nil and i == 1)),
						text = `◈ {QuestText.contractMonster(lookup, t.contract)}`,
						progress = QuestRows.compact(rowList),
						color = if rowList.complete then Theme.Iron.Success else Theme.Iron.Text,
						tip = table.concat(tip, "\n"),
						pulse = if rowList.complete then `{key}#all` else nil,
						body = function()
							objectives(key, rowList, target)
						end,
					})
				end
				if #taken > shown then
					line(
						Text.get(use, "tracker.contracts.more", { n = #taken - shown }),
						Theme.Iron.TextMuted,
						Theme.TextSize.Small, -- a sentence: Caption is for upper-case labels (UI-ZASADY §8)
						Theme.Fonts.Body,
						INDENT
					)
				end
				return
			end
			local eligible = Contracts.eligible(contractState, level)
			if #eligible > 0 then
				if not group("contracts", Text.get(use, "tracker.group.contracts"), nil) then
					return
				end
				local from = Text.get(use, "quest.tracker.from", { npc = npcName(Contracts.BOARD) })
				entry({
					key = "contract:toTake",
					text = `! {Text.get(use, "tracker.contracts.toTake")}`,
					progress = tostring(#eligible),
					color = Theme.Brass.Bright,
					tip = `{Text.get(use, "contract.toTake", { n = #eligible })}\n{from}`,
				})
			end
		end
		-- HUD R02 (audit P5): the quests always come first, right under the header (they have no caption of their own,
		-- so a contract caption over them would claim them); a tracked contract glows amber in its group instead of
		-- moving on top

		-- the story and the side quests: one entry each. Owner 2026-12-08 (POPRAWKI1 #8): every active side quest is here
		-- (the tracked one first and unfolded, the others folded, at most SIDE_SHOWN, then "+N in Quests"), each with its
		-- "→" that makes the arrow lead to it; before, only the one tracked from the journal showed.
		local questEntries: { Entry } = {}
		local activeSides = SideQuests.activeOf(q)
		local sideIds: { string } = {}
		for id, sideEntry in activeSides do
			if type(sideEntry) == "table" and Quests.npcQuest(id) then
				table.insert(sideIds, id)
			end
		end
		local focusedSide = if focus and focus.kind == "side" then focus.id else nil
		table.sort(sideIds, function(a: string, b: string): boolean
			if (a == focusedSide) ~= (b == focusedSide) then
				return a == focusedSide
			end
			local la = (Quests.npcQuest(a) :: any).level or 0
			local lb = (Quests.npcQuest(b) :: any).level or 0
			-- owner 2026-12-10: the highest level first
			if la ~= lb then
				return la > lb
			end
			return a < b
		end)
		local sideMore = math.max(0, #sideIds - SIDE_SHOWN)
		for index = 1, math.min(#sideIds, SIDE_SHOWN) do
			local id = sideIds[index]
			local sideQuest = Quests.npcQuest(id) :: any
			local sideEntry = activeSides[id]
			local key = `side:{sideQuest.id}`
			local rowList = QuestText.rows(use, sideQuest.objectives, sideEntry.progress, sideQuest.turnIn)
			track(key, rowList)
			local title = Text.get(use, `quest.{sideQuest.id}.title`)
			local tip = { title }
			for _, row in rowList.rows do
				table.insert(tip, QuestRows.line(row))
			end
			local quest = sideQuest
			local isFocused = id == focusedSide
			table.insert(questEntries, {
				key = key,
				text = title,
				level = sideQuest.level,
				progress = QuestRows.compact(rowList),
				color = if rowList.complete then Theme.Iron.Success else Theme.Iron.Text,
				tip = table.concat(tip, "\n"),
				pulse = if rowList.complete then `{key}#all` else nil,
				openFirst = isFocused,
				focus = { kind = "side", id = id },
				focusable = true,
				focused = isFocused,
				body = function()
					objectives(key, rowList, QuestText.sideTarget(quest, sideEntry, level, q))
					companionLine(quest.id)
				end,
			})
		end

		local main = q.main
		local quest = if type(main) == "table" then Quests.Main.get(main.id) else nil
		if quest and main and use(QuestTrack.Tracked) then
			local key = `main:{quest.id}`
			local rowList = QuestText.rows(use, quest.objectives, main.progress, quest.turnIn)
			track(key, rowList)
			local title = Text.get(use, `quest.{quest.id}.title`)
			local tip = { title, Text.get(use, "quest.tracker.from", { npc = npcName(quest.giver) }) }
			for _, row in rowList.rows do
				table.insert(tip, QuestRows.line(row))
			end
			table.insert(questEntries, if focus == nil then 1 else #questEntries + 1, {
				key = key,
				focus = nil,
				focusable = true,
				focused = focus == nil,
				text = title,
				level = (quest :: any).level,
				progress = QuestRows.compact(rowList),
				color = if rowList.complete then Theme.Iron.Success else Theme.Brass.Bright,
				tip = table.concat(tip, "\n"),
				pulse = if rowList.complete then `{key}#all` else nil,
				openFirst = true,
				body = function()
					objectives(key, rowList, QuestText.target(quest, main.progress or {}, level, q, main.used))
					companionLine(quest.id)
				end,
			})
		elseif not quest then
			local nextQuest, ready = QuestLogic.nextMain(q.mainDone or 0, level)
			if nextQuest and ready then
				local title = Text.get(use, `quest.{nextQuest.id}.title`)
				local from = Text.get(use, "quest.tracker.from", { npc = npcName(nextQuest.giver) })
				table.insert(questEntries, {
					key = `next:{nextQuest.id}`,
					text = `! {title}`,
					color = Theme.Brass.Bright,
					tip = `{title}\n{from}`,
					openFirst = true,
					body = function()
						line(from, Theme.Iron.TextMuted, Theme.TextSize.Small, Theme.Fonts.Body, INDENT)
					end,
				})
			elseif nextQuest then
				-- owner 2026-12-10 (the first hour): the story waits for a level; the tracker said nothing, now it says
				-- from which level and sends the player to the side quests (the golden guide leads, Logic/StoryGuide)
				local waitText = Text.get(use, "quest.tracker.storyWait", { level = StoryGuide.waitLevel(q, level) })
				local tipText = Text.get(use, "quest.tracker.storyWaitTip")
				table.insert(questEntries, {
					key = `wait:{nextQuest.id}`,
					text = waitText,
					color = Theme.Iron.TextMuted,
					tip = `{waitText}\n{tipText}`,
					openFirst = true,
					body = function()
						line(tipText, Theme.Iron.TextMuted, Theme.TextSize.Small, Theme.Fonts.Body, INDENT)
					end,
				})
			end
		end
		if #questEntries > 0 and group("quests", Text.get(use, "tracker.group.quests"), nil) then
			for _, e in questEntries do
				entry(e)
			end
			if sideMore > 0 then
				line(
					Text.get(use, "tracker.contracts.more", { n = sideMore }),
					Theme.Iron.TextMuted,
					Theme.TextSize.Small,
					Theme.Fonts.Body,
					INDENT
				)
			end
		end

		contractBlock()

		-- owner 2026-12-10: the daily and weekly sets moved to the timers panel (Hud/TimerPanel)
		return list
	end)

	-- S151b: the tracked achievements under the quests (the list from AchievementView.trackedRows: no unknown, done or
	-- secret one; rebuilt when the track list changes, a row follows its own counter); owner 2026-10-21: under a folding
	-- header like the quest groups.
	local tracked = State.Value({ "character", "ach", "track" })
	local achOpen = scope:Value(false)
	local achLines = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		local list = use(tracked)
		-- owner 2026-12-09: while the achievements are paused (Config.Achievements.paused) none is tracked
		if
			use(collapsed)
			or Config.Achievements.paused
			or type(list) ~= "table"
			or not HudReveal.trackerGroup("ach", HudReveal.stage(use(tutorial)))
		then
			return out
		end
		local defs: { any } = {}
		local st = AchievementView.read(State.Get({ "account" }), State.Get({ "character" }))
		for _, row in AchievementView.trackedRows(st) do
			local def = AchData.get(row.id)
			if def then
				table.insert(defs, def)
			end
		end
		if #defs == 0 then
			return out
		end
		local touch = use(Device.Touch)
		table.insert(
			out,
			s:New("Frame")({
				Name = "AchievementsGap",
				LayoutOrder = ACH_ORDER - 1,
				Size = UDim2.new(1, 0, 0, 4),
				BackgroundTransparency = 1,
			})
		)
		if
			not groupHeader(s, out, ACH_ORDER, "ach", Text.get(use, "ach.tracker"), tostring(#defs), touch, use(fold))
		then
			return out
		end
		local shown = #defs
		local rowHeight = if touch then Theme.Size.RowHeight else ACH_ROW
		if touch and not use(achOpen) then
			shown = math.min(shown, Config.Achievements.trackPhone)
		end
		for i = 1, shown do
			table.insert(out, achievementRow(s, defs[i], ACH_ORDER + i, rowHeight, props))
		end
		if shown < #defs then
			table.insert(
				out,
				s:New("TextButton")({
					Name = "AchievementsMore",
					LayoutOrder = ACH_ORDER + #defs + 1,
					Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
					BackgroundTransparency = 1,
					Text = Text.get(use, "ach.tracker.more", { n = #defs - shown }),
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Iron.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
					[OnEvent("Activated")] = function()
						achOpen:set(true)
					end,
				})
			)
		end
		return out
	end)

	local touch = Device.Touch
	-- S156: the saved place and size (UI/HudDrag: the entry being dragged until the save comes back)
	local function widthOf(use: Fusion.Use, e: HudLayout.Entry?): number
		if e and e.w then
			return e.w
		end
		-- HUD R02 (audit P1): the column's one width on PC and a tablet
		return if use(PhoneLayout.Compact) then PhoneHud.TRACKER_WIDTH else PanelHeader.width(use(touch) == true, false)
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
		return HudStack.trackerBody(top, floor, chromeOf(use), use(contentHeight), if e then e.h else nil)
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
		for _, r in HudLayout.reserved(size.X, size.Y, use(touch) == true, compact) do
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
			return { shown = true, w = w, h = if folded then line else HudStack.TRACKER_MIN, line = line }
		end)
	)
	-- package A: folded by the player or, while it has no room, by the column (its header line); nothing while it waits
	-- behind the column's '+N' chip
	local forced = HudSlots.forced(scope, "questTracker")
	local shut = scope:Computed(function(use): boolean
		return use(collapsed) or (use(forced) and use(corner) == nil)
	end)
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
	-- HUD R02 (audit P3): the grips only while the pointer is over the tracker on PC (or a drag runs); the layout
	-- editor moves it on every device and hides them
	local hovered = scope:Value(false)
	local hoverTick = 0
	local function enter()
		hoverTick += 1
		hovered:set(true)
	end
	local function leave()
		hoverTick += 1
		local mine = hoverTick
		task.delay(GRIP_LINGER, function()
			if hoverTick == mine then
				hovered:set(false)
			end
		end)
	end
	local grips = scope:Computed(function(use): boolean
		return use(hovered) and not use(touch) and not use(HudSlots.Editing)
	end)

	local frame = scope:New("Frame")({
		Name = "QuestTracker",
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
		BackgroundTransparency = 1,
		[OnEvent("MouseEnter")] = enter,
		[OnEvent("MouseLeave")] = leave,
		[Children] = {
			-- HUD R02 (audit P3): the move grip, a small tab left of the plate while the pointer is over it
			scope:New("TextButton")({
				Name = "MoveGrip",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromOffset(0, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(GRIP, lineOf(use))
				end),
				Visible = grips,
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				Text = "≡",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Iron.TextMuted,
				AutoButtonColor = false,
				[OnEvent("MouseEnter")] = enter,
				[OnEvent("MouseLeave")] = leave,
				[OnEvent("InputBegan")] = function(input: InputObject)
					handle.begin("move", input)
				end,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			PanelHeader.plate(scope, {
				Kind = "quests",
				Content = scope:New("Frame")({
					Name = "Inner",
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					[Children] = {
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
								-- package A: the tracker's header line (Hud/PanelHeader at the header's own height); HUD R02: with
								-- the scroll medallion, the move grip left of the plate (above)
								scope:New("Frame")({
									Name = "Title",
									-- what the guide button and the arrow leave
									Size = scope:Computed(function(use): UDim2
										local guide = if use(touch) then Theme.Size.MinTouch else GUIDE_W
										return UDim2.new(1, -(guide + ARROW + 12), 1, 0)
									end),
									BackgroundTransparency = 1,
									[Children] = PanelHeader.new(scope, {
										Kind = "quests",
										Title = Text.T(scope, "tracker.title"),
										Open = scope:Computed(function(use): boolean
											return not use(shut)
										end),
										Height = header,
										OnClick = function()
											if Fusion.peek(forced) and not Fusion.peek(collapsed) then
												-- the column folded it: it stays open in the column before the others
												HudSlots.bring("questTracker")
												return
											end
											toggleFold("all")
										end,
									}),
								}),
								scope:New("TextButton")({
									Name = "Guide",
									AnchorPoint = Vector2.new(1, 0.5),
									Position = UDim2.new(1, -(ARROW + 6), 0.5, 0),
									Size = scope:Computed(function(use): UDim2
										local side = Theme.Size.MinTouch
										return if use(touch)
											then UDim2.fromOffset(side, side)
											else UDim2.fromOffset(GUIDE_W, GUIDE_H)
									end),
									BackgroundColor3 = Theme.Iron.Raised,
									BackgroundTransparency = 0.2,
									Text = "→",
									FontFace = Theme.Fonts.BodyBold,
									TextSize = Theme.TextSize.Small,
									TextColor3 = Theme.Brass.Bright,
									Visible = scope:Computed(function(use): boolean
										local target = use(QuestTrack.Target)
										return props ~= nil and props.Guide ~= nil and target ~= nil and target.x ~= nil
									end),
									[OnEvent("Activated")] = function()
										local target = Fusion.peek(QuestTrack.Target)
										if props and props.Guide and target then
											props.Guide(target)
										end
									end,
									[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
								}),
								scope:New("TextLabel")({
									Name = "Arrow",
									AnchorPoint = Vector2.new(1, 0.5),
									Position = UDim2.fromScale(1, 0.5),
									Size = UDim2.fromOffset(ARROW, ARROW),
									BackgroundTransparency = 1,
									Text = "▲", -- W28: the glyph the tutorial hint draws too ("⬆" is not in Builder Sans)
									TextScaled = true,
									FontFace = Theme.Fonts.BodyBold,
									TextColor3 = Theme.Brass.Bright,
									TextStrokeTransparency = 0.3,
									Visible = scope:Computed(function(use): boolean
										return use(arrow) ~= nil and use(QuestTrack.Tracked)
									end),
									Rotation = scope:Computed(function(use): number
										return use(arrow) or 0
									end),
								}),
							},
						}),
						scope:New("ScrollingFrame")({
							Name = "Body",
							Position = scope:Computed(function(use): UDim2
								return UDim2.fromOffset(0, use(header) + GAP)
							end),
							Size = scope:Computed(function(use): UDim2
								return UDim2.new(1, 0, 0, use(bodyHeight))
							end),
							Visible = scope:Computed(function(use): boolean
								return not use(shut)
							end),
							BackgroundTransparency = 1,
							BorderSizePixel = 0,
							CanvasSize = UDim2.new(),
							AutomaticCanvasSize = Enum.AutomaticSize.Y,
							ScrollingDirection = Enum.ScrollingDirection.Y,
							ScrollBarThickness = 4,
							ScrollBarImageColor3 = Theme.Iron.Rule,
							VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar,
							[Children] = {
								scope:New("UIListLayout")({
									SortOrder = Enum.SortOrder.LayoutOrder,
									Padding = UDim.new(0, 3),
									[OnChange("AbsoluteContentSize")] = function(size: Vector2)
										contentHeight:set(size.Y / Scale.get())
									end,
								}),
								lines :: any,
								achLines :: any,
							},
						}),
						scope:New("TextButton")({
							Name = "SizeGrip",
							AnchorPoint = Vector2.new(1, 1),
							Position = scope:Computed(function(use): UDim2
								return UDim2.new(1, 8, 1, use(padBottom))
							end),
							Size = UDim2.fromOffset(18, 18),
							BackgroundTransparency = 1,
							Text = "↘",
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Caption,
							TextColor3 = Theme.Iron.TextMuted,
							AutoButtonColor = false,
							Visible = scope:Computed(function(use): boolean
								return use(grips) and not use(shut)
							end),
							[OnEvent("InputBegan")] = function(input: InputObject)
								handle.begin("size", input)
							end,
						}),
					},
				}),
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
