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
-- HUD R02 kontrolki (P1-P3, P5; merged with the tabs 2026-12-16): every setting uses the shared control of its kind
-- instead of a button that changes colour or cycles blind: on/off = Components/Toggle, 2-3 short options = Segmented,
-- longer or 4+ options = Select (the volume sliders and the steppers stay the audit's, with their preview). A row is
-- MinTouch (44) high, the label (two lines at most) with its (i) right after it, the control at the right, a faint rule
-- under it. "General" opens the "Układ HUD" mode (Screens/HudEditor) beside S156's reset.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Button = require(script.Parent.Parent.Components.Button)
local Config = require(ReplicatedStorage.Shared.Config)
local DamageNumbers = require(ReplicatedStorage.Shared.Data.DamageNumbers)
local DamageText = require(ReplicatedStorage.Shared.Logic.DamageText)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudEditor = require(script.Parent.HudEditor)
local HitFx = require(ReplicatedStorage.Shared.Data.HitFx)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local KeybindData = require(ReplicatedStorage.Shared.Data.Keybinds)
local Keybinds = require(script.Parent.Parent.Keybinds)
local LanguageToggle = require(script.Parent.Parent.Components.LanguageToggle)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Modal = require(script.Parent.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local ScrollFade = require(script.Parent.Parent.Components.ScrollFade)
local SectionLabel = require(script.Parent.Parent.Components.SectionLabel)
local Segmented = require(script.Parent.Parent.Components.Segmented)
local Select = require(script.Parent.Parent.Components.Select)
local SettingsPreview = require(script.Parent.Parent.SettingsPreview)
local SettingsTabs = require(ReplicatedStorage.Shared.Data.SettingsTabs)
local SideTabs = require(script.Parent.Parent.Components.SideTabs)
local Slider = require(script.Parent.Parent.Components.Slider)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local TextCaps = require(ReplicatedStorage.Shared.Logic.TextCaps)
local TextInput = require(script.Parent.Parent.Components.TextInput)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local Toggle = require(script.Parent.Parent.Components.Toggle)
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

-- R02: a settings row: MinTouch high (it grows only while a Select's list is open), label and (i) on the left, the
-- control on the right.
local ROW_H = Theme.Size.MinTouch
local ROW_PAD = Theme.Padding.Small
local LABEL_SIZE = Theme.TextSize.Small
local LABEL_FONT = Theme.Fonts.BodyMedium
-- a setting the server dropped (SetSetting 2/s) or refused shows its saved value again after this many seconds
local RESYNC = 1.5

-- Segmented's own measures (Components/Segmented: MIN_SEGMENT, GAP, INSET). tests/uifit.spec F8 holds every segmented
-- and listed setting to CONTROL_MAX there in pl and en (Logic/TextCaps' generous widths), so a label keeps its room.
local SEGMENT_MIN = 50
local SEGMENT_PAD = 2 * Theme.Padding.Small
-- a Select's room besides its text: the stripe, the padding and the chevron's compartment (Components/Select)
local SELECT_PAD = 56
local SELECT_MIN = 140
-- a button's room besides its text (Body)
local BUTTON_PAD = 28

-- The widest of the texts of `keys` in any language, in Logic/TextCaps' generous model.
local function widest(keys: { string }, size: number): number
	local width = 0
	for _, key in keys do
		for lang in Locale.tables() do
			width = math.max(width, math.ceil(TextCaps.width(Locale.T(key, nil, lang), size)))
		end
	end
	return width
end

local function segmentedWidth(keys: { string }): number
	local segment = math.max(SEGMENT_MIN, widest(keys, Theme.TextSize.Small) + SEGMENT_PAD)
	return segment * #keys + 2 * (#keys - 1) + 2 * 3
end

local function selectWidth(keys: { string }): number
	return math.max(SELECT_MIN, widest(keys, Theme.TextSize.Small) + SELECT_PAD)
end

local function buttonWidth(keys: { string }, min: number): number
	return math.max(min, widest(keys, Theme.TextSize.Body) + BUTTON_PAD)
end

-- The saved setting (`default` while unset).
local function setting(scope: Scope, name: string, default: any): Fusion.Computed<any>
	local raw = State.Value({ "account", "settings", name })
	return scope:Computed(function(use): any
		local value = use(raw)
		return if value == nil then default else value
	end)
end

-- What the control shows: follows the saved setting, takes the player's choice at once.
local function mirror(scope: Scope, source: Fusion.Computed<any>): Fusion.Value<any>
	local shown = scope:Value(Fusion.peek(source))
	scope:Observer(source):onChange(function()
		shown:set(Fusion.peek(source))
	end)
	return shown
end

-- Sends the setting; a moment later the control shows the saved value again (a dropped or refused send).
local function send(scope: Scope, name: string, value: any, shown: Fusion.Value<any>, source: Fusion.Computed<any>)
	Net.Send("SetSetting", name, value)
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.delay(RESYNC, function()
		if alive then
			shown:set(Fusion.peek(source))
		end
	end)
end

-- A settings row: the label (two lines at most, never cut) with its (i) right after it, the control at the right.
local function row(scope: Scope, order: number, labelKey: string, control: Instance, infoKey: string?): Instance
	local label = Text.T(scope, labelKey)
	local controlAny: any = control
	local width = if control:IsA("GuiObject") then control.Size.X.Offset else 0
	local height = if control:IsA("GuiObject") then control.Size.Y.Offset else ROW_H
	controlAny.AnchorPoint = Vector2.new(1, 0)
	controlAny.Position = UDim2.new(1, -ROW_PAD, 0, math.max(0, math.floor((ROW_H - height) / 2)))
	local right = width + 2 * ROW_PAD
	return scope:New("Frame")({
		Name = "Row",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, ROW_H),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Left",
				Position = UDim2.fromOffset(ROW_PAD, 0),
				Size = UDim2.new(1, -(right + ROW_PAD), 0, ROW_H),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Small),
					}),
					scope:New("TextLabel")({
						Name = "Label",
						LayoutOrder = 1,
						BackgroundTransparency = 1,
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(0, TextMeasure.width(use, use(label), LABEL_FONT, LABEL_SIZE), 1, 0)
						end),
						Text = label,
						FontFace = LABEL_FONT,
						TextSize = LABEL_SIZE,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextWrapped = true,
						LineHeight = 0.95,
						-- a long label shrinks to its row and wraps onto a second line
						[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink }),
					}),
					if infoKey
						then InfoTip.new(scope, {
							Text = Text.T(scope, infoKey),
							LayoutOrder = 2,
						}) :: any
						else nil,
				},
			}),
			control,
			scope:New("Frame")({
				Name = "Rule",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, 1),
				BackgroundColor3 = Theme.Paper.Rule,
				BackgroundTransparency = 0.55,
				BorderSizePixel = 0,
			}),
		},
	})
end

-- On/off switch bound to a boolean setting (`default` when unset).
local function toggle(scope: Scope, name: string, default: boolean): Instance
	local saved = setting(scope, name, default)
	local source = scope:Computed(function(use): any
		return use(saved) == true
	end)
	local shown = mirror(scope, source)
	return Toggle(scope, {
		Value = shown,
		Label = "",
		Size = UDim2.fromOffset(Theme.Size.ToggleWidth + 2 * Theme.Padding.Small, Theme.Size.MinTouch),
		OnChange = function(on: boolean)
			send(scope, name, on, shown, source)
		end,
	})
end

-- walka-G: the camera a new account's "auto" gives (CameraController.topMode): from above on a touch screen
local autoCamera = if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then "top" else "free"

-- 2-3 short options side by side; `keys` are `<prefix>.<value>` (each measured in every language).
local function segmented(scope: Scope, name: string, default: string, values: { string }, prefix: string): Instance
	local saved = setting(scope, name, default)
	-- walka-G: a stored value outside `values` (the camera's "auto") reads as `default`
	local source = scope:Computed(function(use): any
		local value = use(saved)
		return if table.find(values, value) then value else default
	end)
	local shown = mirror(scope, source)
	local options: { Segmented.Option } = {}
	local keys: { string } = {}
	for _, value in values do
		local key = `{prefix}.{value}`
		table.insert(keys, key)
		table.insert(options, { value = value, label = Text.T(scope, key) })
	end
	return Segmented(scope, {
		Options = options,
		Selected = shown,
		Size = UDim2.fromOffset(segmentedWidth(keys), Theme.Size.SegmentHeight + 2 * 3),
		OnChange = function(value: string)
			send(scope, name, value, shown, source)
		end,
	})
end

-- A list for 4+ options or long names. `values` are the setting's values, `keys` their locale keys (same order).
local function choice(
	scope: Scope,
	name: string,
	source: Fusion.Computed<any>,
	values: { any },
	keys: { string },
	write: string?
): Instance
	local asText = scope:Computed(function(use): any
		return tostring(use(source))
	end)
	local shown = mirror(scope, asText)
	return Select(scope, {
		Options = scope:Computed(function(use): { Select.Option }
			local out: { Select.Option } = {}
			for i, value in values do
				table.insert(out, { value = tostring(value), label = Text.get(use, keys[i]) })
			end
			return out
		end),
		Selected = shown,
		Width = selectWidth(keys),
		OnChange = function(text: string)
			local index = 1
			for i, value in values do
				if tostring(value) == text then
					index = i
				end
			end
			send(scope, write or name, values[index], shown, asText)
		end,
	})
end

-- Loot filter tiers (S30): 0 = off / all, otherwise a rarity id of the 5-step ladder.
local function rarityChoice(scope: Scope, name: string, zeroKey: string, ids: { number }): Instance
	local values: { any } = { 0 }
	local keys = { zeroKey }
	for _, id in ids do
		table.insert(values, id)
		table.insert(keys, Rarities.get(id).nameKey)
	end
	local raw = State.Value({ "account", "settings", name })
	local source = scope:Computed(function(use): any
		local id = tonumber(use(raw)) or 0
		return if table.find(values, id) then id else 0
	end)
	return choice(scope, name, source, values, keys)
end

-- S29: "Damage numbers: all / mine and received / off". Reads through DamageText.mode, so an old save with the
-- dmgNumbers switch off shows "off".
local function damageNumbers(scope: Scope): Instance
	local modeValue = State.Value({ "account", "settings", "dmgMode" })
	local oldSwitch = State.Value({ "account", "settings", "dmgNumbers" })
	local source = scope:Computed(function(use): any
		return DamageText.mode({ dmgMode = use(modeValue), dmgNumbers = use(oldSwitch) })
	end)
	local keys: { string } = {}
	for _, id in DamageNumbers.modes do
		table.insert(keys, `menu.damageNumbers.{id}`)
	end
	return choice(scope, "dmgMode", source, DamageNumbers.modes, keys)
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

local HEAD_INSET = 6
-- A heading inside a tab (the loot rows of "General", the key groups of "Keys").
local function heading(scope: Scope, order: number, key: string): Instance
	-- the rows' own inset, so the heading starts where their names do
	return SectionLabel(scope, {
		LayoutOrder = order,
		Size = UDim2.new(1, -2 * HEAD_INSET, 0, Theme.TextSize.Caption + 10),
		Text = Text.T(scope, key),
	})
end

-- One tab's page: its rows in a vertical scroll, shown while the tab is chosen.
local function page(scope: Scope, id: string, selected: Fusion.Value<string>, rows: { any }): Instance
	local scroll = scope:New("ScrollingFrame")({
		Name = "Scroll",
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			-- the scroll bar's room, and room for the buttons' frames at the edges
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
				PaddingBottom = UDim.new(0, Theme.Padding.Medium), -- the last row clear of the footer
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingRight = UDim.new(0, 10),
			}),
			rows :: any,
		},
	})
	return scope:New("Frame")({
		Name = `Tab_{id}`,
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(selected) == id
		end),
		[Children] = {
			scroll,
			ScrollFade(scope, scroll, {
				Color = Theme.Paper.Surface,
				Position = UDim2.fromScale(0, 1),
				Width = UDim.new(1, -10),
			}),
		},
	})
end

-- Rebinding (S17): one row per action, click the key then press the new one. Audit R01: grouped (combat, windows,
-- world) under headings, the window names without a key in brackets (sterowanie P7).
local GROUPS = { "combat", "windows", "world" }
-- the hint's room for its "i"
local INFO_W = 32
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

-- HUD R02: "Układ HUD": the layout mode (Screens/HudEditor: move, hide and scale the HUD's elements) and, beside it,
-- S156's reset of the moved elements.
local function hudLayoutControl(scope: Scope, close: () -> ()): Instance
	local openW = buttonWidth({ "menu.hudLayout.open" }, 96)
	local resetW = buttonWidth({ "menu.hudLayout.reset" }, 96)
	return scope:New("Frame")({
		Name = "HudLayout",
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(openW + Theme.Padding.Small + resetW, Theme.Size.MinTouch),
		[Children] = {
			Button(scope, {
				Size = UDim2.fromOffset(resetW, Theme.Size.MinTouch),
				Variant = "ghost",
				Text = Text.T(scope, "menu.hudLayout.reset"),
				OnClick = function()
					Net.Send("SetSetting", "hud", {})
				end,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(openW, Theme.Size.MinTouch),
				Variant = "secondary",
				Text = Text.T(scope, "menu.hudLayout.open"),
				OnClick = function()
					close()
					HudEditor.open()
				end,
			}),
		},
	})
end

-- The rows of each tab (Data/SettingsTabs; the order there is the order of the tabs).
local function tabRows(scope: Scope, id: string, close: () -> (), extra: Extra?): { any }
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
			-- S156: the moved and sized HUD elements back to their places; HUD R02: "Układ HUD" opens the layout mode
			row(scope, 4, "menu.hudLayout", hudLayoutControl(scope, close), "menu.hudLayout.info"),
			heading(scope, 5, "menu.section.loot"),
			row(
				scope,
				6,
				"menu.lootHideBelow",
				rarityChoice(
					scope,
					"lootHideBelow",
					"menu.off",
					{ Rarities.UNIQUE, Rarities.HEROIC, Rarities.LEGENDARY }
				)
			),
			-- audit przedmioty-lup 2026-12-15: only with the Auto-loot pass (without it the setting did nothing)
			scope:Hydrate(
				row(
					scope,
					7,
					"menu.lootAutoFrom",
					rarityChoice(
						scope,
						"lootAutoFrom",
						"menu.all",
						{ Rarities.UNIQUE, Rarities.HEROIC, Rarities.LEGENDARY, Rarities.MYTHIC }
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
				segmented(scope, "quality", "high", { "low", "medium", "high" }, "menu.quality")
			),
			row(scope, 2, "menu.decor", segmented(scope, "decor", "mid", { "low", "mid", "high" }, "menu.decor")),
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
		local mode = segmented(scope, "cameraMode", autoCamera, { "free", "top" }, "menu.cameraMode")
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
				choice(
					scope,
					"whispers",
					setting(scope, "whispers", "all"),
					{ "all", "friends" },
					{ "menu.whispers.all", "menu.whispers.friends" }
				)
			),
			-- 2026-12-15 pvp_pojedynek: who may challenge me to a duel (DuelService refuses the others)
			row(
				scope,
				2,
				"menu.duels",
				-- a list: "Friends and guild" is too long for a segment (uifit F8)
				choice(
					scope,
					"duels",
					setting(scope, "duels", "all"),
					{ "all", "friends", "none" },
					{ "menu.duels.all", "menu.duels.friends", "menu.duels.none" }
				),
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
				choice(
					scope,
					"tradeFrom",
					setting(scope, "tradeFrom", "all"),
					{ "all", "friends", "none" },
					{ "menu.tradeFrom.all", "menu.tradeFrom.friends", "menu.tradeFrom.none" }
				)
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
		table.insert(pages, page(scope, tab.id, selected, tabRows(scope, tab.id, close, extra)))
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
		-- the switch in the middle, the quiet reset at the right edge (UI review 2)
		Footer = scope:New("Frame")({
			Name = "Actions",
			Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeight),
			BackgroundTransparency = 1,
			[Children] = {
				Button(scope, {
					Name = "SwitchCharacter",
					AnchorPoint = Vector2.new(0.5, 0),
					Position = UDim2.fromScale(0.5, 0),
					Size = UDim2.fromOffset(200, Theme.Size.ButtonHeight),
					Text = Text.T(scope, "menu.switchCharacter"),
					Variant = "secondary",
					Disabled = busy,
					OnClick = switchCharacter,
				}),
				Button(scope, {
					Name = "ResetTab",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(200, Theme.Size.ButtonHeight),
					Text = Text.T(scope, "menu.reset"),
					Variant = "ghost",
					OnClick = resetTab,
				}),
			},
		}),
	}
end

return GameMenu
