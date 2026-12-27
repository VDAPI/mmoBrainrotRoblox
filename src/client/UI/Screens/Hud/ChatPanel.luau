--!strict
-- HUD R02 czat (R01 PYTANIA P8, owner 2026-12-15 "zrób tak, jak proponujesz"; art/zespol/hud/grupa zblizenie "Czat"):
-- our own chat panel in the lower left corner of a PC, in place of Roblox's window. TextChatService stays the transport
-- and the filter: Controllers/ChatController feeds the lines it receives (TextChatService.MessageReceived, already
-- filtered by Roblox) into this module's model and sends what the player types through TextChannel:SendAsync, so
-- Roblox's filtering, flood checks, privacy settings and report flow (Esc → Report sees every line) work as in its
-- own window. Nothing here sends or receives on its own.
--   folded (default, and in combat unless pinned): one pill (last line, unread count, "Enter"); new lines float over
--     it without a background and fade after Logic/ChatChannels.FLOAT_SECONDS.
--   open (Enter, "/", a click on the pill): tabs of the channels the player is in with unread counts, the lines
--     (scrolling; transparent until the mouse is over the panel or the input has focus), the input with the channel it
--     writes to ("Grupa ›", a click or Tab steps to the next channel). Folds after ChatChannels.IDLE_FOLD seconds
--     without the mouse or focus, or when a fight starts, unless pinned.
--   a click on a player's line opens the player menu (whisper, ignore, profile; PartyController.OpenMenu).
-- One root (at most BASE_W x OPEN_H virtual px, lower where the zone is) on the bottom of zone place
-- `chatEstimate`, registered as HUD element "chat" (UI/HudSlots.bind: the player moves, scales or hides it). A touch
-- screen keeps Roblox's own window (Hud/ChatDock): the thumbstick has the lower left corner there.
-- The chat frame cosmetics were removed by the owner on 2026-12-12: a line has no frame around the name.
-- Owner 2026-12-16 after testing R02 ("in the chat many elements run into each other"): a tab's unread count stands
-- inside the tab (its width measured with it), the tabs scroll sideways inside their row instead of running under the
-- pin, the input's channel name takes at most TARGET_SHARE of the input (cut with "…"), the counts are measured.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local ChatChannels = require(ReplicatedStorage.Shared.Logic.ChatChannels)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local Notify = require(script.Parent.Parent.Parent.Notify)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent, OnChange, Out = Fusion.Children, Fusion.OnEvent, Fusion.OnChange, Fusion.Out

type Scope = Fusion.Scope<typeof(Fusion)>
type Line = ChatChannels.Line
type Kind = ChatChannels.Kind
type Tab = ChatChannels.Tab

export type Props = {
	OnPlayerMenu: ((player: Player, at: Vector2) -> ())?,
}

export type Handlers = {
	Submit: (text: string) -> (), -- a typed line (ChatController parses and sends it)
	SetTarget: (kind: Kind) -> (), -- point the input at a channel
}

local ChatPanel = {}

-- Sizes in virtual pixels (~85% of the mockup's 400 x 212 at 1920; owner §5: smaller than the mockups).
ChatPanel.BASE_W = 344
ChatPanel.OPEN_H = 200
ChatPanel.MIN_H = 120 -- the tabs, three lines and the input
local PILL_W = 304
local PILL_H = 28
local TABS_H = 24
local INPUT_H = 28
local PAD = 4
local LINE_TEXT = Theme.TextSize.Caption -- 15 virtual px: 14 px at 1080p
local SMALL_TEXT = Theme.TextSize.Tiny -- 13 virtual px: 12 px at 1080p
local PILL_TEXT = Theme.TextSize.Caption -- UI review 2: the folded line and the floating ones (12 px on a laptop)
local TICK = 0.25 -- s: the fade and fold clock (only while something floats or the panel is open)
-- Background transparency of the open panel: nearly clear until the mouse is over it or the input has focus.
local IDLE_ALPHA = 0.8
local HOT_ALPHA = 0.2
local TAB_PAD = 8 -- a tab's text padding on each side
local BADGE_GAP = 4 -- between a tab's text and its count
local TARGET_SHARE = 0.45 -- the input's channel name takes at most this share of the input

-- The width of an unread count's badge ("3", "12", "99+").
local function badgeWidth(use: Fusion.Use, n: number): number
	local text = if n > 99 then "99+" else tostring(n)
	return math.max(16, TextMeasure.width(use, text, Theme.Fonts.BodyBold, SMALL_TEXT) + 6)
end

local COLORS: { [string]: Color3 } = {
	general = Theme.Iron.Text,
	trade = Theme.Chat.Trade,
	party = Theme.Chat.Party,
	guild = Theme.Chat.Guild,
	whisper = Theme.Chat.Whisper,
	system = Theme.Brass.Bright,
}
ChatPanel.COLORS = COLORS

-- The model (module-wide: one chat per client; ChatController writes it) ------------------------------------------

local model = Fusion.scoped(Fusion)

ChatPanel.Lines = model:Value({} :: { Line })
ChatPanel.Unread = model:Value({} :: { [string]: number })
ChatPanel.Present = model:Value({} :: { [string]: boolean }) -- channel kinds the player is in
ChatPanel.ChannelKinds = model:Value({} :: { [string]: Kind }) -- TextChannel.Name -> kind
ChatPanel.Target = model:Value("general" :: Kind) -- the channel the input writes to
ChatPanel.TargetName = model:Value(nil :: string?) -- a whisper target's name
ChatPanel.Allowed = model:Value(true) -- Roblox lets this user chat (ChatService "ChatAllowed")
ChatPanel.Tab = model:Value("all" :: Tab)
ChatPanel.Open = model:Value(false)
ChatPanel.Pinned = model:Value(false)
ChatPanel.Active = model:Value(false) -- mounted and shown (a PC); ChatController routes keys only then

local handlers: Handlers? = nil
local focusBox: ((prefill: string) -> ())? = nil
local seq = 0

function ChatPanel.SetHandlers(h: Handlers)
	handlers = h
end

-- Adds or replaces (same id) a line; counts it as unread outside the shown tab.
function ChatPanel.push(line: Line)
	seq += 1
	if line.seq == nil then
		line.seq = seq
	end
	local before = Fusion.peek(ChatPanel.Lines)
	local replaced = false
	for _, old in before do
		if old.id == line.id and line.id ~= "" then
			line.seq = old.seq
			replaced = true
			break
		end
	end
	ChatPanel.Lines:set(ChatChannels.add(before, line))
	if not replaced and not line.pending then
		local open: Tab? = if Fusion.peek(ChatPanel.Open) then Fusion.peek(ChatPanel.Tab) else nil
		ChatPanel.Unread:set(ChatChannels.bump(Fusion.peek(ChatPanel.Unread), line.kind, open))
	end
end

-- Removes a line (an own line Roblox refused).
function ChatPanel.remove(id: string)
	local out = {}
	for _, line in Fusion.peek(ChatPanel.Lines) do
		if line.id ~= id then
			table.insert(out, line)
		end
	end
	ChatPanel.Lines:set(out)
end

-- A local system line (an error, a hint): gold, under "all".
function ChatPanel.system(text: string)
	seq += 1
	ChatPanel.push({
		id = `local_{seq}`,
		kind = "system",
		channel = "RBXSystem",
		speaker = nil,
		userId = nil,
		text = `<font color="#{COLORS.system:ToHex()}">{ChatChannels.escape(text)}</font>`,
		at = os.clock(),
		system = true,
	})
end

-- Opens the panel and puts the cursor into the input with `prefill` ("/" when the player pressed "/").
function ChatPanel.Focus(prefill: string?)
	ChatPanel.Open:set(true)
	if focusBox then
		focusBox(prefill or "")
	end
end

local function selectTab(tab: Tab)
	ChatPanel.Tab:set(tab)
	local counts = table.clone(Fusion.peek(ChatPanel.Unread))
	if tab == "all" then
		table.clear(counts)
	else
		counts[tab] = nil
	end
	ChatPanel.Unread:set(counts)
end

-- The view ---------------------------------------------------------------------------------------------------------

local function tabLabel(use: Fusion.Use, tab: Tab): string
	if tab == "all" then
		return Text.get(use, "chat.tab.all")
	end
	return Text.get(use, `chat.channel.{tab}`)
end

-- The name of the channel the input writes to ("Grupa", "Szept: Ewa").
local function targetLabel(use: Fusion.Use): string
	local kind = use(ChatPanel.Target)
	local name = use(ChatPanel.TargetName)
	if kind == "whisper" and name then
		return Text.get(use, "chat.input.whisperTo", { name = name })
	end
	return Text.get(use, `chat.channel.{kind}`)
end

local function TabButton(s: Scope, tab: Tab): Instance
	local label = s:Computed(function(use): string
		return tabLabel(use, tab)
	end)
	local count = s:Computed(function(use): number
		if tab == "all" then
			return 0
		end
		return use(ChatPanel.Unread)[tab] or 0
	end)
	local on = s:Computed(function(use): boolean
		return use(ChatPanel.Tab) == tab
	end)
	local textW = s:Computed(function(use): number
		return TextMeasure.width(use, use(label), Theme.Fonts.BodyBold, SMALL_TEXT)
	end)
	return s:New("TextButton")({
		Name = `Tab_{tab}`,
		LayoutOrder = table.find(ChatChannels.TABS, tab) or 0,
		Size = s:Computed(function(use): UDim2
			local n = use(count)
			local extra = if n > 0 then BADGE_GAP + badgeWidth(use, n) else 0
			return UDim2.new(0, use(textW) + 2 * TAB_PAD + extra, 1, 0)
		end),
		BackgroundColor3 = Theme.Iron.Hover,
		BackgroundTransparency = s:Computed(function(use): number
			return if use(on) then 0.4 else 1
		end),
		AutoButtonColor = false,
		Text = "",
		[OnEvent("Activated")] = function()
			selectTab(tab)
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
			s:New("TextLabel")({
				Name = "Label",
				Position = UDim2.fromOffset(TAB_PAD, 0),
				Size = s:Computed(function(use): UDim2
					return UDim2.new(0, use(textW), 1, 0)
				end),
				BackgroundTransparency = 1,
				Text = label,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = SMALL_TEXT,
				TextColor3 = s:Computed(function(use): Color3
					return if use(on) then Theme.Iron.Heading else Theme.Iron.TextMuted
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			-- the chosen tab's amber underline
			s:New("Frame")({
				Name = "Underline",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, 2),
				BorderSizePixel = 0,
				BackgroundColor3 = Theme.Accent.Top,
				Visible = on,
			}),
			-- unread count, inside the tab after its name
			s:New("TextLabel")({
				Name = "Unread",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -TAB_PAD, 0.5, 0),
				Size = s:Computed(function(use): UDim2
					return UDim2.fromOffset(badgeWidth(use, use(count)), 15)
				end),
				Visible = s:Computed(function(use): boolean
					return use(count) > 0
				end),
				BackgroundColor3 = Theme.Badge.Waiting,
				Text = s:Computed(function(use): string
					local n = use(count)
					return if n > 99 then "99+" else tostring(n)
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = SMALL_TEXT,
				TextColor3 = Theme.Badge.WaitingText,
				ZIndex = 3,
				[Children] = { s:New("UICorner")({ CornerRadius = Theme.Corner.Round }) },
			}),
		},
	})
end

-- The pin: a code-drawn push pin (head and needle), lit amber while pinned.
local function PinButton(s: Scope): Instance
	local color = s:Computed(function(use): Color3
		return if use(ChatPanel.Pinned) then Theme.Accent.Top else Theme.Iron.TextMuted
	end)
	return s:New("TextButton")({
		Name = "Pin",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -PAD, 0, 0),
		Size = UDim2.fromOffset(TABS_H, TABS_H),
		BackgroundTransparency = 1,
		Text = "",
		[OnEvent("Activated")] = function()
			ChatPanel.Pinned:set(not Fusion.peek(ChatPanel.Pinned))
		end,
		[Children] = {
			s:New("Frame")({
				Name = "Head",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 5),
				Size = UDim2.fromOffset(10, 10),
				BackgroundColor3 = color,
				BorderSizePixel = 0,
				[Children] = { s:New("UICorner")({ CornerRadius = Theme.Corner.Round }) },
			}),
			s:New("Frame")({
				Name = "Needle",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 14),
				Size = UDim2.fromOffset(2, 7),
				BackgroundColor3 = color,
				BorderSizePixel = 0,
			}),
		},
	})
end

local function LineLabel(s: Scope, line: Line, props: Props): Instance
	local player = if line.userId then Players:GetPlayerByUserId(line.userId) else nil
	local clickable = player ~= nil and player ~= Players.LocalPlayer and props.OnPlayerMenu ~= nil
	return s:New("TextButton")({
		Name = "Line",
		LayoutOrder = line.seq or 0,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		AutoButtonColor = false,
		Active = clickable,
		RichText = true,
		TextWrapped = true,
		Text = line.text,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = LINE_TEXT,
		TextColor3 = Theme.Iron.Text,
		TextTransparency = if line.pending then 0.45 else 0,
		TextStrokeTransparency = 0.6,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Top,
		[OnEvent("Activated")] = function()
			local open = props.OnPlayerMenu
			if clickable and open and player and player.Parent == Players then
				open(player, UserInputService:GetMouseLocation())
			end
		end,
	})
end

-- The newest line as plain text for the folded pill ("[Grupa] Mira: już biegnę").
local function lastPlain(lines: { Line }): (string, Color3)
	local line = lines[#lines]
	if not line then
		return "", Theme.Iron.Text
	end
	return ChatChannels.plain(line.text), COLORS[line.kind] or Theme.Iron.Text
end

function ChatPanel.new(scope: Scope, props: Props): Instance
	local hovered = scope:Value(false)
	local focused = scope:Value(false)
	local typed = scope:Value("")
	local now = scope:Value(os.clock())
	local stickToBottom = true
	local box: TextBox? = nil
	local scroller: ScrollingFrame? = nil

	local shown = scope:Computed(function(use): boolean
		return use(Device.Touch) ~= true
	end)
	ChatPanel.Active:set(Fusion.peek(shown))
	scope:Observer(shown):onChange(function()
		ChatPanel.Active:set(Fusion.peek(shown))
	end)
	table.insert(scope, function()
		ChatPanel.Active:set(false)
		focusBox = nil
	end)

	local open = ChatPanel.Open
	local hot = scope:Computed(function(use): boolean
		return use(hovered) or use(focused)
	end)
	local tabs = scope:Computed(function(use): { Tab }
		return ChatChannels.tabs(use(ChatPanel.Present))
	end)
	-- a tab whose channel is gone (left the party) falls back to "all"
	scope:Observer(tabs):onChange(function()
		if not table.find(Fusion.peek(tabs), Fusion.peek(ChatPanel.Tab)) then
			selectTab("all")
		end
	end)
	local shownLines = scope:Computed(function(use): { Line }
		return ChatChannels.visible(use(ChatPanel.Lines), use(ChatPanel.Tab), nil, use(ChatPanel.ChannelKinds))
	end)
	local unreadTotal = scope:Computed(function(use): number
		local total = 0
		for _, n in use(ChatPanel.Unread) do
			total += n
		end
		return total
	end)
	-- floating lines over the folded pill: the newest FLOAT_LINES younger than FLOAT_SECONDS (the pill shows the last)
	local floating = scope:Computed(function(use): { Line }
		if use(open) then
			return {}
		end
		local t = use(now)
		local all = use(ChatPanel.Lines)
		local out = {}
		for i = #all - 1, 1, -1 do
			local line = all[i]
			if t - line.at >= ChatChannels.FLOAT_SECONDS or #out >= ChatChannels.FLOAT_LINES then
				break
			end
			table.insert(out, 1, line)
		end
		return out
	end)

	focusBox = function(prefill: string)
		local b = box
		if not b or not Fusion.peek(shown) then
			return
		end
		if Fusion.peek(ChatPanel.Allowed) == false then
			return
		end
		b:CaptureFocus()
		task.defer(function()
			b.Text = prefill
			b.CursorPosition = #prefill + 1
		end)
	end

	local function submit()
		local text = Fusion.peek(typed)
		typed:set("")
		local h = handlers
		if h and text ~= "" then
			h.Submit(text)
		end
	end

	-- the fold clock: idle open panel folds, a fight folds it, floating lines fade
	local idleSince = os.clock()
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt: number)
			acc += dt
			if acc < TICK then
				return
			end
			acc = 0
			local t = os.clock()
			if Fusion.peek(open) then
				if Fusion.peek(hot) or Fusion.peek(ChatPanel.Pinned) then
					idleSince = t
				elseif t - idleSince >= ChatChannels.IDLE_FOLD or Notify.InCombat() then
					open:set(false)
				end
			else
				idleSince = t
				local lines = Fusion.peek(ChatPanel.Lines)
				local newest = lines[#lines]
				if newest and t - newest.at < ChatChannels.FLOAT_SECONDS + TICK then
					now:set(t)
				end
			end
		end)
	)
	-- folding never leaves the cursor in a hidden input
	scope:Observer(open):onChange(function()
		if not Fusion.peek(open) and box and box:IsFocused() then
			box:ReleaseFocus(false)
		end
		if Fusion.peek(open) then
			selectTab(Fusion.peek(ChatPanel.Tab) :: any)
			stickToBottom = true
		end
	end)

	local function scrollToBottom()
		local sc = scroller
		if sc and stickToBottom then
			task.defer(function()
				sc.CanvasPosition = Vector2.new(0, math.max(0, sc.AbsoluteCanvasSize.Y - sc.AbsoluteWindowSize.Y))
			end)
		end
	end
	scope:Observer(shownLines):onChange(scrollToBottom)

	local pill = scope:New("TextButton")({
		Name = "Pill",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.fromOffset(PILL_W, PILL_H),
		Visible = scope:Computed(function(use): boolean
			return not use(open)
		end),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(hovered) then HOT_ALPHA else Theme.HudAlpha
		end),
		AutoButtonColor = false,
		Text = "",
		[OnEvent("Activated")] = function()
			ChatPanel.Focus("")
		end,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Iron.Rule,
			}),
			ArtIcon(
				scope,
				{
					Name = "Icon",
					Key = UiArt.hudIcon("chat"),
					Glyph = "≡",
					GlyphColor = Theme.Iron.TextMuted,
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.new(0, 6, 0.5, 0),
					Size = UDim2.fromOffset(18, 18),
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = PILL_TEXT },
				} :: any
			),
			scope:New("TextLabel")({
				Name = "Last",
				Position = UDim2.fromOffset(30, 0),
				Size = scope:Computed(function(use): UDim2
					local right = 0
					local n = use(unreadTotal)
					if n > 0 then
						right += badgeWidth(use, n) + 4
					end
					right += TextMeasure.width(use, Text.get(use, "chat.pill.key"), Theme.Fonts.BodyBold, PILL_TEXT)
					return UDim2.new(1, -(30 + right + 8), 1, 0)
				end),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local lines = use(ChatPanel.Lines)
					local text = lastPlain(lines)
					if text == "" then
						return Text.get(use, "chat.pill.empty")
					end
					return text
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = PILL_TEXT,
				TextColor3 = scope:Computed(function(use): Color3
					local _, color = lastPlain(use(ChatPanel.Lines))
					return color
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("TextLabel")({
				Name = "Unread",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = scope:Computed(function(use): UDim2
					local key = TextMeasure.width(use, Text.get(use, "chat.pill.key"), Theme.Fonts.BodyBold, PILL_TEXT)
					return UDim2.new(1, -(key + 10), 0.5, 0)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(badgeWidth(use, use(unreadTotal)), 16)
				end),
				Visible = scope:Computed(function(use): boolean
					return use(unreadTotal) > 0
				end),
				BackgroundColor3 = Theme.Badge.Waiting,
				Text = scope:Computed(function(use): string
					local n = use(unreadTotal)
					return if n > 99 then "99+" else tostring(n)
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = PILL_TEXT,
				TextColor3 = Theme.Badge.WaitingText,
				[Children] = { scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }) },
			}),
			scope:New("TextLabel")({
				Name = "Key",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -6, 0.5, 0),
				Size = scope:Computed(function(use): UDim2
					local w = TextMeasure.width(use, Text.get(use, "chat.pill.key"), Theme.Fonts.BodyBold, PILL_TEXT)
					return UDim2.fromOffset(w, 18)
				end),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "chat.pill.key"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = PILL_TEXT,
				TextColor3 = Theme.Iron.Text,
				TextTransparency = 0.2,
			}),
		},
	})

	local float = scope:New("Frame")({
		Name = "Float",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.new(0, 2, 1, -(PILL_H + PAD)),
		Size = UDim2.new(0, PILL_W, 1, -(PILL_H + PAD)),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return not use(open)
		end),
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Bottom,
				Padding = UDim.new(0, 1),
			}),
			scope:ForValues(floating, function(_use, s: Scope, line: Line): Instance
				return s:New("TextLabel")({
					Name = "Float",
					LayoutOrder = line.seq or 0,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					RichText = true,
					TextWrapped = true,
					Text = line.text,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = PILL_TEXT,
					TextColor3 = Theme.Iron.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTransparency = s:Computed(function(u): number
						return 1 - ChatChannels.floatAlpha(u(now) - line.at)
					end),
					TextStrokeTransparency = s:Computed(function(u): number
						return 1 - 0.5 * ChatChannels.floatAlpha(u(now) - line.at)
					end),
				})
			end) :: any,
		},
	})

	local tabRow = scope:New("Frame")({
		Name = "Tabs",
		Position = UDim2.fromOffset(PAD, PAD),
		Size = UDim2.new(1, -2 * PAD, 0, TABS_H),
		BackgroundTransparency = 1,
		[Children] = {
			-- the tabs scroll sideways in their room (six Polish names pass ~300 px), never under the pin
			scope:New("ScrollingFrame")({
				Name = "List",
				Size = UDim2.new(1, -(TABS_H + PAD), 1, 0),
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ClipsDescendants = true,
				ScrollingDirection = Enum.ScrollingDirection.X,
				ScrollBarThickness = 0,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.X,
				ElasticBehavior = Enum.ElasticBehavior.Never,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 2),
					}),
					scope:ForValues(tabs, function(_use, s: Scope, tab: any): Instance
						return TabButton(s, tab :: Tab)
					end) :: any,
				},
			}),
			PinButton(scope),
			scope:New("Frame")({
				Name = "Rule",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, 1),
				BorderSizePixel = 0,
				BackgroundColor3 = Theme.Iron.Rule,
				BackgroundTransparency = 0.4,
			}),
		},
	})

	local lines = scope:New("ScrollingFrame")({
		Name = "Lines",
		Position = UDim2.fromOffset(PAD, PAD + TABS_H + 2),
		Size = UDim2.new(1, -2 * PAD, 1, -(2 * PAD + TABS_H + 2 + INPUT_H + PAD)),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 4,
		ScrollBarImageColor3 = Theme.Iron.Border,
		ScrollBarImageTransparency = scope:Computed(function(use): number
			return if use(hot) then 0.2 else 1
		end),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		[OnChange("CanvasPosition")] = function(position: Vector2)
			local sc = scroller
			if sc then
				stickToBottom = position.Y >= sc.AbsoluteCanvasSize.Y - sc.AbsoluteWindowSize.Y - 4
			end
		end,
		[Children] = {
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, 4),
				PaddingRight = UDim.new(0, 8),
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Bottom,
				Padding = UDim.new(0, 1),
			}),
			scope:ForValues(shownLines, function(_use, s: Scope, line: Line): Instance
				return LineLabel(s, line, props)
			end) :: any,
		},
	}) :: ScrollingFrame
	scroller = lines
	table.insert(
		scope,
		lines:GetPropertyChangedSignal("AbsoluteCanvasSize"):Connect(function()
			scrollToBottom()
		end)
	)

	local targetText = scope:Computed(function(use): string
		return `{targetLabel(use)} ›`
	end)
	-- the channel name's width: measured, at most TARGET_SHARE of the input (a long whisper name is cut)
	local rootW = scope:Value(ChatPanel.BASE_W)
	local targetW = scope:Computed(function(use): number
		local want = TextMeasure.width(use, use(targetText), Theme.Fonts.BodyBold, SMALL_TEXT) + 6
		local room = (use(rootW) - 2 * PAD - 12) * TARGET_SHARE
		return math.min(want, math.max(40, room))
	end)
	local textBox = scope:New("TextBox")({
		Name = "Box",
		Position = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(targetW) + 4, 0)
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, -(use(targetW) + 4), 1, 0)
		end),
		BackgroundTransparency = 1,
		ClearTextOnFocus = false,
		TextEditable = ChatPanel.Allowed,
		Text = typed,
		PlaceholderText = scope:Computed(function(use): string
			return Text.get(use, if use(ChatPanel.Allowed) then "chat.input.placeholder" else "chat.input.disabled")
		end),
		PlaceholderColor3 = Theme.Iron.TextMuted,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = LINE_TEXT,
		TextColor3 = Theme.Iron.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.None,
		ClipsDescendants = true,
		[Out("Text")] = typed,
		[OnChange("Text")] = function(text: string)
			-- a Tab the box took steps the channel instead (ChatController); Roblox's limit is enforced on input
			local cleaned = string.gsub(text, "[\t\r\n]", "")
			local clipped = cleaned
			local length = utf8.len(cleaned)
			if length and length > ChatChannels.MAX_TEXT then
				local cut = utf8.offset(cleaned, ChatChannels.MAX_TEXT + 1)
				clipped = string.sub(cleaned, 1, (cut or #cleaned + 1) - 1)
			end
			if clipped ~= text then
				typed:set(clipped)
			end
		end,
		[OnEvent("Focused")] = function()
			focused:set(true)
			open:set(true)
		end,
		[OnEvent("FocusLost")] = function(enterPressed: boolean)
			focused:set(false)
			if enterPressed then
				submit()
			end
		end,
	}) :: TextBox
	box = textBox

	local input = scope:New("Frame")({
		Name = "Input",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.new(0, PAD, 1, -PAD),
		Size = UDim2.new(1, -2 * PAD, 0, INPUT_H),
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(hot) then 0.25 else 0.7
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = scope:Computed(function(use): Color3
					return if use(focused) then Theme.Iron.Border else Theme.Iron.Rule
				end),
			}),
			scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 6) }),
			-- the channel the input writes to; a click steps to the next one
			scope:New("TextButton")({
				Name = "Target",
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(targetW), 1, 0)
				end),
				BackgroundTransparency = 1,
				Text = targetText,
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = SMALL_TEXT,
				TextColor3 = scope:Computed(function(use): Color3
					return COLORS[use(ChatPanel.Target)] or Theme.Iron.Text
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				[OnEvent("Activated")] = function()
					local h = handlers
					if h then
						h.SetTarget(
							ChatChannels.cycle(Fusion.peek(ChatPanel.Target) :: any, Fusion.peek(ChatPanel.Present))
						)
					end
				end,
			}),
			textBox,
		},
	})

	local panel = scope:New("Frame")({
		Name = "Open",
		Size = UDim2.fromScale(1, 1),
		Visible = open,
		Active = true, -- a click on the open panel never reaches the world (targeting)
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(hot) then HOT_ALPHA else IDLE_ALPHA
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Iron.Rule,
				Transparency = scope:Computed(function(use): number
					return if use(hot) then 0 else 0.7
				end),
			}),
			tabRow,
			lines,
			input,
		},
	})

	local root = scope:New("Frame")({
		Name = "ChatPanel",
		[OnChange("Size")] = function(size: UDim2)
			rootW:set(size.X.Offset)
		end,
		AnchorPoint = Vector2.new(0, 1),
		Position = HudSlots.point(scope, "chatEstimate", 0, 1),
		-- as tall as the zone lets it (under the bark slot with a full party), never over BASE_W x OPEN_H
		Size = scope:Computed(function(use): UDim2
			local rect: any = (use(HudSlots.Zones) :: any).chatEstimate
			if not rect then
				return UDim2.fromOffset(ChatPanel.BASE_W, ChatPanel.OPEN_H)
			end
			local w = math.clamp(rect.right - rect.left, PILL_W, ChatPanel.BASE_W)
			local h = math.clamp(rect.bottom - rect.top, ChatPanel.MIN_H, ChatPanel.OPEN_H)
			return UDim2.fromOffset(w, h)
		end),
		BackgroundTransparency = 1,
		Visible = shown,
		[Children] = { float, pill, panel },
	})
	HudSlots.bind(scope, "chat", root :: GuiObject)
	return root
end

return ChatPanel
