--!strict
-- The "Tournament" tab of the arena window (S130, DESIGN-17 §8). Without a bracket on this server: the date (Saturday,
-- UTC and the player's own time), the phase with its next moment and a countdown, the player's bracket (or the level
-- needed), "Sign up" / "Withdraw" (only in the signup phase; otherwise off with the phase's hint), the count of the
-- signed in the bracket out of the cap with the threshold of a full list, "this server only" in the local mode, the
-- rewards from Data/Arena.TOURNEY, the character's tournaments and the Champions of Vaelthorn (TourneyInfo.hall). With
-- a bracket here (`tourney.live`): the player's state, the bracket (ArenaWindow/TourneyBracket) and the way out. PC: two
-- columns; a phone: one column in the window's scrolling frame, buttons 44 px.
-- 2026-10-21 (owner: too many descriptions): the description and the Champion's reward are one short line each, the
-- full texts behind an "i" (Components/InfoLine; the description's "i" in the card title, which is built once).
-- 2026-12-09 (owner: "unreadable, lots of text, what do you actually get?"): the description only behind the card's
-- "i"; the date and the countdown as 📅 / ⏳ lines; the rewards as a medal and chips per place (ArenaWindow/RewardChips:
-- title and days, cosmetic swatch, Dragon Currency, the tokens of every fighter), how they arrive behind the "i" of
-- "Rewards"; the character's tournaments only once there are some; one line when nobody holds the title yet.
-- 2026-12-15 turniej_wdr (owner: the audit's P3/P4/P6 accepted): "📅 Saturday 20:00" and "⏳ Start in 2 d 4 h"; the
-- week's signups and the "I'm here" times in one line; the bracket's signups as "23/32" with a bar (the confirmed in
-- the confirmation); "I'm here" next to "Withdraw" while the confirmation runs; the champions with their title count
-- ("3×") and the whole history (finalist, final's score, players) under "More ▸" (TourneyHall, read on opening).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Details = require(script.Parent.Parent.Parent.Components.Details)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local ClockText = require(script.Parent.Parent.Parent.ClockText)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoLine = require(script.Parent.Parent.Parent.Components.InfoLine)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local RewardChips = require(script.Parent.RewardChips)
local Schedule = require(ReplicatedStorage.Shared.Logic.Schedule)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Tourney = require(ReplicatedStorage.Shared.Logic.Tourney)
local TourneyBracket = require(script.Parent.TourneyBracket)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

export type Props = {
	Info: Fusion.UsedAs<any>, -- the last TourneyInfo answer
	Sign: (sign: boolean) -> (),
	Leave: () -> (),
	ErrorText: (key: string) -> string,
}

local RULES = Arena.TOURNEY

-- "18:50 UTC (20:50)": the UTC time and the player's own.
local function both(t: number): string
	return `{ClockText.hhmm(t, true)} UTC ({ClockText.hhmm(t, false)})`
end

local MARK = 20 -- R02b: the picture before a line (label's `mark`)

local function label(
	s: Scope,
	order: number,
	text: Fusion.UsedAs<string>,
	size: number?,
	color: Fusion.UsedAs<Color3>?,
	font: Font?,
	mark: RewardChips.Mark? -- R02b: a picture (with its plain glyph) before the line instead of a colour emoji
): Instance
	return s:New("TextLabel")({
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Text = text,
		TextWrapped = true,
		FontFace = font or Theme.Fonts.Body,
		TextSize = size or Theme.TextSize.Small,
		TextColor3 = color or Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		[Children] = if mark
			then {
				s:New("UIPadding")({ PaddingLeft = UDim.new(0, MARK + 6) }),
				ArtIcon(s, {
					Key = mark.art,
					Glyph = mark.glyph,
					GlyphColor = color or Theme.Paper.Text,
					Position = UDim2.fromOffset(-(MARK + 6), 0),
					Size = UDim2.fromOffset(MARK, MARK),
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
				}),
			} :: any
			else nil,
	})
end

-- A titled card; with `info` an "i" after the title.
local function card(
	s: Scope,
	order: number,
	titleKey: string,
	size: Fusion.UsedAs<UDim2>,
	body: any,
	info: Fusion.UsedAs<string>?
): Instance
	local title = if info
		then InfoLine.new(s, {
			LayoutOrder = 0,
			Text = Text.T(s, titleKey),
			Info = info,
			Font = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Body,
			Color = Theme.Paper.Heading,
		})
		else label(s, 0, Text.T(s, titleKey), Theme.TextSize.Body, Theme.Paper.Heading, Theme.Fonts.Display)
	return s:New("Frame")({
		LayoutOrder = order,
		Size = size,
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Raised,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			s:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = 1 }),
			s:New("UIPadding")({
				PaddingTop = UDim.new(0, 10),
				PaddingBottom = UDim.new(0, 12),
				PaddingLeft = UDim.new(0, 12),
				PaddingRight = UDim.new(0, 12),
			}),
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
			title,
			body,
		},
	})
end

local function placeText(use: Use, place: number): string
	local key, args = Tourney.placeKey(place)
	return Text.get(use, key, args)
end

-- "2 d 4 h" / "3 h 12 min" / "12:40": the time to the start.
local function untilText(use: Use, seconds: number): string
	local left = math.max(0, math.floor(seconds))
	if left >= 86400 then
		return Text.get(use, "tourney.in.days", { d = left // 86400, h = (left % 86400) // 3600 })
	elseif left >= 3600 then
		return Text.get(use, "tourney.in.hours", { h = left // 3600, m = (left % 3600) // 60 })
	end
	return Time.format(left)
end

-- "DD.MM.YYYY" of a tournament id ("YYYYMMDD", a forced one "YYYYMMDDfHHMM"); the id itself when it is not a date.
local function dateOf(use: Use, id: string): string
	local y, m, d = string.match(id, "^(%d%d%d%d)(%d%d)(%d%d)")
	if not y then
		return id
	end
	return Text.get(use, "leaderboard.date", { d = d, m = m, y = y })
end

local function TourneyTab(scope: Scope, props: Props): Instance
	local tourney = State.Value({ "tourney" })
	local level = State.Value({ "character", "level" })
	local mine = State.Value({ "character", "tourney" })
	local slot = State.Value({ "session", "slot" })
	local touch = Device.Touch
	local now = scope:Value(Clock.now())
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			acc += dt
			if acc >= 1 then
				acc = 0
				now:set(Clock.now())
			end
		end)
	)
	local cardSize = scope:Computed(function(use): UDim2
		return if use(touch) then UDim2.fromScale(1, 0) else UDim2.new(0.5, -6, 0, 0)
	end)
	local myKey = scope:Computed(function(use): string?
		local s = use(slot)
		return if s ~= nil then `{Players.LocalPlayer.UserId}_{s}` else nil
	end)
	local live = scope:Computed(function(use): any
		local t = use(tourney)
		return if type(t) == "table" and type(t.live) == "table" then t.live else nil
	end)
	local hasLive = scope:Computed(function(use): boolean
		return use(live) ~= nil
	end)

	-- Signups ---------------------------------------------------------------------------------------------------------
	-- Three parts, so the per-second countdown never rebuilds the button (a click across a rebuild is lost): the head
	-- (date, phase, countdown, bracket) on `now`, the Sign up / Withdraw button built once, the tail (count, list) without
	-- the clock.
	local headBody = scope:Computed(function(use, s: Scope): any
		local t = use(tourney)
		local lvl = tonumber(use(level)) or 0
		local items: { any } =
			{ s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }) }
		local order = 0
		local function add(child: Instance)
			order += 1
			(child :: any).LayoutOrder = order
			table.insert(items, child)
		end
		local clock = use(now)
		local phase: Tourney.Phase, startAt = Tourney.phaseAt(clock)
		if type(t) == "table" and type(t.phase) == "string" and tonumber(t.startAt) then
			phase, startAt = t.phase :: Tourney.Phase, tonumber(t.startAt) :: number
		end
		local times = Tourney.times(startAt)
		add(
			label(
				s,
				0,
				Text.get(use, "tourney.when", {
					pl = Schedule.clockIn(startAt, Tourney.DEF.tz or { std = 0, dst = 0 }),
					["local"] = ClockText.hhmm(startAt, false),
				}),
				Theme.TextSize.Body,
				Theme.Paper.Heading,
				Theme.Fonts.BodyBold,
				{ glyph = "■", art = UiArt.hudIcon("calendar") }
			)
		)
		add(label(
			s,
			0,
			Text.get(use, `tourney.phase.{phase}`, {
				time = if phase == "idle" then both(times.open) else ClockText.hhmm(times.organize),
				from = ClockText.hhmm(times.close),
				to = ClockText.hhmm(times.organize),
			}),
			nil,
			Theme.Paper.TextMuted
		))
		if (type(t) ~= "table" or not t.test) and phase ~= "running" then
			add(
				label(
					s,
					0,
					Text.get(use, "tourney.startIn", { time = untilText(use, startAt - clock) }),
					nil,
					Theme.Paper.Text,
					Theme.Fonts.BodyMedium,
					{ glyph = "∞", art = UiArt.hudIcon("st_wait") }
				)
			)
		end
		if type(t) == "table" and t.server ~= nil and t.server ~= "world" then
			add(label(s, 0, Text.get(use, "tourney.worldOnly"), nil, Theme.Paper.Warning))
			return items
		end
		local bracket = Tourney.bracketOf(lvl)
		if not bracket then
			add(
				label(s, 0, Text.get(use, "tourney.error.level", { level = Arena.MIN_LEVEL }), nil, Theme.Paper.Warning)
			)
			return items
		end
		local signed = if type(t) == "table" and type(t.signed) == "table" then t.signed else nil
		add(
			label(
				s,
				0,
				Text.get(
					use,
					"tourney.bracket",
					{ range = Tourney.rangeOf(if signed then signed.bracket else bracket) }
				)
			)
		)
		return items
	end)
	-- a world server and a bracket for the level: the button and the tail show
	local signable = scope:Computed(function(use): boolean
		local t = use(tourney)
		if type(t) == "table" and t.server ~= nil and t.server ~= "world" then
			return false
		end
		return Tourney.bracketOf(tonumber(use(level)) or 0) ~= nil
	end)
	local signedNow = scope:Computed(function(use): any
		local t = use(tourney)
		return if type(t) == "table" and type(t.signed) == "table" then t.signed else nil
	end)
	local phaseNow = scope:Computed(function(use): Tourney.Phase
		local t = use(tourney)
		if type(t) == "table" and type(t.phase) == "string" and tonumber(t.startAt) then
			return t.phase :: Tourney.Phase
		end
		return (Tourney.phaseAt(use(now)))
	end)
	local signOpen = scope:Computed(function(use): boolean
		local phase: any = use(phaseNow)
		return Tourney.signable(phase :: Tourney.Phase)
	end)
	-- "I'm here": signed, not confirmed yet, the confirmation runs
	local canHere = scope:Computed(function(use): boolean
		local signed = use(signedNow)
		return use(signable) and signed ~= nil and not signed.here and use(phaseNow) == "confirm"
	end)
	local hereButton = Button(scope, {
		LayoutOrder = 2,
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		Visible = canHere,
		Variant = "primary",
		Text = Text.T(scope, "tourney.here"),
		OnClick = function()
			task.spawn(NetCall.invoke, "TourneyHere")
		end,
	})
	local signButton = Button(scope, {
		LayoutOrder = 3,
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		Visible = signable,
		Variant = scope:Computed(function(use): any
			return if use(signedNow) then "secondary" else "primary"
		end),
		Disabled = scope:Computed(function(use): boolean
			return not use(signOpen)
		end),
		Text = scope:Computed(function(use): string
			return Text.get(use, if use(signedNow) then "tourney.unsign" else "tourney.signup")
		end),
		OnClick = function()
			props.Sign(Fusion.peek(signedNow) == nil)
		end,
	})
	local tailBody = scope:Computed(function(use, s: Scope): any
		local info = use(props.Info)
		local items: { any } =
			{ s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }) }
		if not use(signable) then
			return items
		end
		local order = 0
		local function add(child: Instance)
			order += 1
			(child :: any).LayoutOrder = order
			table.insert(items, child)
		end
		local signed = use(signedNow)
		local range =
			Tourney.rangeOf(if signed then signed.bracket else Tourney.bracketOf(tonumber(use(level)) or 0) :: string)
		if signed then
			add(
				label(
					s,
					0,
					Text.get(use, if signed.here then "tourney.signedHere" else "tourney.signed", { range = range }),
					nil,
					Theme.Paper.Success,
					Theme.Fonts.BodyBold
				)
			)
		end
		if type(info) == "table" then
			if type(info.count) == "number" then
				add(label(s, 0, Text.get(use, "tourney.count", { range = range, n = info.count, cap = RULES.cap })))
				-- the list's fill as a bar
				add(s:New("Frame")({
					Size = UDim2.new(1, 0, 0, 8),
					BackgroundColor3 = Theme.Paper.Rule,
					[Children] = {
						s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
						s:New("Frame")({
							Size = UDim2.fromScale(math.clamp(info.count / RULES.cap, 0, 1), 1),
							BackgroundColor3 = Theme.Paper.Success,
							[Children] = s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
						}),
					},
				}))
				if use(phaseNow) == "confirm" and type(info.confirmed) == "number" then
					add(label(s, 0, Text.get(use, "tourney.confirmed", { n = info.confirmed, all = info.count })))
				end
				if info.count > RULES.cap and type(info.overflowRating) == "number" then
					add(
						label(
							s,
							0,
							Text.get(use, "tourney.overflow", { rating = info.rating or 0, min = info.overflowRating }),
							nil,
							Theme.Paper.Warning
						)
					)
				end
			end
			if info.mode == "local" then
				add(label(s, 0, Text.get(use, "tourney.local"), nil, Theme.Paper.Warning))
			end
		end
		return items
	end)
	local function part(order: number, body: any): Instance
		return scope:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = body,
		})
	end
	local signupBody: { any } = {
		scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
		part(1, headBody :: any),
		hereButton,
		signButton,
		part(4, tailBody :: any),
	}

	-- Rewards and the character's tournaments ---------------------------------------------------------------------------
	local rewardsBody = scope:Computed(function(use, s: Scope): any
		local items: { any } =
			{ s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }) }
		local info = use(props.Info)
		local players = if type(info) == "table"
				and type(info.count) == "number"
				and info.count > 0
			then info.count
			else nil
		for _, row in RewardChips.tourney(use, s, 1, players) do
			table.insert(items, row)
		end
		local st = use(mine)
		local played = if type(st) == "table" then tonumber(st.played) or 0 else 0
		local won = if type(st) == "table" then tonumber(st.won) or 0 else 0
		local best = if type(st) == "table" then tonumber(st.best) or 0 else 0
		if played == 0 then
			return items
		end
		table.insert(
			items,
			label(
				s,
				20,
				Text.get(use, "tourney.stats", {
					played = played,
					won = won,
					best = if best > 0 then placeText(use, best) else "—",
				}),
				nil,
				Theme.Paper.Text,
				Theme.Fonts.BodyMedium
			)
		)
		return items
	end)

	-- The Champions of Vaelthorn ---------------------------------------------------------------------------------------
	local hallBody = scope:Computed(function(use, s: Scope): any
		local info = use(props.Info)
		local hall = if type(info) == "table" and type(info.hall) == "table" then info.hall else {}
		local isTouch = use(touch)
		-- 2026-12-09: nobody holds the title yet in any bracket: one line, not the same sentence in every column
		local anyone = false
		for _, b in Arena.BRACKETS do
			local list = hall[b.id]
			anyone = anyone or (type(list) == "table" and #list > 0)
		end
		if not anyone then
			return label(s, 1, Text.get(use, "tourney.hall.none"), Theme.TextSize.Small, Theme.Paper.TextMuted)
		end
		local items: { any } = {
			s:New("UIListLayout")({
				FillDirection = if isTouch then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 8),
			}),
		}
		for i, b in Arena.BRACKETS do
			local list = hall[b.id]
			local rows: { any } = {
				s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
				label(s, 0, `{b.min}–{b.max}`, Theme.TextSize.Small, Theme.Paper.Heading, Theme.Fonts.BodyBold),
			}
			if type(list) ~= "table" or #list == 0 then
				table.insert(rows, label(s, 1, "—", Theme.TextSize.Small, Theme.Paper.TextMuted))
			else
				for n, row in list do
					local className = Text.get(use, `class.{row.class}.name`)
					local wins = tonumber(row.wins) or 1
					local times = if wins > 1 then ` · {Text.get(use, "tourney.hall.times", { n = wins })}` else ""
					table.insert(
						rows,
						label(
							s,
							n,
							`{dateOf(use, row.id)} · {row.name} ({className}){times}`,
							14,
							if n == 1 then Theme.Paper.Heading else Theme.Paper.Text,
							if n == 1 then Theme.Fonts.BodyBold else Theme.Fonts.Body
						)
					)
				end
			end
			table.insert(
				items,
				s:New("Frame")({
					LayoutOrder = i,
					Size = if isTouch then UDim2.fromScale(1, 0) else UDim2.new(0.25, -6, 0, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = rows,
				})
			)
		end
		return items
	end)

	-- The whole Hall of Fame (TourneyHall): newest first, one entry per tournament and group; the finalist, the final's
	-- score and the players under the champion when known (older entries have only the champion).
	local function historyBody(s: Scope): any
		local data = s:Value(nil :: any)
		task.spawn(function()
			local ok, champions = Net.Invoke("TourneyHall")
			if ok and type(champions) == "table" then
				data:set(champions)
			else
				data:set({})
			end
		end)
		return s:Computed(function(use, s2: Scope): any
			local hall = use(data)
			local items: { any } = {
				s2:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
			}
			if hall == nil then
				table.insert(items, label(s2, 1, "…", Theme.TextSize.Small, Theme.Paper.TextMuted))
				return items
			end
			local rows: { any } = {}
			local seen: { [string]: boolean } = {}
			for _, b in Arena.BRACKETS do
				for _, row in (if type(hall[b.id]) == "table" then hall[b.id] else {}) :: { any } do
					local range = if type(row.range) == "string" then row.range else `{b.min}–{b.max}`
					local id = `{row.id}|{range}`
					if not seen[id] then
						seen[id] = true
						table.insert(rows, { row = row, range = range, order = b.min })
					end
				end
			end
			if #rows == 0 then
				table.insert(items, label(s2, 1, Text.get(use, "tourney.hall.none"), nil, Theme.Paper.TextMuted))
				return items
			end
			table.sort(rows, function(x: any, y: any): boolean
				if x.row.id ~= y.row.id then
					return x.row.id > y.row.id
				end
				return x.order < y.order
			end)
			for i, r in rows do
				local row = r.row
				local wins = tonumber(row.wins) or 1
				local head = Text.get(use, "tourney.hall.row", {
					date = dateOf(use, row.id),
					range = r.range,
					name = row.name,
					class = Text.get(use, `class.{row.class}.name`),
				})
				if wins > 1 then
					head ..= ` · {Text.get(use, "tourney.hall.times", { n = wins })}`
				end
				table.insert(
					items,
					label(s2, i * 2 - 1, head, Theme.TextSize.Small, Theme.Paper.Heading, Theme.Fonts.BodyBold)
				)
				if type(row.fin) == "string" then
					table.insert(
						items,
						label(
							s2,
							i * 2,
							Text.get(use, "tourney.hall.final", {
								name = row.fin,
								score = if type(row.score) == "string" then row.score else "",
								n = tonumber(row.n) or 0,
							}),
							Theme.TextSize.Small,
							Theme.Paper.TextMuted
						)
					)
				end
			end
			return items
		end)
	end

	-- A bracket on this server ------------------------------------------------------------------------------------------
	local liveBody = scope:Computed(function(use, s: Scope): any
		local l = use(live)
		use(now) -- the return countdown
		local items: { any } =
			{ s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }) }
		if not l then
			return items
		end
		local me = if type(l.me) == "table" then l.me else {}
		local status: string
		if me.state == "fighting" then
			status = Text.get(use, "tourney.called", { field = me.field or 1 })
		elseif me.state == "waiting" then
			status = Text.get(use, "tourney.waiting")
		elseif me.state == "out" then
			status = Text.get(use, "tourney.out", { place = placeText(use, me.place or 0) })
		elseif me.state == "champion" then
			status = Text.get(use, "tourney.youChampion")
		else
			status = Text.get(use, "tourney.spectating")
		end
		table.insert(
			items,
			label(
				s,
				1,
				`{Text.get(use, "tourney.title")} · {l.range}`,
				Theme.TextSize.Body,
				Theme.Paper.Heading,
				Theme.Fonts.Display
			)
		)
		table.insert(items, label(s, 2, status, Theme.TextSize.Body, Theme.Paper.Text, Theme.Fonts.BodyBold))
		if tonumber(l.endsAt) then
			table.insert(
				items,
				label(
					s,
					3,
					Text.get(
						use,
						"tourney.ending",
						{ s = math.max(0, math.ceil(l.endsAt - workspace:GetServerTimeNow())) }
					),
					nil,
					Theme.Paper.Warning
				)
			)
		end
		return items
	end)

	return scope:New("Frame")({
		Name = "Tourney",
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 12) }),
			-- no bracket here: the signups, the rewards, the champions
			scope:New("Frame")({
				Name = "Top",
				LayoutOrder = 1,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return not use(hasLive)
				end),
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 12),
						FillDirection = scope:Computed(function(use): Enum.FillDirection
							return if use(touch) then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal
						end),
					}),
					card(
						scope,
						1,
						"tourney.title",
						cardSize,
						scope:New("Frame")({
							Size = UDim2.fromScale(1, 0),
							AutomaticSize = Enum.AutomaticSize.Y,
							BackgroundTransparency = 1,
							LayoutOrder = 1,
							[Children] = signupBody :: any,
						}),
						Text.T(scope, "tourney.desc")
					),
					card(
						scope,
						2,
						"tourney.rewards.title",
						cardSize,
						scope:New("Frame")({
							Size = UDim2.fromScale(1, 0),
							AutomaticSize = Enum.AutomaticSize.Y,
							BackgroundTransparency = 1,
							LayoutOrder = 1,
							[Children] = rewardsBody :: any,
						}),
						scope:Computed(function(use): string
							return Text.get(use, "tourney.rewards.info", RewardChips.tourneyArgs())
						end)
					),
				},
			}),
			scope:New("Frame")({
				Name = "Hall",
				LayoutOrder = 2,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return not use(hasLive)
				end),
				[Children] = card(
					scope,
					1,
					"tourney.hall",
					UDim2.fromScale(1, 0),
					scope:New("Frame")({
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						LayoutOrder = 1,
						[Children] = {
							scope:New("UIListLayout")({
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 6),
							}),
							scope:New("Frame")({
								LayoutOrder = 1,
								Size = UDim2.fromScale(1, 0),
								AutomaticSize = Enum.AutomaticSize.Y,
								BackgroundTransparency = 1,
								[Children] = hallBody :: any,
							}),
							-- 2026-12-15 turniej_wdr (audit P6): the whole history, read when opened
							Details.new(scope, {
								LayoutOrder = 2,
								Build = function(s: Scope): any
									return historyBody(s)
								end,
							}),
						},
					})
				),
			}),
			-- a bracket here
			scope:New("Frame")({
				Name = "Live",
				LayoutOrder = 3,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Visible = hasLive,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }),
					scope:New("Frame")({
						LayoutOrder = 1,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						[Children] = liveBody :: any,
					}),
					TourneyBracket(scope, {
						Live = live,
						MyKey = myKey,
						LayoutOrder = 2,
						Height = scope:Computed(function(use): number
							return if use(touch) then 300 else 400
						end),
					}),
					Button(scope, {
						LayoutOrder = 3,
						Size = UDim2.fromOffset(260, Theme.Size.MinTouch),
						Variant = "danger",
						Text = Text.T(scope, "tourney.leave"),
						OnClick = props.Leave,
					}),
				},
			}),
		},
	})
end

return TourneyTab
