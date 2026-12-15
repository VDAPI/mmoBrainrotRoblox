--!strict
-- Timers panel (owner 2026-12-10: "a separate window for the quests and for the timers, do not mix them in one
-- window"). Everything that counts down left the quest tracker (Hud/QuestTracker) for this panel of the HUD column:
-- the daily set (progress and the time to the new set, one line per open contract, "Done: collect at the board"),
-- the weekly set (progress and the time to the new week) and the Elite II respawn timers (Hud/Elite2Timer). It shows
-- only while one of them has something to say. Like the event panels it is moved by its tab and scaled by its corner
-- (UI/HudDrag, HudLayout "timers"), its header folds it on the account (Section.state "hudTimers", Data/Folds/Hud)
-- and its groups keep the tracker's group folds (Logic/TrackerFold "daily", "weekly", "e2", "feast", "tourney").
-- Audit R01 P1: the guild's running feasts are a group too ("feast", Logic/GuildBonus).
-- Audit lochy R01 P3 (owner 2026-12-15): a character of the world boss's reward level always has his one line
-- ("worldboss", no rows): "👑 Hrimvald" with the next start ("18:00", "now" during the fight) and the luck ("Luck 12/30",
-- rewarded fights without one of his items, Data/WorldBoss.reward.named.pityAt).
-- 2026-12-15 turniej_wdr (audit P3, the tournament seen all week): the group "tourney": "⚜ Turniej · sob 20:00" with
-- the time to the start (the player's own clock), under it "✓ Zapisany (60–79)" with the signups of the bracket
-- ("23/32") or "Zapisz się"; a click on the line opens the tournament tab (props.OpenTourney). It shows from level 20
-- on a world server while the week's signups run; from the Saturday confirmation on, the tournament's own panel
-- (Hud/TourneyPanel) takes over.
-- Shops audit 2026-12-15 P1: the wandering merchant's caravan, one line (where he stands and how long, else when and
-- where he stops next; Logic/WanderingMerchant from the clock); a click guides there (props.Guide, NavController).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local ClockText = require(script.Parent.Parent.Parent.ClockText)
local Dailies = require(ReplicatedStorage.Shared.Logic.Dailies)
local Device = require(script.Parent.Parent.Parent.Device)
local Elite2Timer = require(script.Parent.Elite2Timer)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GuildBonus = require(ReplicatedStorage.Shared.Logic.GuildBonus)
local HudDrag = require(script.Parent.Parent.Parent.HudDrag)
local HudReveal = require(ReplicatedStorage.Shared.Logic.HudReveal)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Net = require(ReplicatedStorage.Shared.Net)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PanelHeader = require(script.Parent.PanelHeader)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local QuestRows = require(ReplicatedStorage.Shared.Logic.QuestRows)
local QuestText = require(script.Parent.Parent.Parent.QuestText)
local Section = require(script.Parent.Parent.Parent.Components.Section)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local Tourney = require(ReplicatedStorage.Shared.Logic.Tourney)
local TrackerFold = require(ReplicatedStorage.Shared.Logic.TrackerFold)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)
local WanderingMerchant = require(ReplicatedStorage.Shared.Logic.WanderingMerchant)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	OpenTourney: (() -> ())?, -- the arena window's tournament tab
	-- shops audit P1: the caravan's line guides to it (QuestController: NavController.Guide)
	Guide: ((target: { [string]: any }) -> ())?,
}

local WIDTH_PC = 280
local WIDTH_TOUCH = 240
local PAD = 8
local GAP = 3
local ROW_PC, ROW_TOUCH = 22, 28
local INDENT = 12

-- "0:52" under a day, "2d 5h" for longer (the weekly set)
local function countdown(left: number): string
	left = math.max(0, left)
	if left >= 86400 then
		return `{math.floor(left / 86400)}d {math.floor((left % 86400) / 3600)}h`
	end
	return string.format("%d:%02d", math.floor(left / 3600), math.floor((left % 3600) / 60))
end

-- A group of the panel: its id (TrackerFold), header, value and its lines (each a builder of one row).
type Group = { id: string, title: string, value: string, rows: { (s: Scope, order: number, h: number) -> Instance } }

local function TimerPanel(scope: Scope, props: Props?): Instance
	local openTourney = if props then props.OpenTourney else nil
	local quests = State.Value({ "character", "quests" })
	local tourney = State.Value({ "tourney" })
	local level = State.Value({ "character", "level" })
	local tutorial = State.Value({ "character", "tutorial" })
	local guild = State.Value({ "guild" })
	local worldBoss = State.Value({ "worldBoss" })
	local level = State.Value({ "character", "level" })
	local pity = State.Value({ "character", "worldBossPity" })
	local touch = Device.Touch
	local e2 = Elite2Timer.state(scope)

	-- the tracker's group folds (account.settings.trackerFold); a click shows at once until the save comes back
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

	-- the minute of the clock (the sets' countdowns)
	local minute = scope:Value(math.floor(Clock.now() / 60))
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			acc += dt
			if acc >= 5 then
				acc = 0
				local m = math.floor(Clock.now() / 60)
				if m ~= Fusion.peek(minute) then
					minute:set(m)
				end
			end
		end)
	)

	local function rowHeight(use: Fusion.Use): number
		return if use(touch) then ROW_TOUCH else ROW_PC
	end

	-- one line: the name (cut at the end) and the progress on the right; the whole text in its tooltip; with `onClick`
	-- the line is a button
	local function textRow(text: string, progress: string, color: Color3, tip: string?, onClick: (() -> ())?)
		return function(s: Scope, order: number, h: number): Instance
			local row = s:New(if onClick then "TextButton" else "Frame")({
				Name = "Row",
				LayoutOrder = order,
				Size = UDim2.new(1, 0, 0, h),
				BackgroundTransparency = 1,
				Text = if onClick then "" else nil,
				AutoButtonColor = if onClick then false else nil,
				[OnEvent("Activated")] = onClick,
				[Children] = {
					s:New("UIPadding")({ PaddingLeft = UDim.new(0, INDENT) }),
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, 6),
					}),
					s:New("TextLabel")({
						Name = "Name",
						LayoutOrder = 1,
						Size = UDim2.fromScale(0, 1),
						BackgroundTransparency = 1,
						Text = text,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = color,
						TextStrokeTransparency = 0.5,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
					}),
					if progress ~= ""
						then s:New("TextLabel")({
							Name = "Progress",
							LayoutOrder = 2,
							Size = UDim2.fromScale(0, 1),
							AutomaticSize = Enum.AutomaticSize.X,
							BackgroundTransparency = 1,
							Text = progress,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = if progress == QuestRows.DONE_MARK
								then Theme.Iron.Success
								else Theme.Brass.Bright,
							TextStrokeTransparency = 0.5,
						}) :: any
						else nil,
				},
			})
			if tip and tip ~= "" then
				Tooltip.attach(s, row :: GuiObject, tip)
			end
			if onClick then
				s:New("TextButton")({
					Name = "Hit",
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Text = "",
					ZIndex = 2,
					Parent = row,
					[OnEvent("Activated")] = onClick,
				})
			end
			return row
		end
	end

	-- the groups that show now (none: the panel hides)
	local groups = scope:Computed(function(use): { Group }
		local out: { Group } = {}
		local q = use(quests)
		local stage: HudReveal.Stage = HudReveal.stage(use(tutorial))
		local t = use(minute) * 60
		local function setRows(setList: any, progress: Dailies.SetProgress)
			local rows = {}
			if progress.complete >= progress.total then
				table.insert(rows, textRow(Text.get(use, "quest.tracker.collect"), "", Theme.Brass.Bright))
				return rows
			end
			for _, setEntry in setList or {} do
				if not setEntry.claimed then
					local need = setEntry.objective.n
					local have = math.min(setEntry.progress, need)
					local done = have >= need
					local full = QuestText.objective(use, setEntry.objective, setEntry.progress)
					local label = QuestRows.withoutCount(full, have, need)
					table.insert(
						rows,
						textRow(
							`{if done then QuestRows.DONE_MARK else QuestRows.OPEN_MARK} {label}`,
							if done then QuestRows.DONE_MARK elseif need > 1 then `{have}/{need}` else "",
							if done then Theme.Iron.Success else Theme.Iron.Text,
							full
						)
					)
				end
			end
			return rows
		end
		if type(q) == "table" then
			local daily = q.daily
			local dailyList = if type(daily) == "table" then daily.list else nil
			local p = Dailies.progress(dailyList)
			if p.claimed < p.total and HudReveal.trackerGroup("daily", stage) then
				local left = (Time.dayNumber(t) + 1) * 86400 - t
				table.insert(out, {
					id = "daily",
					title = Text.get(use, "tracker.group.daily"),
					value = `{p.complete}/{p.total} · {countdown(left)}`,
					rows = setRows(dailyList, p),
				})
			end
			local weekly = q.weekly
			local weeklyList = if type(weekly) == "table" then weekly.list else nil
			local wp = Dailies.progress(weeklyList)
			if wp.claimed < wp.total and HudReveal.trackerGroup("weekly", stage) then
				local left = Time.weekStart(Time.weekNumber(t) + 1) - t
				table.insert(out, {
					id = "weekly",
					title = Text.get(use, "tracker.group.weekly"),
					value = `{wp.complete}/{wp.total} · {countdown(left)}`,
					rows = setRows(weeklyList, wp),
				})
			end
		end
		-- audit R01 P1: the guild's running feasts, one line each with the time to its end
		local feasts = GuildBonus.feasts(use(guild), t)
		if #feasts > 0 and HudReveal.trackerGroup("feast", stage) then
			local rows = {}
			for _, feast in feasts do
				local name = Text.get(use, feast.def.nameKey)
				local effect = Text.get(use, feast.def.descKey, { value = feast.def.value })
				table.insert(rows, textRow(name, countdown(feast.left), Theme.Brass.Bright, effect))
			end
			table.insert(out, {
				id = "feast",
				title = Text.get(use, "tracker.group.feast"),
				value = countdown(GuildBonus.soonest(use(guild), t)),
				rows = rows,
			})
		end
		-- audit lochy R01 P3: the world boss's line for a character of his reward level
		local lv = use(level)
		if type(lv) == "number" and lv >= WorldBoss.minLevel() then
			local marker = WorldBoss.markerOf(use(worldBoss), t)
			local when = if marker.state == "active"
				then Text.get(use, "worldboss.timer.now")
				elseif marker.state == "idle" or marker.state == "warn" then ClockText.hhmm(marker.at or t)
				else ClockText.hhmm(WorldBoss.next(t).startsAt)
			local p = use(pity)
			local luck = Text.get(use, "worldboss.timer.luck", {
				n = math.clamp(if type(p) == "number" then math.floor(p) else 0, 0, WorldBoss.Data.reward.named.pityAt),
				max = WorldBoss.Data.reward.named.pityAt,
			})
			table.insert(out, {
				id = "worldboss",
				title = `👑 {Text.get(use, WorldBoss.def().nameKey)}`,
				value = `{when} · {luck}`,
				rows = {},
			})
		end
		-- 2026-12-15 turniej_wdr: the Champion's Tournament all week (level 20+, a world server, the week's signups)
		local tt = use(tourney)
		local lvl = tonumber(use(level)) or 0
		if
			type(tt) == "table"
			and tt.server == "world"
			and (tt.phase == "idle" or tt.phase == "signup")
			and (tonumber(tt.startAt) or 0) > 0
			and Tourney.bracketOf(lvl) ~= nil
			and HudReveal.trackerGroup("tourney", stage)
		then
			local startAt = tonumber(tt.startAt) :: number
			local wday = (os.date("*t", math.floor(startAt)) :: any).wday -- 1 = Sunday
			local iso = if wday == 1 then 7 else wday - 1
			local rows = {}
			local signed = if type(tt.signed) == "table" then tt.signed else nil
			if signed then
				table.insert(
					rows,
					textRow(
						`✓ {Text.get(use, "tourney.timer.signed", { range = Tourney.rangeOf(signed.bracket) })}`,
						if tonumber(tt.count) then `{tt.count}/{Arena.TOURNEY.cap}` else "",
						Theme.Iron.Success,
						nil,
						openTourney
					)
				)
			else
				table.insert(
					rows,
					textRow(Text.get(use, "tourney.timer.join"), "", Theme.Brass.Bright, nil, openTourney)
				)
			end
			table.insert(out, {
				id = "tourney",
				title = `⚜ {Text.get(use, "tourney.timer", {
					day = Text.get(use, `day.short.{iso}`),
					time = ClockText.hhmm(startAt),
				})}`,
				value = countdown(startAt - t),
				rows = rows,
			})
		end
		-- shops audit P1: the caravan (always: standing now, else the next stop)
		if HudReveal.trackerGroup("caravan", stage) then
			local visit = WanderingMerchant.current(t)
			local shownVisit = visit or WanderingMerchant.nextVisit(t)
			local spot = shownVisit.spot
			local map = Maps.get(spot.map)
			local place = Text.get(use, "wanderer.place", {
				place = Text.get(use, `wanderer.spot.{spot.id}`),
				map = if map then Text.get(use, map.nameKey) else spot.map,
			})
			local line = if visit
				then Text.get(use, "timers.caravan.here", { place = place })
				else Text.get(
					use,
					"timers.caravan.next",
					{ place = place, time = ClockText.hhmm(shownVisit.startsAt) }
				)
			local left = if visit then visit.endsAt - t else shownVisit.startsAt - t
			local guide = props and props.Guide
			local onClick = if guide
				then function()
					guide({
						map = spot.map,
						x = spot.x,
						z = spot.z,
						npc = if visit then Npcs.WANDERER.id else nil,
						kind = if visit then "npc" else nil,
						id = if visit then Npcs.WANDERER.id else nil,
						labelKey = Npcs.WANDERER.nameKey,
					})
				end
				else nil
			table.insert(out, {
				id = "caravan",
				title = `⚖ {Text.get(use, "timers.caravan")}`,
				value = countdown(left),
				rows = {
					textRow(line, "", if visit then Theme.Brass.Bright else Theme.Iron.Text, line, onClick),
				},
			})
		end
		local timers = use(e2.list)
		if #timers > 0 and HudReveal.trackerGroup("e2", stage) then
			local rows = {}
			for _, timer in timers do
				table.insert(rows, function(s: Scope, order: number, h: number): Instance
					return Elite2Timer.row(s, timer, e2.now, order, h)
				end)
			end
			table.insert(out, {
				id = "e2",
				title = Text.get(use, "e2timer.header"),
				value = tostring(#timers),
				rows = rows,
			})
		end
		return out
	end)
	local shown = scope:Computed(function(use): boolean
		return #use(groups) > 0
	end)

	-- folded by the player (on the account) or by the column (no room)
	local open = Section.state(scope, "hudTimers")
	local forced = HudSlots.forced(scope, "timers")
	local folded = scope:Computed(function(use): boolean
		return not use(open) or use(forced)
	end)
	local unfolded = scope:Computed(function(use): boolean
		return not use(folded)
	end)
	local header = PanelHeader.Height(scope)
	-- the height open, or `shut` to the header line (the column hears the player's own fold only: see BloodMoonPanel)
	local function heightOf(use: Fusion.Use, shut: boolean): number
		local h = use(header)
		if shut then
			return h
		end
		local foldNow = use(fold)
		local row = rowHeight(use)
		h += PAD
		for _, g in use(groups) do
			h += GAP + use(header)
			if not TrackerFold.isFolded(foldNow, g.id) then
				h += #g.rows * (row + GAP)
			end
		end
		return h
	end
	local height = scope:Computed(function(use): number
		return heightOf(use, use(folded))
	end)
	local function widthOf(use: Fusion.Use): number
		return if use(PhoneLayout.Compact) then PhoneHud.PANEL_WIDTH elseif use(touch) then WIDTH_TOUCH else WIDTH_PC
	end
	local handle = HudDrag.new(scope, "timers", function(use)
		return widthOf(use)
	end, function(use)
		return heightOf(use, not use(open))
	end)
	local slot = HudSlots.join(
		scope,
		"timers",
		scope:Computed(function(use): HudSlots.Box
			local w, h = widthOf(use), heightOf(use, not use(open))
			return {
				shown = use(shown),
				w = w,
				h = h,
				line = use(header),
				custom = HudSlots.moved(use(handle.corner), w, h, use(handle.scale)),
			}
		end)
	)

	-- the header's value while folded: the daily countdown, else the first group's value
	local value = scope:Computed(function(use): string
		local list = use(groups)
		return if list[1] then list[1].value else ""
	end)

	local lines = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		if use(folded) then
			return out
		end
		local foldNow = use(fold)
		local row = rowHeight(use)
		local order = 1
		for _, g in use(groups) do
			order += 1
			local isFolded = TrackerFold.isFolded(foldNow, g.id)
			local id = g.id
			table.insert(
				out,
				PanelHeader.new(s, {
					Name = `Group_{id}`,
					LayoutOrder = order,
					Title = g.title,
					Value = g.value,
					KeepValue = true,
					Open = not isFolded,
					Color = Theme.Iron.Heading,
					OnClick = function()
						toggleFold(id)
					end,
				})
			)
			if not isFolded then
				for _, build in g.rows do
					order += 1
					table.insert(out, build(s, order, row))
				end
			end
		end
		return out
	end)

	local body = scope:New("Frame")({
		Name = "Body",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		ClipsDescendants = true,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIPadding")({
				PaddingBottom = scope:Computed(function(use): UDim
					return UDim.new(0, if use(folded) then 0 else PAD)
				end),
				PaddingLeft = UDim.new(0, 10),
				PaddingRight = UDim.new(0, 10),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, GAP) }),
			PanelHeader.new(scope, {
				LayoutOrder = 1,
				Title = scope:Computed(function(use): string
					return `⌛ {Text.get(use, "timers.title")}`
				end),
				Value = value,
				Color = Theme.Brass.Bright,
				Open = unfolded,
				OnClick = function()
					if Fusion.peek(forced) then
						HudSlots.bring("timers")
						Section.set("hudTimers", true)
						return
					end
					Section.set("hudTimers", not Fusion.peek(open))
				end,
			}),
			lines :: any,
		},
	})
	return HudDrag.frame(scope, handle, {
		Name = "TimerPanel",
		AnchorPoint = Vector2.zero,
		Position = HudSlots.position(scope, slot),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(widthOf(use), use(height))
		end),
		Visible = HudSlots.visible(scope, slot, shown, handle.corner),
		Content = body,
	})
end

return TimerPanel
