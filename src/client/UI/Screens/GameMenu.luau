--!strict
-- Options window (Esc / ≡, DESIGN §23): resume, switch character, language, effects and music volume,
-- damage numbers, effects quality, minimap mode, camera sensitivity, quick cast, confirmations and the
-- list of hotkeys. Every change is saved on the account through SetSetting / SetLanguage.
-- S121: "VIP" (the VIP window) and, with VIP, "Return to the city (VIP)" with its countdown under "Switch character".
-- S122: the Cloak of Luring switch with its time after the sound rows (only while the account has cloak time).
-- Owner 2026-10-21 (too many detailed descriptions): the settings in sections with headings (Sound, Graphics and camera,
-- Combat, Interface); the rare ones (Loot and trade, Social, Hotkeys) folded (Details); short row labels, what a
-- setting does behind the "i" next to its control (`<label>.info`, InfoTip).
-- UI plan phase 1 (owner 2026-10-31, "too much information and too many options on one screen"): every window the HUD
-- bar has no button for is a tile at the top (Logic/HudMenu.TILES: picture or glyph, name, key on a plaque, "!"), in
-- place of the S129 / S151b / S152b / S153 rows and the S121 "VIP" button; "Return to the city (VIP)" stays a row.
-- UI plan phase 3: the settings (language, the sections, the code, the folded ones) are their own window ("settings",
-- `Extra.Settings`). Owner 2026-12-09: the gear on the HUD bar and Esc open it; the tile menu is gone (every tile is a
-- view of the bar's "⋯" dropdown), so "Switch character" and the VIP row head the settings.
-- UI plan E (owner 2026-11-10, "nic się nie zwija"): the settings groups are Sections saved on the account (Data/Folds/
-- Menu, the same fold on every device and after a relog; Details forgot them each session): Dźwięk, Grafika, Walka and
-- Interfejs open, Łup i handel, Społeczność and the hotkeys folded; the hotkeys are not shown on touch (no keyboard).
-- Audit R01 (owner 2026-12-15; ustawienia P1, P2, P5, P6, sterowanie P5, P7): the settings in tabs (Data/SettingsTabs:
-- Ogólne, Grafika, Dźwięk, Kamera i ruch, Walka, Powiadomienia, Społeczność, Klawisze on PC), a column on the left on
-- PC, a strip on top on touch, no folding sections. Volume sliders with the main volume and "Mute all" (one message
-- when the knob is let go, the sound follows at once). No actions among the settings: the Cloak of Luring switch is in
-- the Dragon Shop, "Return to the city" in the VIP window, "Show my Roblox avatar" in the wardrobe, the reward code at
-- the bottom of "General". The footer: "Switch character" and "Restore defaults" (the chosen tab), both after a
-- question.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Button = require(script.Parent.Parent.Components.Button)
local Config = require(ReplicatedStorage.Shared.Config)
local DamageNumbers = require(ReplicatedStorage.Shared.Data.DamageNumbers)
local DamageText = require(ReplicatedStorage.Shared.Logic.DamageText)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HitFx = require(ReplicatedStorage.Shared.Data.HitFx)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local KeybindData = require(ReplicatedStorage.Shared.Data.Keybinds)
local Keybinds = require(script.Parent.Parent.Keybinds)
local LanguageToggle = require(script.Parent.Parent.Components.LanguageToggle)
local ListRow = require(script.Parent.Parent.Components.ListRow)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Modal = require(script.Parent.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local SectionLabel = require(script.Parent.Parent.Components.SectionLabel)
local SettingsPreview = require(script.Parent.Parent.SettingsPreview)
local SettingsTabs = require(ReplicatedStorage.Shared.Data.SettingsTabs)
local SideTabs = require(script.Parent.Parent.Components.SideTabs)
local Slider = require(script.Parent.Parent.Components.Slider)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local TextCaps = require(ReplicatedStorage.Shared.Logic.TextCaps)
local TextInput = require(script.Parent.Parent.Components.TextInput)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local Window = require(script.Parent.Parent.Components.Window)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

-- Fixed keys listed under the rebindable ones (S17); audit R01: the mouse and the camera too.
local FIXED_KEYS = {
	{ "menu.keys.lmb", "menu.keys.attack" },
	{ "menu.keys.rmb", "menu.keys.turn" },
	{ "menu.keys.wheel", "menu.keys.zoom" },
	{ "menu.keys.mmb", "menu.keys.behind" },
	{ "Esc", "menu.keys.close" },
}

-- S135: a settings row is a ListRow (alternating parchment) with the control on the right. Owner 2026-10-21: with
-- `infoKey` an "i" left of the control holds what the setting does (the label stays short).
-- UI package C (owner 2026-11-10, "too much text, things covering each other, nothing folds"): the row is ListRow's
-- own height (Theme.Size.RowHeight, 48; it was 50) and the control stands centred in it.
local INFO_W = 32
local rowCount = 0
local function row(scope: Scope, order: number, labelKey: string, control: Instance, infoKey: string?): Instance
	rowCount += 1
	local width = if control:IsA("GuiObject") then control.Size.X.Offset else 0
	local controlAny: any = control
	controlAny.AnchorPoint = Vector2.new(1, 0.5)
	controlAny.Position = UDim2.new(1, -4, 0.5, 0)
	local right = (if width > 0 then width else 160) + 8
	return ListRow(scope, {
		LayoutOrder = order,
		Index = rowCount,
		Text = Text.T(scope, labelKey),
		RightInset = right + (if infoKey then INFO_W else 0),
		[Children] = {
			control,
			if infoKey
				then InfoTip.new(scope, {
					Text = Text.T(scope, infoKey),
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.new(1, -right - INFO_W / 2, 0.5, 0),
				}) :: any
				else nil,
		},
	})
end

-- Review 2026-11-11 ("Od znajomych…", "Moje i otrzy…"): a cycling button is as wide as its longest value in any
-- language (Body 20 and the button's padding), at least CYCLE_MIN; measured once, as `row` reads the width when it is
-- built. `keys` are the values' locale keys.
local CYCLE_MIN = 150
local CYCLE_PAD = 28
local function cycleWidth(keys: { string }): number
	local width = CYCLE_MIN
	for _, key in keys do
		for lang in Locale.tables() do
			local text = Locale.T(key, nil, lang)
			width = math.max(width, math.ceil(TextCaps.width(text, Theme.TextSize.Body) + CYCLE_PAD))
		end
	end
	return width
end

-- Two-state switch bound to a boolean setting (`default` when unset).
-- Button cycling a setting through `values` (S20), labelled by `label(value)`; `keys` (the values' locale keys) size
-- it to its longest value.
-- walka-G: the camera a new account's "auto" gives (CameraController.topMode): from above on a touch screen
local autoCamera = if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then "top" else "free"

local function cycle(
	scope: Scope,
	name: string,
	default: any,
	values: { any },
	label: (use: Fusion.Use, value: any) -> string,
	keys: { string }?
): Instance
	local value = State.Value({ "account", "settings", name })
	return Button(scope, {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(if keys then cycleWidth(keys) else CYCLE_MIN, 44),
		Text = scope:Computed(function(use): string
			local current = use(value)
			-- walka-G: a stored value outside `values` (the camera's "auto") reads as `default`
			return label(use, if current == nil or table.find(values, current) == nil then default else current)
		end),
		OnClick = function()
			local current = Fusion.peek(value)
			if current == nil or table.find(values, current) == nil then
				current = default
			end
			local index = table.find(values, current) or 0
			Net.Send("SetSetting", name, values[index % #values + 1])
		end,
	})
end

-- Loot filter tiers (S30): 0 = off, otherwise a rarity id of the 5-step ladder.
local function rarityLabel(use: Fusion.Use, value: any): string
	local id = tonumber(value) or 0
	if id < Rarities.COMMON or id > Rarities.MAX then
		return Text.get(use, "menu.off")
	end
	return Text.get(use, Rarities.get(id).nameKey)
end

local function toggle(scope: Scope, name: string, default: boolean): Instance
	local value = State.Value({ "account", "settings", name })
	local on = scope:Computed(function(use): boolean
		local v = use(value)
		return if v == nil then default else v == true
	end)
	return Button(scope, {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(150, 44),
		Variant = scope:Computed(function(use): any
			return if use(on) then "primary" else "secondary"
		end),
		Text = scope:Computed(function(use): string
			return Text.get(use, if use(on) then "menu.on" else "menu.off")
		end),
		OnClick = function()
			Net.Send("SetSetting", name, not Fusion.peek(on))
		end,
	})
end

-- S29: "Damage numbers: all / mine and received / off". Reads through DamageText.mode, so an old save with
-- the dmgNumbers switch off shows (and cycles on from) "off".
local function damageNumbers(scope: Scope): Instance
	local modeValue = State.Value({ "account", "settings", "dmgMode" })
	local oldSwitch = State.Value({ "account", "settings", "dmgNumbers" })
	local mode = scope:Computed(function(use): string
		return DamageText.mode({ dmgMode = use(modeValue), dmgNumbers = use(oldSwitch) })
	end)
	local keys: { string } = {}
	for _, id in DamageNumbers.modes do
		table.insert(keys, `menu.damageNumbers.{id}`)
	end
	return Button(scope, {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(cycleWidth(keys), 44),
		Text = scope:Computed(function(use): string
			return Text.get(use, `menu.damageNumbers.{use(mode)}`)
		end),
		OnClick = function()
			local modes = DamageNumbers.modes
			local index = table.find(modes, Fusion.peek(mode)) or 0
			Net.Send("SetSetting", "dmgMode", modes[index % #modes + 1])
		end,
	})
end

-- − value + stepper for a numeric setting. Audit R01 (ustawienia P2): the clicks count from the value shown here (a
-- preview, UI/SettingsPreview), and one message goes to the server STEP_SEND s after the last click, so quick clicks
-- are never lost to SetSetting's rate.
local STEP_SEND = 0.4
local function stepper(scope: Scope, name: string, default: number, step: number, min: number, max: number): Instance
	local value = State.Value({ "account", "settings", name })
	local pending = scope:Value(nil :: number?)
	local current = scope:Computed(function(use): number
		local p = use(pending)
		if p ~= nil then
			return p
		end
		local v = use(value)
		return if type(v) == "number" then v else default
	end)
	-- the state caught up: the preview is done
	table.insert(
		scope,
		scope:Observer(value):onChange(function()
			if Fusion.peek(pending) == Fusion.peek(value) then
				pending:set(nil)
				SettingsPreview.clear(name)
			end
		end)
	)
	local token = 0
	local function change(delta: number)
		local nextValue = math.clamp(math.floor((Fusion.peek(current) + delta) * 100 + 0.5) / 100, min, max)
		pending:set(nextValue)
		SettingsPreview.set(name, nextValue)
		token += 1
		local mine = token
		task.delay(STEP_SEND, function()
			if mine == token then
				if Fusion.peek(value) == nextValue then
					pending:set(nil)
					SettingsPreview.clear(name)
				else
					Net.Send("SetSetting", name, nextValue)
				end
			end
		end)
	end
	return scope:New("Frame")({
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(230, 44),
		BackgroundTransparency = 1,
		[Children] = {
			Button(scope, {
				Size = UDim2.fromOffset(52, 44),
				Text = "−",
				OnClick = function()
					change(-step)
				end,
			}),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(56, 0),
				Size = UDim2.new(1, -112, 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return `{math.floor(use(current) * 100 + 0.5)}%`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(52, 44),
				Text = "+",
				OnClick = function()
					change(step)
				end,
			}),
		},
	})
end

-- Audit R01 (ustawienia P2): a volume slider (0–100 %). The sound follows the knob at once (UI/SettingsPreview), and
-- one message goes to the server when the knob is let go.
local function volumeSlider(scope: Scope, name: string, default: number): Instance
	local value = State.Value({ "account", "settings", name })
	local pending = scope:Value(nil :: number?)
	local percent = scope:Computed(function(use): number
		local p = use(pending)
		if p ~= nil then
			return math.floor(p * 100 + 0.5)
		end
		local v = use(value)
		return math.floor((if type(v) == "number" then v else default) * 100 + 0.5)
	end)
	table.insert(
		scope,
		scope:Observer(value):onChange(function()
			if Fusion.peek(pending) == Fusion.peek(value) then
				pending:set(nil)
				SettingsPreview.clear(name)
			end
		end)
	)
	return scope:New("Frame")({
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(230, 44),
		BackgroundTransparency = 1,
		[Children] = {
			Slider(scope, {
				Value = percent,
				Min = 0,
				Max = 100,
				Size = UDim2.new(1, -60, 0, Theme.Size.MinTouch),
				OnChange = function(n: number)
					pending:set(n / 100)
					SettingsPreview.set(name, n / 100)
				end,
				OnRelease = function()
					local p = Fusion.peek(pending)
					if p == nil then
						return
					elseif p == Fusion.peek(value) then
						pending:set(nil)
						SettingsPreview.clear(name)
					else
						Net.Send("SetSetting", name, p)
					end
				end,
			}),
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.new(0, 52, 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return `{use(percent)}%`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
		},
	})
end

-- Audit R01 (sterowanie P5): a small picture of the camera's angle next to its choice (a line from the camera down
-- to the character over the ground): flat behind the back for the free camera, steep for the one from above.
local PREVIEW_W, PREVIEW_H = 64, 40
local HERO_X, HERO_Y = PREVIEW_W - 16, PREVIEW_H - 14
local RAY = 30
-- the line from the character up to the camera: Config.Camera.topPitch from above, a flat 15° behind the back
local function angleOf(mode: any): number
	return if mode == "top" then Config.Camera.topPitch else 15
end

local function cameraPreview(scope: Scope): Instance
	local mode = State.Value({ "account", "settings", "cameraMode" })
	local W, H = PREVIEW_W, PREVIEW_H
	return scope:New("Frame")({
		Name = "CameraPreview",
		Size = UDim2.fromOffset(W, H),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.2,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("Frame")({
				Name = "Ground",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 4, 1, -6),
				Size = UDim2.new(1, -8, 0, 2),
				BackgroundColor3 = Theme.Paper.Rule,
				BorderSizePixel = 0,
			}),
			scope:New("TextLabel")({
				Name = "Hero",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.fromOffset(HERO_X, HERO_Y + 7),
				Size = UDim2.fromOffset(12, 14),
				BackgroundTransparency = 1,
				Text = "●",
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Paper.Heading,
			}),
			scope:New("Frame")({
				Name = "Ray",
				AnchorPoint = Vector2.new(0.5, 0.5),
				-- Roblox turns a frame about its centre: the centre sits half a line from the character, toward the camera
				Position = scope:Computed(function(use): UDim2
					local angle = math.rad(angleOf(use(mode)))
					return UDim2.fromOffset(HERO_X - RAY / 2 * math.cos(angle), HERO_Y - RAY / 2 * math.sin(angle))
				end),
				Size = UDim2.fromOffset(RAY, 2),
				BackgroundColor3 = Theme.Brass.Bright,
				BorderSizePixel = 0,
				Rotation = scope:Computed(function(use): number
					return angleOf(use(mode))
				end),
			}),
		},
	})
end

-- Reward code field (S17): the reward is mailed to the active character.
local function codeRow(scope: Scope, order: number): Instance
	local code = scope:Value("")
	local busy = scope:Value(false)
	local function redeem()
		local text = Fusion.peek(code)
		if Fusion.peek(busy) or text == "" then
			return
		end
		busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke("RedeemCode", text)
			busy:set(false)
			if ok then
				code:set("")
				Toast.push(Text.now("codes.success"), "success")
			else
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end
	return scope:New("Frame")({
		LayoutOrder = order,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, 46),
		[Children] = {
			scope:New("TextLabel")({
				BackgroundTransparency = 1,
				Size = UDim2.fromScale(0.35, 1),
				Text = Text.T(scope, "codes.title"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextWrapped = true,
			}),
			TextInput(scope, {
				Text = code,
				Placeholder = Text.T(scope, "codes.placeholder"),
				MaxLength = 24,
				Position = UDim2.fromScale(0.35, 0),
				Size = UDim2.new(0.65, -136, 0, 44),
				OnSubmit = function()
					redeem()
				end,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(128, 44),
				Variant = "primary",
				Text = Text.T(scope, "codes.redeem"),
				Disabled = busy,
				OnClick = redeem,
			}),
		},
	})
end

-- UI plan phase 1: a window the HUD bar has no button for, as a tile of the menu (ScreenController builds them in the
-- order of Logic/HudMenu.TILES; the key on the tile is HudMenu.KEYS[id]).
export type Tile = {
	id: string,
	icon: string, -- the glyph while there is no picture
	art: string?, -- the picture (Logic/UiArt key)
	labelKey: string,
	badge: ((scope: Scope) -> Fusion.UsedAs<boolean>)?, -- "!" on the tile (it lights the HUD's ≡ too)
	visible: ((use: Fusion.Use) -> boolean)?, -- shown only while true (nil: always)
	open: (() -> ())?, -- what a click does (nil: opens the window `id`)
}

-- Audit R01 (ustawienia P5, P6): the confirmations the window asks through WindowManager (ScreenController passes it).
export type Extra = {
	OpenWindow: ((id: string) -> ())?,
	Settings: boolean?,
	ShowModal: ((spec: Modal.Spec) -> ())?,
}

-- A heading inside a tab (the loot rows of "General", the key groups of "Keys").
local function heading(scope: Scope, order: number, key: string): Instance
	return SectionLabel(scope, { LayoutOrder = order, Text = Text.T(scope, key) })
end

-- One tab's page: its rows in a vertical scroll, shown while the tab is chosen.
local function page(scope: Scope, id: string, selected: Fusion.Value<string>, rows: { any }): Instance
	return scope:New("ScrollingFrame")({
		Name = `Tab_{id}`,
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		Visible = scope:Computed(function(use): boolean
			return use(selected) == id
		end),
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			-- the scroll bar's room, and room for the buttons' frames at the edges
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
				PaddingBottom = UDim.new(0, Theme.Stroke.Room),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingRight = UDim.new(0, 10),
			}),
			rows :: any,
		},
	})
end

-- Rebinding (S17): one row per action, click the key then press the new one. Audit R01: grouped (combat, windows,
-- world) under headings, the window names without a key in brackets (sterowanie P7).
local GROUPS = { "combat", "windows", "world" }
local function hotkeyRows(scope: Scope): { Instance }
	local rows: { Instance } = {}
	local order = 0
	order += 1
	-- owner 2026-10-21: one short line, Esc and the swap behind the "i"
	table.insert(
		rows,
		scope:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("TextLabel")({
					Size = UDim2.new(1, -INFO_W, 0, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Text = Text.T(scope, "keys.hint"),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextWrapped = true,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				InfoTip.new(scope, {
					Text = Text.T(scope, "keys.hint.info"),
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
				}),
			},
		})
	)
	for _, group in GROUPS do
		order += 1
		table.insert(rows, heading(scope, order, `menu.keys.group.{group}`))
		for _, action in KeybindData.actions do
			if action.group ~= group then
				continue
			end
			order += 1
			local capturing = scope:Computed(function(use): boolean
				return use(Keybinds.Capturing) == action.id
			end)
			local label = Keybinds.Label(scope, action.id)
			table.insert(
				rows,
				scope:New("Frame")({
					LayoutOrder = order,
					-- review 2026-11-11: PC's button height (the tab is hidden on touch, UI-ZASADY §7)
					Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeightSmall + 4),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("TextLabel")({
							Size = UDim2.new(1, -170, 1, 0),
							BackgroundTransparency = 1,
							Text = Text.T(scope, action.labelKey),
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						Button(scope, {
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.new(1, 0, 0, 2),
							Size = UDim2.fromOffset(160, Theme.Size.ButtonHeightSmall),
							TextSize = Theme.TextSize.Small,
							Variant = scope:Computed(function(use): any
								return if use(capturing) then "primary" else "secondary"
							end),
							Text = scope:Computed(function(use): string
								return if use(capturing) then Text.get(use, "keys.press") else use(label)
							end),
							OnClick = function()
								Keybinds.capture(action.id, function(ok, err)
									if not ok then
										Toast.push(Text.now(err or "keys.reserved"), "error")
									end
								end)
							end,
						}),
					},
				})
			)
		end
	end
	order += 1
	table.insert(rows, heading(scope, order, "menu.keys.group.mouse"))
	for _, entry in FIXED_KEYS do
		order += 1
		table.insert(
			rows,
			scope:New("TextLabel")({
				LayoutOrder = order,
				Size = UDim2.new(1, 0, 0, 26),
				BackgroundTransparency = 1,
				RichText = true,
				Text = scope:Computed(function(use): string
					local key = if string.find(entry[1], ".", 1, true) then Text.get(use, entry[1]) else entry[1]
					return `<font color="#{Theme.Paper.Heading:ToHex()}"><b>{key}</b></font>   {Text.get(use, entry[2])}`
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
			})
		)
	end
	return rows
end

-- The rows of each tab (Data/SettingsTabs; the order there is the order of the tabs).
local function tabRows(scope: Scope, id: string, extra: Extra?): { any }
	if id == "general" then
		local dataMock = State.Value({ "session", "dataMock" })
		return {
			row(
				scope,
				1,
				"menu.language",
				LanguageToggle(scope, { AnchorPoint = Vector2.new(1, 0), Position = UDim2.fromScale(1, 0) })
			),
			row(scope, 2, "menu.minimapRotate", toggle(scope, "minimapRotate", false)),
			row(scope, 3, "menu.mapCloseOnWalk", toggle(scope, "mapCloseOnWalk", true)),
			-- R01 znaczniki: the guide's arrow and trail past the story guide's level (default: the diamond)
			row(scope, 3, "menu.questGuideFull", toggle(scope, "questGuideFull", false), "menu.questGuideFull.info"),
			-- owner 2026-12-15 ("let everyone shape the HUD"): the pet's ring by the portrait
			row(scope, 3, "menu.petRing", toggle(scope, "petRing", true), "menu.petRing.info"),
			-- S156: the moved and sized HUD elements back to their places
			row(
				scope,
				4,
				"menu.hudLayout",
				Button(scope, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(150, 44),
					Variant = "secondary",
					Text = Text.T(scope, "menu.hudLayout.reset"),
					OnClick = function()
						Net.Send("SetSetting", "hud", {})
					end,
				}),
				"menu.hudLayout.info"
			),
			heading(scope, 5, "menu.section.loot"),
			row(
				scope,
				6,
				"menu.lootHideBelow",
				cycle(
					scope,
					"lootHideBelow",
					0,
					{ 0, Rarities.UNIQUE, Rarities.HEROIC, Rarities.LEGENDARY },
					rarityLabel
				)
			),
			-- audit przedmioty-lup 2026-12-15: only with the Auto-loot pass (without it the setting did nothing)
			scope:Hydrate(
				row(
					scope,
					7,
					"menu.lootAutoFrom",
					cycle(
						scope,
						"lootAutoFrom",
						0,
						{ 0, Rarities.UNIQUE, Rarities.HEROIC, Rarities.LEGENDARY, Rarities.MYTHIC },
						function(use, value)
							return if value == 0 then Text.get(use, "menu.all") else rarityLabel(use, value)
						end
					)
				)
			)({
				Visible = scope:Computed(function(use): boolean
					return use(State.Value({ "passes", "autoLoot" })) == true
				end),
			}),
			row(scope, 8, "menu.bindConfirm", toggle(scope, "bindConfirm", true)),
			row(scope, 9, "menu.sellConfirm", toggle(scope, "sellConfirm", true)),
			-- audit R01 (ustawienia P5): the reward code at the bottom of "General", no longer between the sections
			heading(scope, 10, "codes.title"),
			codeRow(scope, 11),
			scope:New("TextLabel")({
				Name = "MockWarning",
				LayoutOrder = 12,
				BackgroundTransparency = 1,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				Visible = scope:Computed(function(use): boolean
					return use(dataMock) == true
				end),
				Text = Text.T(scope, "charSelect.mockWarning"),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Warning,
				TextWrapped = true,
			}),
		}
	elseif id == "graphics" then
		return {
			-- W01: three graphics levels (Config.Graphics)
			row(
				scope,
				1,
				"menu.quality",
				cycle(scope, "quality", "high", { "low", "medium", "high" }, function(use, value)
					return Text.get(use, `menu.quality.{value}`)
				end, { "menu.quality.low", "menu.quality.medium", "menu.quality.high" })
			),
			row(
				scope,
				2,
				"menu.decor",
				cycle(scope, "decor", "mid", { "low", "mid", "high" }, function(use, value)
					return Text.get(use, `menu.decor.{value}`)
				end, { "menu.decor.low", "menu.decor.mid", "menu.decor.high" })
			),
		}
	elseif id == "sound" then
		-- audit R01 (ustawienia P2): sliders, the main volume and "Mute all"
		return {
			row(scope, 1, "menu.mute", toggle(scope, "mute", false)),
			row(scope, 2, "menu.masterVolume", volumeSlider(scope, "masterVolume", 1)),
			row(scope, 3, "menu.volume", volumeSlider(scope, "volume", 0.8)),
			-- audit R01 dzwieki P7: the interface apart from the effects
			row(scope, 4, "menu.uiVolume", volumeSlider(scope, "uiVolume", 0.8)),
			row(scope, 5, "menu.musicVolume", volumeSlider(scope, "musicVolume", 0.6)),
			row(scope, 6, "menu.ambientVolume", volumeSlider(scope, "ambientVolume", 0.7)),
		}
	elseif id == "camera" then
		-- walka-G: a new account's "auto" shows what it is now (CameraController)
		local mode = cycle(scope, "cameraMode", autoCamera, { "free", "top" }, function(use, value)
			return Text.get(use, `menu.cameraMode.{value}`)
		end, { "menu.cameraMode.free", "menu.cameraMode.top" })
		-- audit R01 (sterowanie P5): the camera's angle drawn left of its choice, both one control of the row
		local modeWidth = (mode :: GuiObject).Size.X.Offset
		local preview = cameraPreview(scope) :: GuiObject
		preview.AnchorPoint = Vector2.new(0, 0.5)
		preview.Position = UDim2.fromScale(0, 0.5)
		local control = scope:New("Frame")({
			Name = "CameraChoice",
			Size = UDim2.fromOffset(modeWidth + PREVIEW_W + Theme.Padding.Small, 44),
			BackgroundTransparency = 1,
			[Children] = { preview, mode } :: { Instance },
		})
		local modeRow = row(scope, 1, "menu.cameraMode", control, "menu.cameraMode.info")
		return {
			modeRow,
			row(scope, 2, "menu.cameraSens", stepper(scope, "cameraSens", 1, 0.1, 0.2, 3)),
			-- owner 2026-12-09: walking with a left click on the ground
			row(scope, 3, "menu.clickMove", toggle(scope, "clickMove", true), "menu.clickMove.info"),
		}
	elseif id == "combat" then
		return {
			row(scope, 1, "menu.quickCast", toggle(scope, "quickCast", false), "menu.quickCast.info"),
			row(scope, 2, "menu.autoTarget", toggle(scope, "autoTarget", true), "menu.autoTarget.info"),
			-- walka-A: "Monster group rings" removed (the neutral target ring replaced the coloured group rings)
			row(scope, 4, "menu.damageNumbers", damageNumbers(scope)),
			-- walka-B (audit walka-trafienia P6): "Hit feel", 0-150%: the flash, the sparks, the freeze, the jolt and
			-- the screen's warm edges
			row(
				scope,
				5,
				"menu.shake",
				stepper(scope, "shake", 1, HitFx.feelStep, 0, HitFx.feelMax),
				"menu.shake.info"
			),
			-- elites audit 2026-12-15 (P6): Auto Hunt against an Elite that attacks
			row(scope, 6, "menu.autoGrindElite", toggle(scope, "autoGrindElite", false), "menu.autoGrindElite.info"),
		}
	elseif id == "alerts" then
		-- audit R01: the switches of what pops up, gathered from four sections
		return {
			row(scope, 1, "menu.betterItem", toggle(scope, "betterItem", true)),
			row(scope, 2, "menu.achToasts", toggle(scope, "achToasts", true), "menu.achToasts.info"),
			row(scope, 3, "menu.barks", toggle(scope, "barks", true)), -- S101b: NPC comments during quests
			row(scope, 4, "menu.friendAlerts", toggle(scope, "friendAlerts", true)),
			-- S134f: low health vignette and heartbeat; the after-fight card
			row(scope, 5, "menu.lowHpWarn", toggle(scope, "lowHpWarn", true), "menu.lowHpWarn.info"),
			row(scope, 6, "menu.fightCard", toggle(scope, "fightCard", true), "menu.fightCard.info"),
		}
	elseif id == "social" then
		-- audit R01 (ustawienia P5): "Show my Roblox avatar" stays only in the wardrobe and the creator
		return {
			-- S133: who may whisper
			row(
				scope,
				1,
				"menu.whispers",
				cycle(scope, "whispers", "all", { "all", "friends" }, function(use, value)
					return Text.get(use, `menu.whispers.{value}`)
				end, { "menu.whispers.all", "menu.whispers.friends" })
			),
			-- 2026-12-15 pvp_pojedynek: who may challenge me to a duel (DuelService refuses the others)
			row(
				scope,
				2,
				"menu.duels",
				cycle(scope, "duels", "all", { "all", "friends", "none" }, function(use, value)
					return Text.get(use, `menu.duels.{value}`)
				end, { "menu.duels.all", "menu.duels.friends", "menu.duels.none" }),
				"menu.duels.info"
			),
			-- S150: appear offline and who may join my server; 2026-12-15 (audyt-spolecznosc P8): they live in the
			-- friends window under the gear, here a link to it
			row(
				scope,
				3,
				"menu.friendSettings",
				Button(scope, {
					Size = UDim2.fromOffset(150, Theme.Size.MinTouch),
					TextSize = Theme.TextSize.Small,
					Text = Text.T(scope, "menu.friendSettings.open"),
					OnClick = function()
						local open = extra and extra.OpenWindow
						if open then
							open("friends")
						end
					end,
				})
			),
			-- audit czat 2026-12-15: speech bubbles (the (i) lists the chat commands), party loot lines, larger text
			row(scope, 4, "menu.chatBubbles", toggle(scope, "chatBubbles", true), "menu.chat.info"),
			row(scope, 5, "menu.chatLoot", toggle(scope, "chatLoot", true), "menu.chatLoot.info"),
			row(scope, 6, "menu.chatBig", toggle(scope, "chatBig", false)),
			-- audit 2026-12-15 (handel P6): who may invite me to trade (TradeService)
			row(
				scope,
				7,
				"menu.tradeFrom",
				cycle(scope, "tradeFrom", "all", { "all", "friends", "none" }, function(use, value)
					return Text.get(use, `menu.tradeFrom.{value}`)
				end, { "menu.tradeFrom.all", "menu.tradeFrom.friends", "menu.tradeFrom.none" })
			),
			-- 2026-12-15: the chat line of a party finder listing for my level
			row(scope, 8, "menu.finderChat", toggle(scope, "finderChat", true)),
		}
	elseif id == "keys" then
		return hotkeyRows(scope)
	end
	return {}
end

local function GameMenu(scope: Scope, close: () -> (), extra: Extra?): Window.Parts
	local busy = scope:Value(false)
	local selected = scope:Value(SettingsTabs.tabs[1].id)
	local touch = Device.Touch
	local strip = WindowFrame.tabStrip(true)

	-- a tab for PC only (the keys) is left on touch, where the strip does not list it
	table.insert(
		scope,
		scope:Observer(touch):onBind(function()
			local tab = SettingsTabs.get(Fusion.peek(selected))
			if Fusion.peek(touch) and tab and tab.pcOnly then
				selected:set(SettingsTabs.tabs[1].id)
			end
		end)
	)

	local sideTabs: { SideTabs.Tab } = {}
	local stripTabs: { Tabs.Tab } = {}
	local pages: { Instance } = {}
	for _, tab in SettingsTabs.tabs do
		local label = Text.T(scope, tab.labelKey)
		table.insert(sideTabs, { id = tab.id, label = label })
		if not tab.pcOnly then
			table.insert(stripTabs, { id = tab.id, label = label })
		end
		rowCount = 0
		table.insert(pages, page(scope, tab.id, selected, tabRows(scope, tab.id, extra)))
	end

	local function confirm(spec: Modal.Spec)
		if extra and extra.ShowModal then
			extra.ShowModal(spec)
		elseif spec.OnConfirm then
			spec.OnConfirm("")
		end
	end

	-- audit R01 (ustawienia P6): the character switch asks first (it was the window's first, biggest button)
	local function switchCharacter()
		if Fusion.peek(busy) then
			return
		end
		confirm({
			Title = Text.now("menu.switchCharacter.title"),
			Message = Text.now("menu.switchCharacter.ask"),
			ConfirmText = Text.now("menu.switchCharacter"),
			CancelText = Text.now("common.cancel"),
			OnConfirm = function(): (boolean, string?)
				busy:set(true)
				local ok, err = Net.Invoke("SwitchCharacter")
				busy:set(false)
				if ok then
					close()
					return true, nil
				end
				return false, Text.now(err or "error.internal")
			end,
		})
	end

	-- audit R01 (ustawienia P6): the chosen tab's settings back to their defaults (Data/SettingsTabs), after a question
	local function resetTab()
		local tab = SettingsTabs.get(Fusion.peek(selected))
		if not tab then
			return
		end
		confirm({
			Title = Text.now("menu.reset.title"),
			Message = Text.now("menu.reset.ask", { tab = Text.now(tab.labelKey) }),
			ConfirmText = Text.now("menu.reset"),
			CancelText = Text.now("common.cancel"),
			Variant = "danger",
			OnConfirm = function(): (boolean, string?)
				local ok, err = Net.Invoke("ResetSettings", tab.id)
				if ok then
					return true, nil
				end
				return false, Text.now(err or "error.internal")
			end,
		})
	end

	local side = 170
	local content = {
		-- PC: the tab column on the left
		scope:New("Frame")({
			Name = "SideTabsHolder",
			Size = UDim2.new(0, side, 1, 0),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return not use(touch)
			end),
			[Children] = {
				SideTabs(scope, { Tabs = sideTabs, Selected = selected, Size = UDim2.fromScale(1, 1) }),
			},
		}),
		-- touch: the tabs as a strip at the top (no keys: no keyboard)
		scope:New("Frame")({
			Name = "TabStripHolder",
			Size = UDim2.new(1, 0, 0, strip.height),
			BackgroundTransparency = 1,
			Visible = touch,
			[Children] = {
				Tabs(scope, { Tabs = stripTabs, Selected = selected, Scroll = true, Size = UDim2.fromScale(1, 1) }),
			},
		}),
		scope:New("Frame")({
			Name = "Pages",
			BackgroundTransparency = 1,
			Position = scope:Computed(function(use): UDim2
				return if use(touch)
					then UDim2.fromOffset(0, strip.height + Theme.Padding.Small)
					else UDim2.fromOffset(side + Theme.Padding.Small, 0)
			end),
			Size = scope:Computed(function(use): UDim2
				return if use(touch)
					then UDim2.new(1, 0, 1, -(strip.height + Theme.Padding.Small))
					else UDim2.new(1, -(side + Theme.Padding.Small), 1, 0)
			end),
			[Children] = pages,
		}),
	}

	return {
		Content = content,
		Footer = {
			Button(scope, {
				Name = "SwitchCharacter",
				LayoutOrder = 1,
				Size = UDim2.fromOffset(200, Theme.Size.ButtonHeight),
				Text = Text.T(scope, "menu.switchCharacter"),
				Variant = "secondary",
				Disabled = busy,
				OnClick = switchCharacter,
			}),
			Button(scope, {
				Name = "ResetTab",
				LayoutOrder = 2,
				Size = UDim2.fromOffset(200, Theme.Size.ButtonHeight),
				Text = Text.T(scope, "menu.reset"),
				Variant = "ghost",
				OnClick = resetTab,
			}),
		},
	}
end

return GameMenu
