--!strict
-- Options window (Esc / ≡, DESIGN §23): resume, switch character, language, effects and music volume,
-- damage numbers, effects quality, minimap mode, camera sensitivity, quick cast, confirmations and the
-- list of hotkeys. Every change is saved on the account through SetSetting / SetLanguage.
-- S121: "VIP" (the VIP window) and, with VIP, "Return to the city (VIP)" with its countdown under "Switch character".
-- S122: the Cloak of Luring switch with its time in the combat section (only while the account has cloak time).
-- Owner 2026-10-21 (too many detailed descriptions): the settings in sections with headings (Sound, Graphics and camera,
-- Combat, Interface); the rare ones (Loot and trade, Social, Hotkeys) folded; short row labels, what a setting does
-- behind the "i" next to its label (`<label>.info`, InfoTip).
-- UI plan phase 3: the settings are their own window ("settings", `Extra.Settings`). Owner 2026-12-09: the gear on the
-- HUD bar and Esc open it; "Switch character" and the VIP row head the settings.
-- UI plan E (owner 2026-11-10, "nic się nie zwija"): the settings groups are Sections saved on the account (Data/Folds/
-- Menu); the hotkeys are not shown on touch (no keyboard).
-- HUD R02 kontrolki (art/zespol/hud/kontrolki, P1-P3, P5): every setting uses the shared control of its kind instead of
-- a button that changes colour or cycles blind: on/off = Components/Toggle, 2-3 short options = Segmented, longer or
-- 4+ options = Select, a number = Slider with its value (sent once on release: SetSetting is limited to 2/s, DECYZJE
-- W28). A row is MinTouch (44) high, the label (two lines at most) with its (i) right after it, the control at the
-- right, a faint rule under it. A wide window (TWO_COLUMNS virtual px of content) lays the sections out in two columns
-- (Sound, Graphics, Interface | Combat, Loot, Social, Hotkeys); a narrow one in one. The reward code sits in a footer
-- under the list on PC (in the list on touch). Interface opens the "Układ HUD" mode (Screens/HudEditor).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Button = require(script.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local DamageNumbers = require(ReplicatedStorage.Shared.Data.DamageNumbers)
local DamageText = require(ReplicatedStorage.Shared.Logic.DamageText)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudEditor = require(script.Parent.HudEditor)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local KeybindData = require(ReplicatedStorage.Shared.Data.Keybinds)
local Keybinds = require(script.Parent.Parent.Keybinds)
local LanguageToggle = require(script.Parent.Parent.Components.LanguageToggle)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Lure = require(ReplicatedStorage.Shared.Logic.Lure)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Scale = require(script.Parent.Parent.Scale)
local Section = require(script.Parent.Parent.Components.Section)
local Segmented = require(script.Parent.Parent.Components.Segmented)
local Select = require(script.Parent.Parent.Components.Select)
local Slider = require(script.Parent.Parent.Components.Slider)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local TextCaps = require(ReplicatedStorage.Shared.Logic.TextCaps)
local TextInput = require(script.Parent.Parent.Components.TextInput)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local Toggle = require(script.Parent.Parent.Components.Toggle)
local Vip = require(ReplicatedStorage.Shared.Logic.Vip)

local Children, Out = Fusion.Children, Fusion.Out

type Scope = Fusion.Scope<typeof(Fusion)>

-- Fixed keys listed under the rebindable ones (S17).
local FIXED_KEYS = {
	{ "menu.keys.lmb", "menu.keys.attack" },
	{ "Esc", "menu.keys.close" },
}

-- R02: a settings row: MinTouch high (it grows only while a Select's list is open), label and (i) on the left, the
-- control on the right.
local ROW_H = Theme.Size.MinTouch
local ROW_PAD = Theme.Padding.Small
local LABEL_SIZE = Theme.TextSize.Small
local LABEL_FONT = Theme.Fonts.BodyMedium
-- the window's content width (virtual px) from which the sections stand in two columns (R02: the settings window of
-- WindowFrame's L size; M and the phones keep one column)
local TWO_COLUMNS = 820
local COLUMN_GAP = Theme.Padding.Large
-- the footer with the reward code (PC)
local FOOTER_H = Theme.Size.MinTouch + 2 * Theme.Padding.Small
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
-- the slider with its value box
local SLIDER_W = 200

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
local function row(
	scope: Scope,
	order: number,
	label: Fusion.UsedAs<string>,
	control: Instance,
	infoKey: string?
): Instance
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

-- 2-3 short options side by side; `keys` are `<prefix>.<value>` (each measured in every language).
local function segmented(scope: Scope, name: string, default: string, values: { string }, prefix: string): Instance
	local source = setting(scope, name, default)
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

-- A number setting on a slider over whole steps: the saved value times `factor` (volume 0..1 -> 0..100), `format`
-- writes the value box. Dragging moves only the slider; the release sends the setting once.
local function slider(
	scope: Scope,
	name: string,
	default: number,
	factor: number,
	min: number,
	max: number,
	format: (n: number) -> string,
	ticks: boolean?
): Instance
	local saved = setting(scope, name, default)
	local source = scope:Computed(function(use): any
		local value = use(saved)
		local n = if type(value) == "number" then value else default
		return math.clamp(math.floor(n * factor + 0.5), min, max)
	end)
	local shown = mirror(scope, source)
	return Slider(scope, {
		Value = shown,
		Min = min,
		Max = max,
		ShowValue = true,
		Ticks = ticks,
		Format = format,
		Size = UDim2.fromOffset(SLIDER_W, Theme.Size.MinTouch),
		OnChange = function(n: number)
			shown:set(n)
		end,
		OnRelease = function(n: number)
			if n / factor ~= Fusion.peek(saved) then
				send(scope, name, n / factor, shown, source)
			end
		end,
	})
end

local function percent(n: number): string
	return `{n}%`
end

-- 0.2..3 in tenths: "1,0×" (pl) / "1.0×"
local function times(n: number): string
	local text = string.format("%.1f×", n / 10)
	return if Fusion.peek(Text.Lang) == "pl" then (string.gsub(text, "%.", ",")) else text
end

-- Reward code field (S17): the reward is mailed to the active character. R02: no label (the placeholder says it), the
-- field and "Redeem" in one line, in the PC footer or as the touch list's last row.
local function codeRow(scope: Scope, props: { LayoutOrder: number?, Visible: Fusion.UsedAs<boolean>? }): Instance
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
	local redeemW = buttonWidth({ "codes.redeem" }, 110)
	return scope:New("Frame")({
		Name = "Code",
		LayoutOrder = props.LayoutOrder,
		Visible = props.Visible,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		[Children] = {
			TextInput(scope, {
				Text = code,
				Placeholder = Text.T(scope, "codes.placeholder"),
				MaxLength = 24,
				Counter = true,
				Size = UDim2.new(1, -(redeemW + Theme.Padding.Small), 0, Theme.Size.MinTouch),
				OnSubmit = function()
					redeem()
				end,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(redeemW, Theme.Size.MinTouch),
				Variant = "primary",
				Text = Text.T(scope, "codes.redeem"),
				Disabled = scope:Computed(function(use): boolean
					return use(busy) or use(code) == ""
				end),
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

-- S121: what the menu may open (ScreenController passes WindowManager.Open); UI plan phase 1: the tiles.
export type Extra = { OpenWindow: ((id: string) -> ())?, Settings: boolean? }

-- S121: "Return to the city (VIP)" only with VIP (disabled with the countdown or in town); UI plan phase 1: the "VIP"
-- button beside it is a tile now.
local function vipRow(scope: Scope, close: () -> ()): Instance
	local active = State.Value({ "vip", "active" })
	local vipState = State.Value({ "account", "vip" })
	local map = State.Value({ "character", "location", "map" })
	local now = scope:Value(Clock.now())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(1)
			if alive then
				now:set(Clock.now())
			end
		end
	end)
	local left = scope:Computed(function(use): number
		return Vip.recallLeft(use(vipState), use(now))
	end)
	local isVip = scope:Computed(function(use): boolean
		return use(active) == true
	end)
	return scope:New("Frame")({
		LayoutOrder = 2,
		BackgroundTransparency = 1,
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		Visible = isVip,
		[Children] = {
			Button(scope, {
				Size = UDim2.fromScale(1, 1),
				Variant = "secondary",
				Disabled = scope:Computed(function(use): boolean
					return use(left) > 0 or use(map) == Config.StartingMap
				end),
				Text = scope:Computed(function(use): string
					local wait = use(left)
					if wait > 0 then
						return `{Text.get(use, "menu.vipRecall")} · {Time.format(wait)}`
					end
					return Text.get(use, "menu.vipRecall")
				end),
				OnClick = function()
					task.spawn(function()
						local ok, err, args = Net.Invoke("VipRecall")
						if ok then
							Sounds.play("levelUp")
							close()
						else
							Sounds.play("error")
							local resolved = if type(args) == "table" then args else nil
							Toast.push(Text.now(err or "error.internal", resolved), "error")
						end
					end)
				end,
			}),
		},
	})
end

-- S122: the Cloak of Luring row at the top of the combat section, only while the account has cloak time (no dead
-- switch). R02: a Toggle; the label carries the time left.
local function lureRow(scope: Scope): Instance
	local lure = State.Value({ "account", "lure" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(1)
			if alive then
				now:set(Workspace:GetServerTimeNow())
			end
		end
	end)
	local left = scope:Computed(function(use): number
		local state = use(lure)
		return Lure.left(if type(state) == "table" then state else nil, use(now))
	end)
	local on = scope:Computed(function(use): any
		local state = use(lure)
		return type(state) == "table" and state.on == true
	end)
	local shown = mirror(scope, on)
	local frame = row(
		scope,
		0,
		scope:Computed(function(use): string
			local key, args = Lure.timeKey(use(left))
			return Text.get(use, "menu.lure", { time = Text.get(use, key, args) })
		end),
		Toggle(scope, {
			Value = shown,
			Label = "",
			Size = UDim2.fromOffset(Theme.Size.ToggleWidth + 2 * Theme.Padding.Small, Theme.Size.MinTouch),
			OnChange = function(wanted: boolean)
				task.spawn(function()
					local ok, err = Net.Invoke("LureToggle", wanted)
					if ok then
						Sounds.play("levelUp")
					else
						shown:set(Fusion.peek(on))
						NetCall.fail(err)
					end
				end)
			end,
		})
	)
	local frameAny: any = frame
	frameAny.Visible = scope:Computed(function(use): boolean
		return use(left) > 0
	end)
	return frame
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
				Variant = "primary",
				Text = Text.T(scope, "menu.hudLayout.open"),
				OnClick = function()
					close()
					HudEditor.open()
				end,
			}),
		},
	})
end

-- A column of sections (two side by side in a wide window, one under the other in a narrow one).
local function column(scope: Scope, order: number, wide: Fusion.Computed<boolean>, sections: { Instance }): Instance
	return scope:New("Frame")({
		Name = `Column{order}`,
		LayoutOrder = order,
		BackgroundTransparency = 1,
		Size = scope:Computed(function(use): UDim2
			return if use(wide) then UDim2.new(0.5, -COLUMN_GAP / 2, 0, 0) else UDim2.fromScale(1, 0)
		end),
		AutomaticSize = Enum.AutomaticSize.Y,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			sections :: any,
		},
	})
end

local function GameMenu(scope: Scope, close: () -> (), _extra: Extra?): Fusion.Child
	local busy = scope:Value(false)
	local dataMock = State.Value({ "session", "dataMock" })
	local width = scope:Value(Vector2.zero)
	local wide = scope:Computed(function(use): boolean
		local scale = math.max(use(Scale.Value), 0.01)
		return (use(width) :: Vector2).X / scale >= TWO_COLUMNS
	end)
	local footer = scope:Computed(function(use): boolean
		return not use(Device.Touch)
	end)

	local function switchCharacter()
		if Fusion.peek(busy) then
			return
		end
		busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke("SwitchCharacter")
			busy:set(false)
			if ok then
				close()
			else
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	-- Rebinding (S17): one row per action, click the key then press the new one.
	local hotkeyRows = {}
	local order = 0
	for _, action in KeybindData.actions do
		order += 1
		local capturing = scope:Computed(function(use): boolean
			return use(Keybinds.Capturing) == action.id
		end)
		local label = Keybinds.Label(scope, action.id)
		table.insert(
			hotkeyRows,
			scope:New("Frame")({
				LayoutOrder = order,
				-- review 2026-11-11: PC's button height (the section is hidden on touch, UI-ZASADY §7)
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
	for _, entry in FIXED_KEYS do
		order += 1
		table.insert(
			hotkeyRows,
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
	order += 1
	-- owner 2026-10-21: one short line, Esc and the swap behind the "i"
	table.insert(
		hotkeyRows,
		scope:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("TextLabel")({
					Size = UDim2.new(1, -32, 0, 0),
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
	order += 1
	table.insert(
		hotkeyRows,
		Button(scope, {
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeight),
			Variant = "ghost",
			Text = Text.T(scope, "keys.resetAll"),
			OnClick = function()
				task.spawn(function()
					Net.Invoke("SetKeybind", "*", nil)
				end)
			end,
		})
	)

	local switchW = buttonWidth({ "menu.switchCharacter" }, 150)

	-- left column: what most players change (sound, graphics) and the interface
	local left = {
		Section.new(scope, {
			Id = "setSound",
			Name = "menu.section.sound",
			LayoutOrder = 1,
			Title = Text.T(scope, "menu.section.sound"),
			Padding = 0,
			Children = {
				row(scope, 1, Text.T(scope, "menu.volume"), slider(scope, "volume", 0.8, 100, 0, 100, percent, true)),
				row(
					scope,
					2,
					Text.T(scope, "menu.musicVolume"),
					slider(scope, "musicVolume", 0.6, 100, 0, 100, percent, true)
				),
				row(
					scope,
					3,
					Text.T(scope, "menu.ambientVolume"),
					slider(scope, "ambientVolume", 0.7, 100, 0, 100, percent, true)
				),
			},
		}),
		Section.new(scope, {
			Id = "setGraphics",
			Name = "menu.section.graphics",
			LayoutOrder = 2,
			Title = Text.T(scope, "menu.section.graphics"),
			Padding = 0,
			Children = {
				-- W01: three graphics levels (Config.Graphics) and the camera mode (CameraController)
				row(
					scope,
					1,
					Text.T(scope, "menu.quality"),
					segmented(scope, "quality", "high", { "low", "medium", "high" }, "menu.quality")
				),
				row(
					scope,
					2,
					Text.T(scope, "menu.decor"),
					segmented(scope, "decor", "mid", { "low", "mid", "high" }, "menu.decor")
				),
				row(
					scope,
					3,
					Text.T(scope, "menu.cameraMode"),
					segmented(scope, "cameraMode", "free", { "free", "top" }, "menu.cameraMode")
				),
				row(scope, 4, Text.T(scope, "menu.cameraSens"), slider(scope, "cameraSens", 1, 10, 2, 30, times)),
				row(
					scope,
					5,
					Text.T(scope, "menu.shake"),
					slider(scope, "shake", 1, 100, 0, 100, percent, true),
					"menu.shake.info"
				),
				row(scope, 6, Text.T(scope, "menu.minimapRotate"), toggle(scope, "minimapRotate", false)),
			},
		}),
		Section.new(scope, {
			Id = "setUi",
			Name = "menu.section.interface",
			LayoutOrder = 3,
			Title = Text.T(scope, "menu.section.interface"),
			Padding = 0,
			Children = {
				-- HUD R02: the layout mode; S156: the moved and sized HUD elements back to their places
				row(
					scope,
					1,
					Text.T(scope, "menu.hudLayout"),
					hudLayoutControl(scope, close),
					"menu.hudLayout.editInfo"
				),
				row(scope, 2, Text.T(scope, "menu.betterItem"), toggle(scope, "betterItem", true)),
				-- S101b: NPC comments during quests
				row(scope, 3, Text.T(scope, "menu.barks"), toggle(scope, "barks", true)),
				-- S151: achievement toasts
				row(scope, 4, Text.T(scope, "menu.achToasts"), toggle(scope, "achToasts", true), "menu.achToasts.info"),
				row(scope, 5, Text.T(scope, "menu.mapCloseOnWalk"), toggle(scope, "mapCloseOnWalk", true)),
			},
		}),
	}

	-- right column: combat, then the rare ones folded
	local right = {
		Section.new(scope, {
			Id = "setCombat",
			Name = "menu.section.combat",
			LayoutOrder = 1,
			Title = Text.T(scope, "menu.section.combat"),
			Padding = 0,
			Children = {
				lureRow(scope), -- S122 (order 0: only while the account has cloak time)
				row(
					scope,
					1,
					Text.T(scope, "menu.quickCast"),
					toggle(scope, "quickCast", false),
					"menu.quickCast.info"
				),
				row(
					scope,
					2,
					Text.T(scope, "menu.autoTarget"),
					toggle(scope, "autoTarget", true),
					"menu.autoTarget.info"
				),
				row(scope, 3, Text.T(scope, "menu.groupRings"), toggle(scope, "groupRings", true)),
				row(scope, 4, Text.T(scope, "menu.damageNumbers"), damageNumbers(scope)),
				-- S134f: low health vignette and heartbeat; the after-fight card
				row(scope, 5, Text.T(scope, "menu.lowHpWarn"), toggle(scope, "lowHpWarn", true), "menu.lowHpWarn.info"),
				row(scope, 6, Text.T(scope, "menu.fightCard"), toggle(scope, "fightCard", true), "menu.fightCard.info"),
				-- owner 2026-12-09: walking with a left click on the ground
				row(scope, 7, Text.T(scope, "menu.clickMove"), toggle(scope, "clickMove", true), "menu.clickMove.info"),
			},
		}),
		Section.new(scope, {
			Id = "setLoot",
			Name = "menu.section.loot",
			LayoutOrder = 2,
			Title = Text.T(scope, "menu.section.loot"),
			Padding = 0,
			Children = {
				row(
					scope,
					1,
					Text.T(scope, "menu.lootHideBelow"),
					rarityChoice(
						scope,
						"lootHideBelow",
						"menu.off",
						{ Rarities.UNIQUE, Rarities.HEROIC, Rarities.LEGENDARY }
					)
				),
				row(
					scope,
					2,
					Text.T(scope, "menu.lootAutoFrom"),
					rarityChoice(
						scope,
						"lootAutoFrom",
						"menu.all",
						{ Rarities.UNIQUE, Rarities.HEROIC, Rarities.LEGENDARY, Rarities.MYTHIC }
					)
				),
				row(scope, 3, Text.T(scope, "menu.bindConfirm"), toggle(scope, "bindConfirm", true)),
				row(scope, 4, Text.T(scope, "menu.sellConfirm"), toggle(scope, "sellConfirm", true)),
			},
		}),
		Section.new(scope, {
			Id = "setSocial",
			Name = "menu.section.social",
			LayoutOrder = 3,
			Title = Text.T(scope, "menu.section.social"),
			Padding = 0,
			Children = {
				-- S133: who may whisper, and the "<name> is in the game" toast
				row(
					scope,
					1,
					Text.T(scope, "menu.whispers"),
					choice(
						scope,
						"whispers",
						setting(scope, "whispers", "all"),
						{ "all", "friends" },
						{ "menu.whispers.all", "menu.whispers.friends" }
					)
				),
				row(scope, 2, Text.T(scope, "menu.friendAlerts"), toggle(scope, "friendAlerts", true)),
				-- S150: appear offline and who may join my server (FriendService writes the presence entry by them)
				row(
					scope,
					3,
					Text.T(scope, "menu.appearOffline"),
					toggle(scope, "appearOffline", false),
					"menu.appearOffline.info"
				),
				row(
					scope,
					4,
					Text.T(scope, "menu.friendJoin"),
					segmented(scope, "friendJoin", "friends", { "friends", "none" }, "menu.friendJoin")
				),
				-- S132: the server writes the setting and changes the look
				row(
					scope,
					5,
					Text.T(scope, "menu.robloxAvatar"),
					toggle(scope, "robloxAvatar", false),
					"menu.robloxAvatar.hint"
				),
			},
		}),
		Section.new(scope, {
			Id = "setKeys",
			Name = "menu.hotkeys",
			LayoutOrder = 4,
			Title = Text.T(scope, "menu.hotkeys"),
			-- owner 2026-11-10: no keyboard on touch
			Visible = scope:Computed(function(use): boolean
				return not use(Device.Touch)
			end),
			Children = {
				scope:New("Frame")({
					LayoutOrder = 1,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 4),
						}),
						hotkeyRows :: any,
					},
				}),
			},
		}),
	}

	return scope:New("Frame")({
		Name = "Settings",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("ScrollingFrame")({
				Name = "List",
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 1, if use(footer) then -FOOTER_H else 0)
				end),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				[Out("AbsoluteSize")] = width,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						Padding = UDim.new(0, Theme.Padding.Small),
					}),
					-- the scroll bar's room, and room for the buttons' and sections' frames at the edges
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, Theme.Stroke.Room),
						PaddingBottom = UDim.new(0, Theme.Stroke.Room),
						PaddingLeft = UDim.new(0, Theme.Stroke.Room),
						PaddingRight = UDim.new(0, 10),
					}),
					-- Owner 2026-12-09 ("menu to powinny być po prostu ustawienia"): the character switch and the VIP
					-- return to the city head this window; R02: the language beside the switch, in one line
					scope:New("Frame")({
						Name = "Head",
						LayoutOrder = 1,
						BackgroundTransparency = 1,
						Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
						[Children] = {
							scope:New("TextLabel")({
								BackgroundTransparency = 1,
								Position = UDim2.fromOffset(ROW_PAD, 0),
								Size = scope:Computed(function(use): UDim2
									local text = Text.get(use, "menu.language")
									return UDim2.new(0, TextMeasure.width(use, text, LABEL_FONT, LABEL_SIZE), 1, 0)
								end),
								Text = Text.T(scope, "menu.language"),
								FontFace = LABEL_FONT,
								TextSize = LABEL_SIZE,
								TextColor3 = Theme.Paper.Text,
								TextXAlignment = Enum.TextXAlignment.Left,
							}),
							LanguageToggle(scope, {
								Position = scope:Computed(function(use): UDim2
									local text = Text.get(use, "menu.language")
									local labelW = TextMeasure.width(use, text, LABEL_FONT, LABEL_SIZE)
									return UDim2.fromOffset(ROW_PAD + labelW + Theme.Padding.Medium, 0)
								end),
							}),
							Button(scope, {
								AnchorPoint = Vector2.new(1, 0),
								Position = UDim2.fromScale(1, 0),
								Size = UDim2.fromOffset(switchW, Theme.Size.MinTouch),
								Text = Text.T(scope, "menu.switchCharacter"),
								Variant = "secondary",
								Disabled = busy,
								OnClick = switchCharacter,
							}),
						},
					}),
					vipRow(scope, close),
					scope:New("Frame")({
						Name = "Columns",
						LayoutOrder = 3,
						BackgroundTransparency = 1,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						[Children] = {
							scope:New("UIListLayout")({
								SortOrder = Enum.SortOrder.LayoutOrder,
								FillDirection = scope:Computed(function(use): Enum.FillDirection
									return if use(wide)
										then Enum.FillDirection.Horizontal
										else Enum.FillDirection.Vertical
								end),
								Padding = scope:Computed(function(use): UDim
									return UDim.new(0, if use(wide) then COLUMN_GAP else Theme.Padding.Small)
								end),
							}),
							column(scope, 1, wide, left),
							column(scope, 2, wide, right),
						},
					}),
					-- touch: the reward code as the list's last row (no footer)
					codeRow(scope, {
						LayoutOrder = 4,
						Visible = scope:Computed(function(use): boolean
							return not use(footer)
						end),
					}),
					scope:New("TextLabel")({
						Name = "MockWarning",
						LayoutOrder = 5,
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
				},
			}),
			-- PC: the reward code in a footer under the list, with a rule above it
			scope:New("Frame")({
				Name = "Footer",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, FOOTER_H),
				BackgroundTransparency = 1,
				Visible = footer,
				[Children] = {
					scope:New("Frame")({
						Name = "Rule",
						Size = UDim2.new(1, 0, 0, 1),
						BackgroundColor3 = Theme.Paper.Rule,
						BorderSizePixel = 0,
					}),
					scope:New("Frame")({
						Name = "Code",
						AnchorPoint = Vector2.new(0, 1),
						Position = UDim2.new(0, Theme.Stroke.Room, 1, -Theme.Padding.Tiny),
						Size = UDim2.new(0.5, 0, 0, Theme.Size.MinTouch),
						BackgroundTransparency = 1,
						[Children] = codeRow(scope, {}),
					}),
				},
			}),
		},
	})
end

return GameMenu
