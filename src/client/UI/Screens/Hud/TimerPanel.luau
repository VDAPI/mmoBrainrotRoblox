--!strict
-- Timers panel (owner 2026-12-10: "a separate window for the quests and for the timers, do not mix them in one
-- window"). Everything that counts down left the quest tracker (Hud/QuestTracker) for this panel of the HUD column:
-- the Elite II respawn timers (Hud/Elite2Timer). Powroty 2026-12-15 (audit C1): the daily and weekly contracts left it
-- for the journal ("Ogłoszenia") and the notice board; only real timers stay here. It shows
-- only while one of them has something to say. Like the event panels it is moved by its tab and scaled by its corner
-- (UI/HudDrag, HudLayout "timers"), its header folds it on the account (Section.state "hudTimers", Data/Folds/Hud)
-- and its groups keep the tracker's group folds (Logic/TrackerFold "e2", "feast", "tourney").
-- Audit R01 P1: the guild's running feasts are a group too ("feast", Logic/GuildBonus).
-- HUD R02 kolumna (audit hud.kolumna P1, P2, P4; owner's P12): the panel stands UNDER the quest tracker (Logic/HudStack
-- ORDER), so it folds and hides first; it is a plate of the column (PanelHeader.plate, Kind "timers": the hourglass
-- medallion, no glyph in the title) and its groups are thin captions (PanelHeader.caption: one level of folding), not
-- a second row of panel headers.
-- Audit lochy R01 P3 (owner 2026-12-15): a character of the world boss's reward level always has his one line
-- ("worldboss"): "Hrimvald" with the next start ("19:00", "now" during the fight), under it the luck ("Luck 12/15",
-- rewarded fights without one of his items, Data/WorldBoss.reward.named.pityAt). UI review 2, round 4: every group shows
-- only from a day before its start (the arena window has the tournament all week) with one time on its line.
-- 2026-12-15 turniej_wdr (audit P3, the tournament seen all week): the group "tourney": "⚜ Turniej · sob 20:00" with
-- the time to the start (the player's own clock), under it "✓ Zapisany (60–79)" with the signups of the bracket
-- ("23/32") or "Zapisz się"; a click on the line opens the tournament tab (props.OpenTourney). It shows from level 20
-- on a world server while the week's signups run; from the Saturday confirmation on, the tournament's own panel
-- (Hud/TourneyPanel) takes over.
-- Audit R01 world events P1 (owner 2026-12-15): the calendar ("events", on top, folded to its header with the nearest
-- event): the next CALENDAR_ROWS events of Logic/EventCalendar in the player's own time (UI/ClockText) with their
-- place, a click opens the map there (the Blood Moon its window, the tournament its tab); the line "(i)" holds the
-- big events of the week and the last announcements of the world's events (UI/EventLog).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local ClockText = require(script.Parent.Parent.Parent.ClockText)
local EventCalendar = require(ReplicatedStorage.Shared.Logic.EventCalendar)
local EventLog = require(script.Parent.Parent.Parent.EventLog)
local Device = require(script.Parent.Parent.Parent.Device)
local Elite2Timer = require(script.Parent.Elite2Timer)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local GuildBonus = require(ReplicatedStorage.Shared.Logic.GuildBonus)
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local HudDrag = require(script.Parent.Parent.Parent.HudDrag)
local HudReveal = require(ReplicatedStorage.Shared.Logic.HudReveal)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local Net = require(ReplicatedStorage.Shared.Net)
local Notify = require(script.Parent.Parent.Parent.Notify)
local PanelHeader = require(script.Parent.PanelHeader)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local QuestRows = require(ReplicatedStorage.Shared.Logic.QuestRows)
local Section = require(script.Parent.Parent.Parent.Components.Section)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local Tourney = require(ReplicatedStorage.Shared.Logic.Tourney)
local TrackerFold = require(ReplicatedStorage.Shared.Logic.TrackerFold)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)
local WorldEvents = require(ReplicatedStorage.Shared.Logic.WorldEvents)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- What a calendar line opens (QuestController: the map at the place, the Blood Moon window, the tournament tab).
export type EventTarget = { key: string, map: string?, x: number?, z: number? }

export type Props = {
	OpenTourney: (() -> ())?, -- the arena window's tournament tab
	OpenEvent: ((target: EventTarget) -> ())?, -- audit R01 P1: a calendar line
}

local PAD = 8
local GAP = 3
local ROW_PC, ROW_TOUCH = 22, 28
local ROW_ICON = 18 -- a calendar line's picture
local INDENT = PanelHeader.ROW_INSET -- UI review 2, round 4: the rows start under the texts of Cele
local CALENDAR_ROWS = 4 -- audit R01 P1: the nearest events shown open
local SOON = 3600 -- in a fight the panel shows only with a start this near
local DAY = 24 * 3600 -- round 4: the panel names only what starts within a day
local FAR = 20 * 3600 -- a start this far ahead shows its weekday

-- World boss occurrences seen ending (killed or gone) in this session: they free the rest of their window
-- (audit R01 P8, the server's rule in Logic/EventCalendar.bossBlocks)
local bossDone: { [string]: boolean } = {}

-- "0:52" under a day, "2 d 5 h" for longer
local function countdown(left: number): string
	left = math.max(0, left)
	if left >= 86400 then
		return `{math.floor(left / 86400)} d {math.floor((left % 86400) / 3600)} h`
	end
	return string.format("%d:%02d", math.floor(left / 3600), math.floor((left % 3600) / 60))
end

-- A group of the panel: its id (TrackerFold), header, value and its lines (each a builder of one row).
-- `live`: it runs now.
type Group = {
	id: string,
	title: string,
	value: string,
	live: boolean?,
	rows: { (s: Scope, order: number, h: number) -> Instance },
}

-- "14:40" in the player's own time; "Tue 20:00" when far ahead.
local function whenText(use: Fusion.Use, startsAt: number, t: number): string
	return ClockText.withDay(startsAt, t, function(key)
		return Text.get(use, key)
	end)
end

local function TimerPanel(scope: Scope, props: Props?): Instance
	local openTourney = if props then props.OpenTourney else nil
	local openEvent = if props then props.OpenEvent else nil
	local worldEvent = State.Value({ "worldEvent" })
	local eventLog = EventLog.Lines
	local tourney = State.Value({ "tourney" })
	local level = State.Value({ "character", "level" })
	local tutorial = State.Value({ "character", "tutorial" })
	local guild = State.Value({ "guild" })
	local worldBoss = State.Value({ "worldBoss" })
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

	-- the minute of the clock (the feasts' countdowns)
	local minute = scope:Value(math.floor(Clock.now() / 60))
	-- UI review 2, round 3: in a fight only what starts within the hour is worth the room
	local boss = State.Value({ "boss" })
	local fighting = scope:Value(false)
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			acc += dt
			if acc >= 1 then
				acc = 0
				local combat = Notify.InCombat()
				if combat ~= Fusion.peek(fighting) then
					fighting:set(combat)
				end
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
	-- (`icon`: a hudicons picture before the name, `glyph` its plain stand-in)
	local function textRow(
		text: string,
		progress: string,
		color: Color3,
		tip: string?,
		onClick: (() -> ())?,
		icon: string?,
		glyph: string?
	)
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
					if icon
						then ArtIcon(s, {
							Name = "Icon",
							LayoutOrder = 0,
							Key = UiArt.hudIcon(icon),
							Glyph = glyph or "◆",
							GlyphColor = color,
							Size = UDim2.fromOffset(ROW_ICON, ROW_ICON),
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
						}) :: any
						else nil,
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
			return row
		end
	end

	-- audit R01 P8: a world boss seen killed or gone no longer holds the world events after it
	local doneBoss = scope:Computed(function(use): { [string]: boolean }
		local wb = use(worldBoss)
		if type(wb) == "table" and type(wb.id) == "string" and (wb.phase == "slain" or wb.phase == "left") then
			bossDone[wb.id] = true
		end
		return table.clone(bossDone)
	end)

	-- audit R01 P1: the calendar group (its rows, the header's nearest event)
	local function calendarGroup(use: Fusion.Use, t: number): Group?
		local done = use(doneBoss)
		local entries: { EventCalendar.Entry } = {}
		for _, e in EventCalendar.upcoming(t, CALENDAR_ROWS, done) do
			if e.startsAt - t <= DAY then
				table.insert(entries, e)
			end
		end
		-- the running or warned world event: its ground (picked at the warning); one outside the calendar (an admin's)
		-- goes first
		local live = use(worldEvent)
		local liveEntry: EventCalendar.Entry? = nil
		if type(live) == "table" and type(live.map) == "string" and type(live.startsAt) == "number" then
			local matched = false
			for _, e in entries do
				if (e.key == "invasion" or e.key == "champion") and math.abs(e.startsAt - live.startsAt) < 120 then
					matched = true
				end
			end
			if not matched then
				local def = WorldEvents.kindOf(tostring(live.kind))
				if def then
					liveEntry = {
						key = def.id,
						glyph = def.glyph,
						nameKey = def.nameKey,
						startsAt = live.startsAt,
						endsAt = tonumber(live.endsAt) or live.startsAt,
					}
					table.insert(entries, 1, liveEntry :: EventCalendar.Entry)
					if #entries > CALENDAR_ROWS then
						table.remove(entries)
					end
				end
			end
		end
		if #entries == 0 then
			return nil
		end
		local function placeOf(e: EventCalendar.Entry): (string?, EventTarget)
			local target: EventTarget = { key = e.key, map = e.map, x = e.x, z = e.z }
			if
				(e.key == "invasion" or e.key == "champion")
				and type(live) == "table"
				and type(live.map) == "string"
				and math.abs((tonumber(live.startsAt) or 0) - e.startsAt) < 120
			then
				local area = Areas.areaById(live.area)
				target = { key = e.key, map = live.map, x = live.x, z = live.z }
				return if area then Text.get(use, area.nameKey) else nil, target
			end
			return if e.placeKey then Text.get(use, e.placeKey) else nil, target
		end
		local rows = {}
		local nearest = ""
		for i, e in entries do
			local name = Text.get(use, e.nameKey)
			local place, target = placeOf(e)
			local running = e.startsAt <= t
			local time = if running then Text.get(use, "calendar.now") else whenText(use, e.startsAt, t)
			local label = if place then `{name} · {place}` else name
			if i == 1 then
				nearest = time
			end
			local open = openEvent
			table.insert(
				rows,
				textRow(
					label,
					time,
					if running then Theme.Iron.Success else Theme.Iron.Text,
					`{label} · {time}`,
					if open
						then function()
							open(target)
						end
						else nil,
					EventCalendar.ART[e.key] or "md_event",
					"◆"
				)
			)
		end
		-- (i): the big events of the week and the last announcements
		local lines: { string } = { Text.get(use, "calendar.week") }
		for _, e in EventCalendar.week(t, done) do
			table.insert(lines, `{whenText(use, e.startsAt, t - FAR)} · {Text.get(use, e.nameKey)}`)
		end
		table.insert(lines, Text.get(use, "calendar.hourly"))
		local log = use(eventLog)
		if #log > 0 then
			table.insert(lines, "")
			table.insert(lines, Text.get(use, "calendar.log"))
			for _, line in log do
				table.insert(lines, `{ClockText.hhmm(line.at)} {line.text}`)
			end
		end
		table.insert(rows, textRow(Text.get(use, "calendar.more"), "", Theme.Iron.TextMuted, table.concat(lines, "\n")))
		-- folded, its line names the event itself (open, its rows do)
		local first = entries[1]
		local named = TrackerFold.isFolded(use(fold), "events")
		return {
			id = "events",
			title = Text.get(use, if named then first.nameKey else "tracker.group.events"),
			value = nearest,
			live = first.startsAt <= t,
			rows = rows,
		}
	end

	-- the groups that show now (none: the panel hides)
	local groups = scope:Computed(function(use): { Group }
		local out: { Group } = {}
		local stage: HudReveal.Stage = HudReveal.stage(use(tutorial))
		local t = use(minute) * 60
		if HudReveal.trackerGroup("events", stage) then
			local calendar = calendarGroup(use, Clock.now())
			if calendar then
				table.insert(out, calendar)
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
			local active = marker.state == "active"
			local startsAt = if marker.state == "idle" or marker.state == "warn"
				then marker.at or t
				else WorldBoss.next(t).startsAt
			if active or startsAt - t <= DAY then
				local p = use(pity)
				local luck = Text.get(use, "worldboss.timer.luck", {
					n = math.clamp(
						if type(p) == "number" then math.floor(p) else 0,
						0,
						WorldBoss.Data.reward.named.pityAt
					),
					max = WorldBoss.Data.reward.named.pityAt,
				})
				table.insert(out, {
					id = "worldboss",
					title = Text.get(use, WorldBoss.def().nameKey),
					value = if active then Text.get(use, "worldboss.timer.now") else whenText(use, startsAt, t),
					live = active :: boolean?,
					rows = { textRow(luck, "", Theme.Iron.TextMuted) },
				})
			end
		end
		-- 2026-12-15 turniej_wdr: the Champion's Tournament all week (level 20+, a world server, the week's signups)
		local tt = use(tourney)
		local lvl = tonumber(use(level)) or 0
		if
			type(tt) == "table"
			and tt.server == "world"
			and (tt.phase == "idle" or tt.phase == "signup")
			and (tonumber(tt.startAt) or 0) > 0
			and (tonumber(tt.startAt) :: number) - t <= DAY
			and Tourney.bracketOf(lvl) ~= nil
			and HudReveal.trackerGroup("tourney", stage)
		then
			local startAt = tonumber(tt.startAt) :: number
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
				title = Text.get(use, "tourney.timer"),
				value = whenText(use, startAt, t),
				rows = rows,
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
	local soon = scope:Computed(function(use): boolean
		if #use(e2.list) > 0 then
			return true
		end
		local t = use(minute) * 60
		for _, e in EventCalendar.upcoming(t, CALENDAR_ROWS, use(doneBoss)) do
			if e.startsAt > t and e.startsAt - t <= SOON then
				return true
			end
		end
		return false
	end)
	local shown = scope:Computed(function(use): boolean
		if (use(fighting) or type(use(boss)) == "table") and not use(soon) then
			return false
		end
		return #use(groups) > 0
	end)
	-- round 3: under an open window it steps out of sight with the goals over it (it keeps its slot)
	local inSight = scope:Computed(function(use): boolean
		return use(shown) and not use(HudCover.Open)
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
			h += GAP + PanelHeader.captionHeight(use(touch) == true)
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
		return PanelHeader.width(use(touch) == true, use(PhoneLayout.Compact))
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

	-- the header's value while folded: the first group's value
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
				PanelHeader.caption(s, {
					Name = `Group_{id}`,
					LayoutOrder = order,
					Title = g.title,
					Value = g.value,
					Live = g.live,
					Open = not isFolded,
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
		BackgroundTransparency = 1,
		ClipsDescendants = true,
		[Children] = {
			scope:New("UIPadding")({
				PaddingBottom = scope:Computed(function(use): UDim
					return UDim.new(0, if use(folded) then 0 else PAD)
				end),
				PaddingLeft = UDim.new(0, PanelHeader.PAD_LEFT),
				PaddingRight = UDim.new(0, PanelHeader.PAD_RIGHT),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, GAP) }),
			PanelHeader.new(scope, {
				LayoutOrder = 1,
				Kind = "timers",
				Title = Text.T(scope, "timers.title"),
				Color = Theme.Iron.Heading,
				Value = value,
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
		Visible = HudSlots.visible(scope, slot, inSight, handle.corner),
		Content = PanelHeader.plate(scope, { Kind = "timers", Content = body }),
	})
end

return TimerPanel
