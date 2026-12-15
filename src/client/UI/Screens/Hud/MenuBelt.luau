--!strict
-- The HUD's menu belt (cut out of Hud/init, HUD R02 uklad, no change of look): the bar's model (Logic/HudBar: the
-- pinned views, the room, the "⋯" dropdown), the menu over the minimap (its buttons, the minimap, the guide bar and the
-- waiting row), the second row, a phone's drawer and its button. One Folder, so its parts keep their places in the
-- HUD's layer (UI/HudSlots, Logic/PhoneHud) as before.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Device = require(script.Parent.Parent.Parent.Device)
local HudEditor = require(script.Parent.Parent.HudEditor) -- HUD R02
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudBar = require(ReplicatedStorage.Shared.Logic.HudBar)
local HudMenu = require(ReplicatedStorage.Shared.Logic.HudMenu)
local IconButton = require(script.Parent.Parent.Parent.Components.IconButton)
local Keybinds = require(script.Parent.Parent.Parent.Keybinds)
local LoginButton = require(script.Parent.LoginButton)
local LongPress = require(script.Parent.Parent.Parent.LongPress)
local LoginReward = require(ReplicatedStorage.Shared.Logic.LoginReward)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Minimap = require(script.Parent.Minimap)
local Net = require(ReplicatedStorage.Shared.Net)
local NavBar = require(script.Parent.NavBar)
local SeasonButton = require(script.Parent.SeasonButton) -- S152b
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local WaitingRow = require(script.Parent.WaitingRow)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type MenuEntry = {
	id: string, -- window id
	icon: string,
	hotkey: string?, -- label shown on the button
	tooltipKey: string,
	badge: ((scope: Scope) -> Fusion.UsedAs<boolean>)?, -- S59: "!" on the button (skills window)
	visible: ((use: Fusion.Use) -> boolean)?, -- S97: the button shows only while this is true (nil: always)
	art: string?, -- owner 2026-12-07: the picture (Logic/UiArt key; nil: UiArt.menu(id))
	open: (() -> ())?, -- owner 2026-12-07: what a click does (nil: opens the window `id`)
}

-- What of Hud's props the belt reads (Hud.Props holds them all).
export type Props = {
	Menu: { MenuEntry },
	OpenWindow: (id: string) -> (),
	ShowWindow: (id: string) -> (),
	StopGuide: () -> (),
	IsOpen: (id: string) -> Fusion.Value<boolean>,
	LoginStatus: Fusion.UsedAs<LoginReward.Status?>,
	LoginBadge: Fusion.UsedAs<boolean>,
	OpenLogin: () -> (),
}

-- Owner 2026-12-07 (Logic/HudBar): the bar's model, one per HUD. `pinned` is the account's bar (the click shows at once
-- and holds until the save comes back), `layout` what stands on the bar now (the pinned views the room holds, in
-- order), what the "⋯" dropdown lists and whether the "⋯" shows; the room is the bar's on PC and a tablet
-- (Logic/HudZones.menuSpace: never into the target band, the boss bar or the minimap) and the drawer's cells on a phone.
-- Owner 2026-12-09: `onBar2` is the second row's (under the first, left of the minimap; Logic/HudBar.rows).
type BarLayout = { onBar: { [string]: number }, onBar2: { [string]: number }, rows: { string }, more: boolean }
type BarModel = {
	entries: { [string]: MenuEntry },
	pinned: Fusion.Computed<{ string }>,
	layout: Fusion.Computed<BarLayout>,
	badges: { [string]: Fusion.UsedAs<boolean> },
	open: Fusion.Value<boolean>,
	toggle: (id: string) -> (),
	activate: (entry: MenuEntry) -> (),
}

local function barModel(scope: Scope, props: Props): BarModel
	local entries: { [string]: MenuEntry } = {}
	local badges: { [string]: Fusion.UsedAs<boolean> } = {}
	for _, entry in props.Menu do
		entries[entry.id] = entry
		if entry.badge then
			badges[entry.id] = entry.badge(scope)
		end
	end
	local saved = State.Value({ "account", "settings", "hudBar" })
	local live = scope:Value(nil :: { string }?)
	scope:Observer(saved):onChange(function()
		local now = Fusion.peek(live)
		if now and HudBar.same(now, Fusion.peek(saved)) then
			live:set(nil)
		end
	end)
	local pinned = scope:Computed(function(use): { string }
		local now = use(live)
		return HudBar.pinned(if now then now else use(saved))
	end)
	local function shown(use: Fusion.Use, id: string): boolean
		local entry = entries[id]
		if not entry then
			return false
		end
		local visible = entry.visible
		return visible == nil or visible(use)
	end
	local layout = scope:Computed(function(use): BarLayout
		local pins = use(pinned)
		local shownPins: { string } = {}
		for _, id in pins do
			if shown(use, id) then
				table.insert(shownPins, id)
			end
		end
		local others = 0
		for _, entry in props.Menu do
			if not table.find(pins, entry.id) and shown(use, entry.id) then
				others += 1
			end
		end
		local size: Vector2 = use(Scale.HudSize)
		local phone = use(PhoneLayout.Compact)
		-- HUD R02: a tablet keeps its wider target band
		local touch = use(Device.Touch) == true
		local width = if phone
			then HudBar.width(HudBar.PHONE_SLOTS, Theme.Size.IconButton, Theme.Padding.Small)
			else HudZones.menuSpace(size.X, touch)
		-- a phone's drawer has one grid (no second row)
		local width2 = if phone then 0 else HudZones.menuSpace2(size.X, touch)
		local visible, second, overflow, more =
			HudBar.rows(shownPins, width, width2, Theme.Size.IconButton, Theme.Padding.Small, others)
		local onBar: { [string]: number } = {}
		for i, id in visible do
			onBar[id] = i
		end
		local onBar2: { [string]: number } = {}
		for i, id in second do
			onBar2[id] = i
		end
		local rows = HudBar.dropdown(overflow, pins, function(id: string): boolean
			return shown(use, id)
		end)
		return { onBar = onBar, onBar2 = onBar2, rows = rows, more = more }
	end)
	local open = scope:Value(false)
	scope:Observer(layout):onChange(function()
		if not Fusion.peek(layout).more then
			open:set(false)
		end
	end)
	local function toggle(id: string)
		local nextBar = HudBar.toggle(Fusion.peek(pinned), id)
		live:set(nextBar)
		Net.Send("SetSetting", "hudBar", nextBar)
	end
	local function activate(entry: MenuEntry)
		open:set(false)
		local custom = entry.open
		if custom then
			custom()
		else
			props.OpenWindow(entry.id)
		end
	end
	return {
		entries = entries,
		pinned = pinned,
		layout = layout,
		badges = badges,
		open = open,
		toggle = toggle,
		activate = activate,
	}
end

-- The "!" of the dropdown's rows (the "⋯" shows it while any row has one).
local function dropdownBadge(scope: Scope, model: BarModel): Fusion.Computed<boolean>
	return scope:Computed(function(use): boolean
		for _, id in use(model.layout).rows do
			local badge = model.badges[id]
			if badge and use(badge) == true then
				return true
			end
		end
		return false
	end)
end

-- The menu's buttons (one set in the menu over the minimap, W29: another in the phone drawer; `after` runs after a
-- click: the drawer closes). Owner 2026-12-07: every view of Logic/HudBar, shown while it stands on the bar, in the
-- bar's order, then the "⋯"; a right click or a held touch pins or unpins.
local function menuButtons(
	scope: Scope,
	props: Props,
	model: BarModel,
	after: (() -> ())?,
	second: boolean?
): { Instance }
	-- the first row's buttons (and the "⋯"), or with `second` the second row's (owner 2026-12-09)
	local function placeOf(layout: BarLayout): { [string]: number }
		return if second then layout.onBar2 else layout.onBar
	end
	local buttons = {}
	for _, entry in props.Menu do
		local action = HudMenu.KEYS[entry.id]
		table.insert(
			buttons,
			IconButton(scope, {
				Name = entry.id,
				LayoutOrder = scope:Computed(function(use): number
					return placeOf(use(model.layout))[entry.id] or 0
				end),
				Icon = entry.icon,
				ArtKey = entry.art or UiArt.menu(entry.id), -- S119
				Hotkey = if action then Keybinds.Label(scope, action) else nil,
				Tooltip = Text.T(scope, entry.tooltipKey),
				-- FIX 2026-10-14: B's button stays lit for the backpack window itself (window id "character").
				Active = if entry.id == "inventory"
					then scope:Computed(function(use): boolean
						return use(props.IsOpen("inventory")) or use(props.IsOpen("character"))
					end) -- owner 2026-12-09: the gear ("menu") opens the settings window

					elseif entry.id == "menu" then props.IsOpen("settings")
					else props.IsOpen(entry.id),
				Badge = model.badges[entry.id],
				Visible = scope:Computed(function(use): boolean
					return placeOf(use(model.layout))[entry.id] ~= nil
				end),
				OnSecondary = function()
					model.toggle(entry.id)
				end,
				SecondaryHold = HudBar.HOLD,
				OnClick = function()
					model.activate(entry)
					if after then
						after()
					end
				end,
			})
		)
	end
	if second then
		return buttons
	end
	table.insert(
		buttons,
		IconButton(scope, {
			Name = "More",
			LayoutOrder = #HudBar.VIEWS + 1,
			Icon = "⋯",
			Tooltip = Text.T(scope, "hud.bar.more"),
			Active = model.open,
			Badge = dropdownBadge(scope, model),
			Visible = scope:Computed(function(use): boolean
				return use(model.layout).more
			end),
			OnClick = function()
				local wasOpen = Fusion.peek(model.open)
				if after then
					after()
				end
				model.open:set(not wasOpen)
			end,
		})
	)
	return buttons
end

-- Owner 2026-12-07: the "⋯" dropdown: the pinned views without room on the bar, then the unpinned ones (icon, name,
-- key, "!"); a click opens the view, a right click or a held touch pins or unpins it. Under the bar's right end on PC
-- and a tablet, left of the drawer's button on a phone; it scrolls where the screen is short.
local DROPDOWN = table.freeze({ w = 270, row = 40, pad = 6, hint = 26 })
-- HUD R02 (R02-PLAN §5): the "HUD layout" entry (UI/Screens/HudEditor), the dropdown's last row and a drawer cell
local LAYOUT_ORDER = 1000
local LAYOUT_GLYPH = "▦"

local function openLayout()
	HudEditor.open()
end

-- The dropdown's "HUD layout" row: icon and name like the views' rows, a click opens the layout mode.
local function layoutRow(scope: Scope, model: BarModel): Instance
	local hovered = scope:Value(false)
	return scope:New("TextButton")({
		Name = "HudLayout",
		AutoButtonColor = false,
		Text = "",
		Size = UDim2.new(1, 0, 0, DROPDOWN.row),
		LayoutOrder = LAYOUT_ORDER,
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(hovered) then 0 else 1
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			model.open:set(false)
			openLayout()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			ArtIcon(scope, {
				Key = UiArt.hudIcon("settings"),
				Glyph = LAYOUT_GLYPH,
				GlyphColor = Theme.Iron.Heading,
				ImageScale = 0.8,
				Position = UDim2.fromOffset(4, 4),
				Size = UDim2.fromOffset(DROPDOWN.row - 8, DROPDOWN.row - 8),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
			}),
			scope:New("TextLabel")({
				Name = "Label",
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(DROPDOWN.row + 2, 0),
				Size = UDim2.new(1, -DROPDOWN.row - 8, 1, 0),
				Text = Text.T(scope, "menu.hudLayout"),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

local function dropdownRow(scope: Scope, model: BarModel, entry: MenuEntry): Instance
	local action = HudMenu.KEYS[entry.id]
	local hovered = scope:Value(false)
	local pinnedNow = scope:Computed(function(use): boolean
		return table.find(use(model.pinned), entry.id) ~= nil
	end)
	local swallow: (() -> boolean)? = nil
	local row = scope:New("TextButton")({
		Name = entry.id,
		AutoButtonColor = false,
		Text = "",
		Size = UDim2.new(1, 0, 0, DROPDOWN.row),
		BackgroundColor3 = Theme.Iron.Raised,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(hovered) then 0 else 1
		end),
		LayoutOrder = scope:Computed(function(use): number
			return table.find(use(model.layout).rows, entry.id) or 0
		end),
		Visible = scope:Computed(function(use): boolean
			return table.find(use(model.layout).rows, entry.id) ~= nil
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			if swallow and swallow() then
				return
			end
			model.activate(entry)
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			ArtIcon(scope, {
				Key = entry.art or UiArt.menu(entry.id),
				Glyph = entry.icon,
				GlyphColor = Theme.Iron.Heading,
				ImageScale = 0.8,
				Position = UDim2.fromOffset(4, 4),
				Size = UDim2.fromOffset(DROPDOWN.row - 8, DROPDOWN.row - 8),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
			}),
			scope:New("TextLabel")({
				Name = "Label",
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(DROPDOWN.row + 2, 0),
				Size = UDim2.new(1, -DROPDOWN.row - 70, 1, 0),
				Text = Text.T(scope, entry.tooltipKey),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(pinnedNow) then Theme.Brass.Bright else Theme.Iron.Text
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("TextLabel")({
				Name = "Key",
				BackgroundTransparency = 1,
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -30, 0, 0),
				Size = UDim2.fromOffset(36, DROPDOWN.row),
				Text = if action then Keybinds.Label(scope, action) else "",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			scope:New("TextLabel")({
				Name = "Badge",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -6, 0.5, 0),
				Size = UDim2.fromOffset(18, 18),
				BackgroundColor3 = Theme.Iron.Danger,
				Text = "!",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.DangerText,
				Visible = model.badges[entry.id] or false,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			}),
		},
	}) :: TextButton
	swallow = LongPress.bind(scope, row, HudBar.HOLD, function()
		model.toggle(entry.id)
	end)
	return row
end

local function dropdown(scope: Scope, props: Props, model: BarModel, covered: Fusion.UsedAs<boolean>): Instance
	local rows: { Instance } = {}
	for _, entry in props.Menu do
		table.insert(rows, dropdownRow(scope, model, entry))
	end
	local compact = PhoneLayout.Compact
	-- PC and a tablet: under the bar's right end; a phone: left of the drawer's button, top-aligned with it
	local top = scope:Computed(function(use): number
		if use(compact) then
			return use(PhoneLayout.Places).menuToggle.y
		end
		return HudStack.MARGIN + Theme.Size.IconButton + Theme.Padding.Small
	end)
	local barRight = HudSlots.point(scope, "menuBar", 1, 0)
	local position = scope:Computed(function(use): UDim2
		if use(compact) then
			local place = use(PhoneLayout.Places).menuToggle
			local xs, xo, ys, yo = PhoneHud.udim(place)
			return UDim2.new(xs, xo - place.w - Theme.Padding.Small, ys, yo)
		end
		local at: UDim2 = use(barRight)
		return UDim2.fromOffset(at.X.Offset, use(top))
	end)
	local height = scope:Computed(function(use): number
		local size: Vector2 = use(Scale.HudSize)
		local want = DROPDOWN.hint + (#use(model.layout).rows + 1) * DROPDOWN.row + 2 * DROPDOWN.pad
		return math.max(DROPDOWN.row * 2, math.min(want, size.Y - use(top) - HudStack.MARGIN))
	end)
	return scope:New("Frame")({
		Name = "BarDropdown",
		AnchorPoint = Vector2.new(1, 0),
		Position = position,
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(DROPDOWN.w, use(height))
		end),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		ZIndex = 6,
		Visible = scope:Computed(function(use): boolean
			return use(model.open) and use(model.layout).more and (use(compact) or use(covered) ~= true)
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
			scope:New("TextLabel")({
				Name = "Hint",
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(DROPDOWN.pad + 4, DROPDOWN.pad),
				Size = UDim2.new(1, -2 * DROPDOWN.pad - 8, 0, DROPDOWN.hint - 4),
				Text = Text.T(scope, "hud.bar.hint"),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("ScrollingFrame")({
				Name = "Rows",
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				Position = UDim2.fromOffset(DROPDOWN.pad, DROPDOWN.pad + DROPDOWN.hint),
				Size = UDim2.new(1, -2 * DROPDOWN.pad, 1, -2 * DROPDOWN.pad - DROPDOWN.hint),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				ScrollingDirection = Enum.ScrollingDirection.Y,
				ScrollBarThickness = 4,
				ScrollBarImageColor3 = Theme.Brass.Line,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
					rows :: any,
					layoutRow(scope, model),
				},
			}),
		},
	})
end

-- Owner 2026-12-09: the bar's second row, under the first and left of the minimap (Logic/HudZones.menuSpace2), on PC
-- and a tablet; like the first it steps out of sight under an open window.
local function secondRow(scope: Scope, props: Props, model: BarModel): Instance
	local minimapAt = HudSlots.point(scope, "minimap", 0, 0)
	local row2 = scope:New("Frame")({
		Name = "Row2",
		AnchorPoint = Vector2.new(1, 0),
		Position = scope:Computed(function(use): UDim2
			local at: UDim2 = use(minimapAt)
			return UDim2.fromOffset(at.X.Offset - Theme.Padding.Small, at.Y.Offset)
		end),
		Size = UDim2.fromOffset(0, Theme.Size.IconButton),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			menuButtons(scope, props, model, nil, true) :: any,
		},
	}) :: Frame
	local covered = HudCover.covered(scope, row2)
	local function refresh()
		row2.Visible = not Fusion.peek(PhoneLayout.Compact) and not Fusion.peek(covered)
	end
	scope:Observer(covered):onBind(refresh)
	scope:Observer(PhoneLayout.Compact):onBind(refresh)
	return row2
end

local function menu(scope: Scope, props: Props, model: BarModel): (Instance, Instance, Instance)
	local buttons = menuButtons(scope, props, model)
	-- UI plan phase 2: the buttons step out of sight under an open window (UI/HudCover); their frame keeps its height,
	-- so the minimap under it never moves
	local row = scope:New("Frame")({
		Name = "Row",
		Size = UDim2.fromOffset(0, Theme.Size.IconButton),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			buttons :: any,
		},
	}) :: Frame
	local covered = HudCover.covered(scope, row)
	scope:Observer(covered):onBind(function()
		row.Visible = not Fusion.peek(covered)
		-- owner 2026-12-07: a window over the bar closes its "⋯" dropdown (a phone's drawer keeps it)
		if Fusion.peek(covered) and not Fusion.peek(PhoneLayout.Compact) then
			model.open:set(false)
		end
	end)
	local root = scope:New("Frame")({
		Name = "Menu",
		AnchorPoint = Vector2.new(1, 0),
		-- W29: on a phone in landscape only the scaled minimap and the guide bar (the buttons are in the drawer)
		Position = PhoneLayout.Position(scope, "minimap", HudSlots.point(scope, "menuBar", 1, 0)),
		Size = UDim2.fromOffset(0, 0),
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			-- owner 2026-10-20: one long row of 14 reached the middle of the screen and covered the target's / boss's
			-- health bar, so two rows; UI plan phase 1: six buttons (Logic/HudMenu.BAR) in one row right-aligned over the
			-- minimap (Logic/HudStack.RIGHT_TOP counts one row)
			scope:New("Frame")({
				Name = "Buttons",
				LayoutOrder = 1,
				Visible = PhoneLayout.Pick(scope, false, true),
				Size = UDim2.fromOffset(0, Theme.Size.IconButton),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Right,
					}),
					row,
				},
			}),
			Minimap(scope, { ShowWindow = props.ShowWindow }),
			NavBar(scope, { ShowWindow = props.ShowWindow, StopGuide = props.StopGuide }),
			-- UI plan phase 2: "something waits" under the minimap (and the guide bar)
			WaitingRow(scope, {
				LayoutOrder = 4,
				LoginStatus = props.LoginStatus,
				LoginBadge = props.LoginBadge,
				OpenLogin = props.OpenLogin,
				OpenWindow = props.OpenWindow,
				ShowWindow = props.ShowWindow,
				Covered = covered,
			}),
		},
	}) :: Frame
	-- Studio check 2026-10-31: the PC column starts under the menu's real bottom edge (UI/HudSlots.MenuBottom)
	HudSlots.SetMenu(scope, root)
	return root, dropdown(scope, props, model, covered), secondRow(scope, props, model)
end

-- W29: the menu on a phone in landscape: a button left of the minimap opens the menu's buttons (and the login reward
-- and the season pass, which have no room on the HUD there) as a drawer under it. UI plan phase 1: the same six
-- buttons as the PC bar (the other windows are tiles behind its ≡), the login reward and the season pass only while a
-- reward waits; the drawer's button shows "!" while any of its buttons does.
local DRAWER_PER_ROW = 3
local DRAWER_EXTRA = 100 -- LayoutOrder of the reward buttons: after the bar's

local function drawer(scope: Scope, props: Props, model: BarModel): { Instance }
	local open = scope:Value(false)
	local compact = PhoneLayout.Compact
	scope:Observer(compact):onChange(function()
		if not Fusion.peek(compact) then
			open:set(false)
		end
	end)
	local function close()
		open:set(false)
	end
	local cells: { Instance } = menuButtons(scope, props, model, close)
	local login: any = LoginButton(scope, {
		Status = props.LoginStatus,
		Badge = props.LoginBadge,
		Open = function()
			close()
			props.OpenLogin()
		end,
		Position = UDim2.new(),
	})
	login.LayoutOrder = DRAWER_EXTRA
	table.insert(cells, login)
	local season: any = SeasonButton(scope, {
		Open = function()
			close()
			props.OpenWindow("season")
		end,
		Position = UDim2.new(),
	})
	season.LayoutOrder = DRAWER_EXTRA + 1
	table.insert(cells, season)
	table.insert(
		cells,
		IconButton(scope, {
			Name = "HudLayout",
			LayoutOrder = DRAWER_EXTRA + 2,
			Icon = LAYOUT_GLYPH,
			ArtKey = UiArt.hudIcon("settings"),
			Tooltip = Text.T(scope, "menu.hudLayout"),
			OnClick = function()
				close()
				openLayout()
			end,
		})
	)
	-- the "!" of the drawer's buttons and of its "⋯" dropdown (owner 2026-12-07: the views on the drawer's bar)
	local hidden = dropdownBadge(scope, model)
	local cell = Theme.Size.IconButton
	local toggle = PhoneHud.PLACES.menuToggle
	-- package A: the drawer opens left of its button, top-aligned with it (under it, it covered the PvP toggle)
	local drawerAt = scope:Computed(function(use): UDim2
		local place = use(PhoneLayout.Places).menuToggle
		local xs, xo, ys, yo = PhoneHud.udim(place)
		return UDim2.new(xs, xo - place.w - Theme.Padding.Small, ys, yo)
	end)
	return {
		IconButton(scope, {
			Name = "MenuToggle",
			Icon = "≡",
			Tooltip = Text.T(scope, "hud.menuDrawer"),
			Position = PhoneLayout.Position(scope, "menuToggle", UDim2.new()),
			AnchorPoint = PhoneLayout.Anchor(scope, "menuToggle", Vector2.zero),
			Size = UDim2.fromOffset(toggle.w, toggle.h),
			Active = open,
			Badge = scope:Computed(function(use): boolean
				if use(props.LoginBadge) == true then
					return true
				end
				for id in use(model.layout).onBar do
					local badge = model.badges[id]
					if badge and use(badge) == true then
						return true
					end
				end
				return use(hidden)
			end),
			Visible = compact,
			OnClick = function()
				model.open:set(false)
				open:set(not Fusion.peek(open))
			end,
		}),
		scope:New("Frame")({
			Name = "MenuDrawer",
			AnchorPoint = Vector2.new(1, 0),
			Position = drawerAt,
			Size = UDim2.fromOffset(DRAWER_PER_ROW * (cell + Theme.Padding.Small) + Theme.Padding.Small, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundColor3 = Theme.Iron.Surface,
			BackgroundTransparency = Theme.HudAlpha,
			ZIndex = 5,
			Visible = scope:Computed(function(use): boolean
				return use(compact) and use(open)
			end),
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, Theme.Padding.Small),
					PaddingBottom = UDim.new(0, Theme.Padding.Small),
					PaddingLeft = UDim.new(0, Theme.Padding.Small),
					PaddingRight = UDim.new(0, Theme.Padding.Small),
				}),
				scope:New("UIGridLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					FillDirectionMaxCells = DRAWER_PER_ROW,
					HorizontalAlignment = Enum.HorizontalAlignment.Right,
					SortOrder = Enum.SortOrder.LayoutOrder,
					CellSize = UDim2.fromOffset(cell, cell),
					CellPadding = UDim2.fromOffset(Theme.Padding.Small, Theme.Padding.Small),
				}),
				cells :: any,
			},
		}),
	}
end

local function MenuBelt(scope: Scope, props: Props): Instance
	-- owner 2026-12-07: the HUD bar's pinned views and its "⋯" dropdown (Logic/HudBar)
	local model = barModel(scope, props)
	local menuRoot, barDropdown, barRow2 = menu(scope, props, model)
	return scope:New("Folder")({
		Name = "MenuBelt",
		[Children] = {
			menuRoot,
			barRow2,
			drawer(scope, props, model) :: any,
			barDropdown,
		},
	})
end

return MenuBelt
