--!strict
-- Daily contracts line of the HUD column (powroty 2026-12-15, audit "3 z 5 + Skrzynia dnia",
-- docs/zespol/powroty/audyt/dzienne/RAPORT.md): apart from the timers (Hud/TimerPanel keeps the Elite II timers and
-- the feasts). One line that never goes away once the character has a list:
--   "📜 Zlecenia dnia   2/3 · 7:42"   while contracts are left before the chest,
--   "📜 Skrzynia dnia!   Odbierz"     (pulsing) once Daily.PER_DAY are paid and the chest waits,
--   "📜 Jutro: dzień 6   7:42"        after the chest, the streak's next day and the time to the new list.
-- On PC and a tablet up to ROWS open contracts stand under it (the nearest to done first); a phone keeps the one 52-px
-- line. A click or a tap opens the notice board window (props.Open, UI/Screens/QuestBoard); on the waiting chest the
-- header's click opens the chest at once (DailyChest). Moved and scaled like the event panels
-- (UI/HudDrag, HudLayout "dailies").
-- Owner 2026-12-16 after testing R02 ("I cannot fold the daily contracts: when I try, the notice board opens"): the
-- header line folds and opens the rows (Logic/TrackerFold "dailies", on the account); the board opens from the small
-- "Tablica" button at the header's end (PanelHeader Action, its own click) and from the rows.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Dailies = require(ReplicatedStorage.Shared.Logic.Dailies)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudDrag = require(script.Parent.Parent.Parent.HudDrag)
local HudReveal = require(ReplicatedStorage.Shared.Logic.HudReveal)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local PanelHeader = require(script.Parent.PanelHeader)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local QuestRows = require(ReplicatedStorage.Shared.Logic.QuestRows)
local QuestText = require(script.Parent.Parent.Parent.QuestText)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local TrackerFold = require(ReplicatedStorage.Shared.Logic.TrackerFold)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Open: () -> (), -- the "Zlecenia dnia" window
}

local WIDTH_PC = 280
local WIDTH_TOUCH = 240
local PAD = 6
local GAP = 3
local ROW_PC, ROW_TOUCH = 22, 28
local ROWS = 3 -- open contracts shown under the line (PC and a tablet)
local COUNT = 44 -- the "6/9" column: a fixed width, right-aligned, so every row's numbers stand in one line

type Row = { text: string, count: string, tip: string }
type Line = { title: string, value: string, ready: boolean, rows: { Row } }

local function DailyPanel(scope: Scope, props: Props): Instance
	local daily = State.Value({ "character", "quests", "daily" })
	local dayStreak = State.Value({ "account", "dayStreak" })
	local tutorial = State.Value({ "character", "tutorial" })
	local touch = Device.Touch

	-- the clock's minute (the countdown) and a half-second beat (the chest's pulse)
	local minute = scope:Value(math.floor(Clock.now() / 60))
	local beat = scope:Value(false)
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			acc += dt
			if acc >= 0.5 then
				acc = 0
				beat:set(not Fusion.peek(beat))
				local m = math.floor(Clock.now() / 60)
				if m ~= Fusion.peek(minute) then
					minute:set(m)
				end
			end
		end)
	)

	local line = scope:Computed(function(use): Line?
		local d = use(daily)
		if type(d) ~= "table" or type(d.list) ~= "table" or #d.list == 0 then
			return nil
		end
		if not HudReveal.trackerGroup("daily", HudReveal.stage(use(tutorial))) then
			return nil
		end
		local t = use(minute) * 60
		local today = Time.dayNumber(t)
		local secs = math.max(0, (today + 1) * 86400 - t)
		local left = string.format("%d:%02d", secs // 3600, (secs % 3600) // 60)
		local need = Quests.Daily.PER_DAY
		local p = Dailies.progress(d.list, need)
		if d.bonus == true then
			local tomorrow = Dailies.tomorrowDay(Dailies.series({ dayStreak = use(dayStreak) }, today), today)
			return {
				title = Text.get(use, "dailies.hud.tomorrow", { day = tomorrow }),
				value = left,
				ready = false,
				rows = {},
			}
		end
		if Dailies.bonusDue(d, need) then
			return {
				title = Text.get(use, "dailies.hud.chest"),
				value = Text.get(use, "dailies.hud.open"),
				ready = true,
				rows = {},
			}
		end
		-- the open contracts nearest to done first (a contract waiting for room in the backpack counts as done)
		local open: { { entry: any, share: number } } = {}
		for _, entry in d.list do
			if not entry.claimed and type(entry.objective) == "table" then
				local n = entry.objective.n or 1
				table.insert(open, { entry = entry, share = math.min(entry.progress or 0, n) / n })
			end
		end
		table.sort(open, function(a, b)
			return a.share > b.share
		end)
		local rows: { Row } = {}
		for i = 1, math.min(ROWS, #open) do
			local entry = open[i].entry
			local need1 = entry.objective.n or 1
			local have = math.min(entry.progress or 0, need1)
			local full = QuestText.objective(use, entry.objective, entry.progress or 0)
			table.insert(rows, {
				text = QuestRows.withoutCount(full, have, need1),
				count = if have >= need1 then QuestRows.DONE_MARK else `{have}/{need1}`,
				tip = full,
			})
		end
		return {
			title = Text.get(use, "dailies.hud.title"),
			value = `{p.claimed}/{need} · {left}`,
			ready = false,
			rows = rows,
		}
	end)
	local shown = scope:Computed(function(use): boolean
		return use(line) ~= nil
	end)
	local compact = PhoneLayout.Compact
	local forced = HudSlots.forced(scope, "dailies")
	-- the player's fold of the rows (the tracker's group folds; a click shows at once until the save comes back)
	local savedFold = State.Value({ "account", "settings", "trackerFold" })
	local liveFold = scope:Value(nil :: { [string]: boolean }?)
	scope:Observer(savedFold):onChange(function()
		local live = Fusion.peek(liveFold)
		if live and TrackerFold.same(live, Fusion.peek(savedFold)) then
			liveFold:set(nil)
		end
	end)
	local folded = scope:Computed(function(use): boolean
		local live = use(liveFold)
		return TrackerFold.isFolded(if live then live else use(savedFold), "dailies")
	end)
	local function toggleFold()
		local now = Fusion.peek(liveFold) or Fusion.peek(savedFold)
		local nextFold = TrackerFold.with(now, "dailies", not TrackerFold.isFolded(now, "dailies"))
		liveFold:set(nextFold)
		Net.Send("SetSetting", "trackerFold", nextFold)
	end
	local header = PanelHeader.Height(scope)
	local function rowHeight(use: Fusion.Use): number
		return if use(touch) then ROW_TOUCH else ROW_PC
	end
	-- the rows under the line: none on a phone, none while the player folded them
	local function rowCount(use: Fusion.Use): number
		local l = use(line)
		if not l or use(compact) or use(folded) then
			return 0
		end
		return #l.rows
	end
	-- the rows drawn: none either while the column folds the panel to its line (the column's own box never reads that:
	-- tests/hudslots.spec)
	local function drawnRows(use: Fusion.Use): number
		return if use(forced) then 0 else rowCount(use)
	end
	local function heightOf(use: Fusion.Use): number
		local n = rowCount(use)
		local h = use(header)
		if n > 0 then
			h += n * (rowHeight(use) + GAP) + PAD
		end
		return h
	end
	local function widthOf(use: Fusion.Use): number
		return if use(compact) then PhoneHud.PANEL_WIDTH elseif use(touch) then WIDTH_TOUCH else WIDTH_PC
	end
	local handle = HudDrag.new(scope, "dailies", widthOf, heightOf)
	local slot = HudSlots.join(
		scope,
		"dailies",
		scope:Computed(function(use): HudSlots.Box
			local w, h = widthOf(use), heightOf(use)
			return {
				shown = use(shown),
				w = w,
				h = h,
				line = use(header),
				custom = HudSlots.moved(use(handle.corner), w, h, use(handle.scale)),
			}
		end)
	)

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		local l = use(line)
		local n = drawnRows(use)
		if not l or n == 0 then
			return out
		end
		local h = rowHeight(use)
		for i = 1, n do
			local row = l.rows[i]
			table.insert(
				out,
				s:New("Frame")({
					Name = "Row",
					LayoutOrder = 1 + i,
					Size = UDim2.new(1, 0, 0, h),
					BackgroundTransparency = 1,
					[Children] = {
						s:New("TextLabel")({
							Name = "Name",
							Position = UDim2.fromOffset(12, 0),
							Size = UDim2.new(1, -(12 + COUNT + 4), 1, 0),
							BackgroundTransparency = 1,
							Text = `{QuestRows.OPEN_MARK} {row.text}`,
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
							Size = UDim2.new(0, COUNT, 1, 0),
							BackgroundTransparency = 1,
							Text = row.count,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = if row.count == QuestRows.DONE_MARK
								then Theme.Iron.Success
								else Theme.Brass.Bright,
							TextStrokeTransparency = 0.5,
							TextXAlignment = Enum.TextXAlignment.Right,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
					},
				})
			)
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
			scope:New("UIStroke")({
				Color = Theme.Brass.Bright,
				Thickness = Theme.Stroke.Normal,
				-- the chest waits: the frame breathes with the title
				Transparency = scope:Computed(function(use): number
					local l = use(line)
					return if l and l.ready and use(beat) then 0.1 else 1
				end),
			}),
			scope:New("Frame")({
				Name = "List",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, 10),
						PaddingRight = UDim.new(0, 10),
					}),
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, GAP) }),
					PanelHeader.new(scope, {
						LayoutOrder = 1,
						Title = scope:Computed(function(use): string
							local l = use(line)
							return `📜 {if l then l.title else ""}`
						end),
						Value = scope:Computed(function(use): string
							local l = use(line)
							return if l then l.value else ""
						end),
						KeepValue = true,
						Open = scope:Computed(function(use): boolean
							return not use(folded) and drawnRows(use) > 0
						end),
						-- owner 2026-12-16: the board has its own button; the line folds
						Action = {
							Text = Text.T(scope, "dailies.hud.board"),
							Tip = Text.T(scope, "dailies.hud.boardTip"),
							OnClick = function()
								props.Open()
							end,
						},
						Color = scope:Computed(function(use): Color3
							local l = use(line)
							if l and l.ready then
								return if use(beat) then Theme.Iron.Warning else Theme.Brass.Bright
							end
							return Theme.Brass.Bright
						end),
						OnClick = function()
							-- powroty merge: the waiting chest opens with this one click, wherever the player is
							local l = Fusion.peek(line)
							if l and l.ready then
								task.spawn(NetCall.invoke, "DailyChest")
							elseif Fusion.peek(forced) then
								-- the column folded it: it stays open in the column before the others
								HudSlots.bring("dailies")
							elseif l and (#l.rows > 0 or Fusion.peek(folded)) and not Fusion.peek(compact) then
								toggleFold()
							else
								-- nothing to fold (a phone's one line, the day's last line): the board
								props.Open()
							end
						end,
					}),
					rows :: any,
				},
			}),
			-- the rows open the window too (the header line is its own button)
			scope:New("TextButton")({
				Name = "OpenRows",
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(header))
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 1, -use(header))
				end),
				BackgroundTransparency = 1,
				Text = "",
				ZIndex = 2,
				[OnEvent("Activated")] = function()
					props.Open()
				end,
			}),
		},
	})
	return HudDrag.frame(scope, handle, {
		Name = "DailyPanel",
		AnchorPoint = Vector2.zero,
		Position = HudSlots.position(scope, slot),
		Size = scope:Computed(function(use): UDim2
			-- the column folded the panel to its line: the header only
			return UDim2.fromOffset(widthOf(use), if use(forced) then use(header) else heightOf(use))
		end),
		Visible = HudSlots.visible(scope, slot, shown, handle.corner),
		Content = body,
	})
end

return DailyPanel
