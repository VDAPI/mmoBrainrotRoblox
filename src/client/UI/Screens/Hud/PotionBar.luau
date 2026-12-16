--!strict
-- Potion bar (DESIGN §9): walka-E / audit R01 (mikstury P1, owner 2026-12-15) two slots, health (Z) and the class
-- resource (X: mana or energy by Data/Classes.resource, the bar slot of that resource), showing the potion the slot
-- drinks now, how many of its kind are left and the cooldown (Logic/Potions.interval of the character level).
-- walka-E: a drink flashes its slot (a small "A" when Auto Potions drank it, UI/PotionFeedback), the count turns
-- yellow under LOW_COUNT, a slot whose pool is full is dimmed (it still drinks), and the health slot's edge pulses red
-- while the low health warning is on (Logic/LowHp) and the potion is ready. Click / tap drinks; drop a potion
-- from the backpack to assign it; right-click (or long-press on touch) opens a picker with the qualities you carry.
-- S122: the Elixir of Wholeness fits every slot (Logic/Potions.fitsSlot); its slot shows the saved elixir cooldown
-- (character.fullElixir.readyAt, os.time = server time), "0/10" once today's limit is used up, no quality numeral.
-- Owner 2026-11-10 (a potion drunk at full is used up): only a plain tap or click drinks. The release of a long press
-- (tooltip, picker) and of the press that dropped a potion here does not, and a tap or click (however slow) on a slot
-- whose picker is open closes it (Logic/PotionPress).
-- Owner 2026-11-10 ("too much text"; UI plan package A, no keys or mouse buttons in a HUD line): the tooltip names the
-- potion (an empty slot its kind; the elixir in one line "Elixir of Wholeness · in 2:30 · today 3/10"); the key is on
-- the slot's plaque, and on PC the right button's picker is the tooltip's details.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.Parent.Device)
local DragDrop = require(script.Parent.Parent.Parent.DragDrop)
local FullElixir = require(ReplicatedStorage.Shared.Logic.FullElixir)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Parent.Motion)
local Keybinds = require(script.Parent.Parent.Parent.Keybinds)
local IconState = require(script.Parent.Parent.Parent.IconState)
local ItemIcon = require(script.Parent.Parent.Parent.Components.ItemIcon)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LowHp = require(ReplicatedStorage.Shared.Logic.LowHp)
local PotionFeedback = require(script.Parent.Parent.Parent.PotionFeedback)
local PotionPress = require(ReplicatedStorage.Shared.Logic.PotionPress)
local Potions = require(ReplicatedStorage.Shared.Logic.Potions)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	LayoutOrder: number?,
	Use: (kind: string) -> (),
	Assign: (kind: string, itemId: string?) -> (),
}

local SIZE = 56
local ROMAN = { "I", "II", "III", "IV", "V" }
local LOW_COUNT = 10 -- walka-E: the count turns yellow under this many potions
local FLASH = 0.45 -- walka-E: seconds of a drink's flash on the slot
local AUTO_SHOWN = 1.2 -- walka-E: seconds the "A" of Auto Potions stays on the slot
local CALL_PERIOD = 0.6 -- walka-E: one half of the health slot's red pulse (s)

-- walka-E: the second slot is the class resource's (mana or energy, Data/Classes.resource)
local SLOTS: { string } = { "hp", "res" }
local COLORS: { [string]: Color3 } = {
	hp = Theme.Resource.Hp,
	mana = Theme.Resource.Mana,
	energy = Theme.Resource.Energy,
}
local MAX_OF: { [string]: string } = { hp = "maxHp", mana = "maxMana", energy = "maxEnergy" }

local function numberOf(v: any): number
	return if type(v) == "number" then v else 0
end

-- walka-E: the slot's edge: brass, or a red pulse (a looped tween, only while `calling`) on the health slot.
local function callStroke(scope: Scope, calling: Fusion.Computed<boolean>): Instance
	local stroke = scope:New("UIStroke")({
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
		Thickness = scope:Computed(function(use): number
			return if use(calling) then Theme.Stroke.Normal + 1 else Theme.Stroke.Normal
		end),
		Color = scope:Computed(function(use): Color3
			return if use(calling) then Theme.Resource.Hp else Theme.Brass.Line
		end),
	}) :: UIStroke
	local tween: Tween? = nil
	local function update()
		if tween then
			tween:Cancel()
			tween = nil
		end
		stroke.Transparency = 0
		if Fusion.peek(calling) then
			local t = TweenService:Create(
				stroke,
				TweenInfo.new(CALL_PERIOD, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
				{ Transparency = 0.7 }
			)
			t:Play()
			tween = t
		end
	end
	update()
	scope:Observer(calling):onChange(update)
	table.insert(scope, function()
		if tween then
			tween:Cancel()
		end
	end)
	return stroke
end

-- The bar's slots on screen (life and the class resource); Logic/HudZones.ACTION_BAR.potions is the same number.
local SHOWN = 2

local function PotionBar(scope: Scope, props: Props): Instance
	local inventory = State.Value({ "character", "inventory" })
	local potionBar = State.Value({ "character", "potionBar" })
	local cooldowns = State.Value({ "potions" })
	local level = State.Value({ "character", "level" })
	local elixir = State.Value({ "character", "fullElixir" }) -- S122
	local classId = State.Value({ "character", "class" })
	local derived = State.Value({ "derived", "values" })
	local pools: { [string]: any } = {
		hp = State.Value({ "character", "hp" }),
		mana = State.Value({ "character", "mana" }),
		energy = State.Value({ "character", "energy" }),
	}
	local now = scope:Value(Workspace:GetServerTimeNow())
	local picker = scope:Value(nil :: string?)
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	-- walka-E: the class resource of the second slot
	local resKind = scope:Computed(function(use): string
		local def = Classes.get(use(classId) or "")
		return if def and def.resource == "energy" then "energy" else "mana"
	end)
	-- walka-E: the low health warning (the same hysteresis as the vignette and the HP bar's breath)
	local lowHp = scope:Value(false)
	local function updateLow()
		local values = Fusion.peek(derived)
		local maxHp = if type(values) == "table" then numberOf(values.maxHp) else 0
		lowHp:set((LowHp.state(numberOf(Fusion.peek(pools.hp)), maxHp, Fusion.peek(lowHp), Config.LowHp)))
	end
	updateLow()
	scope:Observer(pools.hp):onChange(updateLow)
	scope:Observer(derived):onChange(updateLow)

	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			local t = Workspace:GetServerTimeNow()
			-- S122: also while the elixir recovers, and every few seconds after it was used today (the UTC day
			-- may reset the "0/10" mark)
			local e = Fusion.peek(elixir)
			local recovering = type(e) == "table" and FullElixir.readyIn(e, t) > 0
			local usedToday = type(e) == "table" and (e.used or 0) > 0 and t - Fusion.peek(now) >= 5
			if Fusion.peek(cooldowns) ~= nil or recovering or usedToday then
				now:set(t)
			end
		end)
	)

	local function count(inv: any, itemId: string?): number
		if not itemId or type(inv) ~= "table" then
			return 0
		end
		local n = 0
		for _, item in inv do
			if item.id == itemId then
				n += item.n
			end
		end
		return n
	end

	local slots = {}
	for index, slotKind in SLOTS do
		-- walka-E: the bar slot ("hp", "mana" or "energy") this slot stands for now
		local kindOf = scope:Computed(function(use): string
			return if slotKind == "hp" then "hp" else use(resKind)
		end)
		local color = scope:Computed(function(use): Color3
			return COLORS[use(kindOf)] or Theme.Resource.Hp
		end)
		-- Audit R01 (mikstury P2): the potion the slot drinks now: its own while carried, else the quality it falls
		-- back to (Logic/Potions.fallback, as PotionService), so the slot never shows 0 with potions in the backpack
		local assigned = scope:Computed(function(use): string?
			local bar = use(potionBar)
			local kind = use(kindOf)
			local own = if type(bar) == "table" then bar[kind] else nil
			local def = own and Items.get(own)
			local inv = use(inventory)
			if (def and def.use and def.use.kind == "fullElixir") or count(inv, own) > 0 then
				return own
			end
			return Potions.fallback(own, kind, use(level) or 1, function(id: string): boolean
				return count(inv, id) > 0
			end) or own
		end)
		local amount = scope:Computed(function(use): number
			return count(use(inventory), use(assigned))
		end)
		local assignedDef = scope:Computed(function(use): Items.ItemDef?
			local id = use(assigned)
			return if id then Items.get(id) else nil
		end)
		local showArt = scope:Computed(function(use): boolean
			return IconState.picture(use, use(assignedDef)) ~= nil
		end)
		local isElixir = scope:Computed(function(use): boolean
			local def = use(assignedDef)
			return def ~= nil and def.use ~= nil and def.use.kind == "fullElixir"
		end)
		local cooldown = scope:Computed(function(use): number
			if use(isElixir) then
				-- S122: the saved elixir cooldown (os.time on the server = Roblox server time here)
				return math.clamp(FullElixir.readyIn(use(elixir), use(now)) / Config.FullElixir.cooldown, 0, 1)
			end
			local c = use(cooldowns)
			local ready = if type(c) == "table" then c[use(kindOf)] else nil
			if not ready then
				return 0
			end
			-- S54: the interval grows with the character level (Logic/Potions, same function as the server).
			return math.clamp((ready - use(now)) / Potions.interval(use(level) or 1), 0, 1)
		end)
		-- walka-E: the pool is full (the slot dims; a press still drinks, owner 2026-11-10)
		local full = scope:Computed(function(use): boolean
			local kind = use(kindOf)
			local values = use(derived)
			local max = if type(values) == "table" then numberOf(values[MAX_OF[kind]]) else 0
			return max > 0 and numberOf(use(pools[kind])) >= max - 0.5
		end)
		-- walka-E: the health slot calls while health is low and the potion is ready
		local calling = scope:Computed(function(use): boolean
			return slotKind == "hp" and use(lowHp) and use(amount) > 0 and use(cooldown) <= 0
		end)
		-- walka-E: a drink's flash (the veil's transparency jumps down and tweens back) and Auto Potions' "A"
		local flash = scope:Value(1)
		local flashShown = scope:Tween(flash, TweenInfo.new(FLASH, Enum.EasingStyle.Quad, Enum.EasingDirection.Out))
		local autoShown = scope:Value(false)
		local autoToken = 0
		table.insert(
			scope,
			PotionFeedback.Drunk:Connect(function(resource: string, _restored: number, auto: boolean)
				if not alive or resource ~= Fusion.peek(kindOf) then
					return
				end
				flash:set(0.2)
				task.delay(0.05, function()
					if alive then
						flash:set(1)
					end
				end)
				if auto then
					autoToken += 1
					local mine = autoToken
					autoShown:set(true)
					task.delay(AUTO_SHOWN, function()
						if alive and mine == autoToken then
							autoShown:set(false)
						end
					end)
				end
			end)
		)
		local pressToken = 0
		-- walka-E: the second slot's drop id names the class resource through ItemController's parse ("pot:res")
		local slotId = `pot:{slotKind}`
		-- Owner 2026-11-10: the press now on the slot (touch or left button), for what its release does. Kept until
		-- Activated reads it: InputEnded may come first, and the next press replaces it.
		local press: { at: number, pickerOpen: boolean, touch: boolean }? = nil

		local slot = scope:New("TextButton")({
			Name = `Potion_{slotKind}`,
			LayoutOrder = index,
			Size = UDim2.fromOffset(SIZE, SIZE),
			AutoButtonColor = false,
			BackgroundColor3 = Theme.Iron.Raised, -- S136: the iron slot
			BackgroundTransparency = Theme.HudAlpha,
			Text = "",
			[OnEvent("Activated")] = function()
				local p = press
				press = nil
				local action = PotionPress.release({
					heldFor = if p then os.clock() - p.at else 0,
					dropped = DragDrop.PressDropped(slotId),
					pickerOpen = if p then p.pickerOpen else Fusion.peek(picker) == Fusion.peek(kindOf),
					touch = if p then p.touch else false,
				})
				if action == "drink" then
					props.Use(Fusion.peek(kindOf))
				elseif action == "close" then
					picker:set(nil)
				end
			end,
			[OnEvent("MouseButton2Click")] = function()
				local kind = Fusion.peek(kindOf)
				picker:set(if Fusion.peek(picker) == kind then nil else kind)
			end,
			[OnEvent("InputBegan")] = function(input: InputObject)
				local inputType = input.UserInputType
				if inputType ~= Enum.UserInputType.Touch and inputType ~= Enum.UserInputType.MouseButton1 then
					return
				end
				-- after the check above: a `touch` narrowed by it would not type as the press's boolean
				local touch = inputType == Enum.UserInputType.Touch
				-- the picker as the press found it (the touch hold below opens it during the press), and the device: a
				-- slow click closes an open picker, a held finger keeps it
				press = { at = os.clock(), pickerOpen = Fusion.peek(picker) == Fusion.peek(kindOf), touch = touch }
				if touch then
					pressToken += 1
					local token = pressToken
					task.delay(PotionPress.PICKER_HOLD, function()
						if token == pressToken then
							picker:set(Fusion.peek(kindOf))
						end
					end)
				end
			end,
			[OnEvent("InputEnded")] = function(input: InputObject)
				if input.UserInputType == Enum.UserInputType.Touch then
					pressToken += 1
				end
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				callStroke(scope, calling),
				-- walka-E: the drink's flash in the potion's colour, over the picture and under the cooldown
				scope:New("Frame")({
					Name = "Flash",
					Size = UDim2.fromScale(1, 1),
					BackgroundColor3 = color,
					BackgroundTransparency = flashShown,
					ZIndex = 2,
					[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				}),
				-- walka-E: Auto Potions drank this one
				scope:New("TextLabel")({
					Name = "Auto",
					AnchorPoint = Vector2.new(0, 1),
					Position = UDim2.new(0, 3, 1, -1),
					Size = UDim2.fromOffset(16, 16),
					BackgroundColor3 = Theme.Iron.Sunken,
					BackgroundTransparency = Theme.BadgeAlpha,
					Text = "A",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Brass.Bright,
					Visible = autoShown,
					ZIndex = 4,
					[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				}),
				-- S35: the assigned potion's picture (size and colour from its data) while the atlases are loaded.
				ItemIcon(scope, {
					Def = assignedDef,
					Size = UDim2.fromScale(0.8, 0.8),
					Transparency = scope:Computed(function(use): number
						return if use(amount) <= 0 then 0.6 elseif use(full) then 0.45 else 0
					end),
					Visible = showArt,
				}),
				-- S119: without the potion's own picture, the empty-flask silhouette in the potion colour once loaded.
				ArtIcon(scope, {
					Name = "Icon",
					Key = UiArt.hud("potion_empty"),
					Glyph = "⚗",
					GlyphColor = color,
					ImageScale = 0.6,
					Size = UDim2.fromScale(1, 1),
					Visible = scope:Computed(function(use): boolean
						return not use(showArt)
					end),
					Transparency = scope:Computed(function(use): number
						return if use(amount) <= 0 then 0.7 elseif use(full) then 0.5 else 0
					end),
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Title },
				}),
				scope:New("TextLabel")({
					Name = "Quality",
					Position = UDim2.fromOffset(4, 2),
					Size = UDim2.fromOffset(20, 14),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local id = use(assigned)
						local def = id and Items.get(id)
						if use(isElixir) then
							-- S122: no quality numeral; "0/10" once today's limit is used up
							local left = FullElixir.leftToday(use(elixir), use(now))
							return if left <= 0 then `0/{Config.FullElixir.dailyLimit}` else ""
						end
						return if def and def.tier then ROMAN[def.tier] or "" else ""
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Iron.Text,
					TextStrokeTransparency = 0.2,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				scope:New("TextLabel")({
					Name = "Count",
					AnchorPoint = Vector2.new(1, 1),
					Position = UDim2.new(1, -3, 1, -1),
					Size = UDim2.fromOffset(40, 16),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						return tostring(use(amount))
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					-- walka-E: few potions left
					TextColor3 = scope:Computed(function(use): Color3
						return if use(amount) < LOW_COUNT then Theme.Resource.Energy else Theme.Iron.Text
					end),
					TextStrokeTransparency = 0.2,
					TextXAlignment = Enum.TextXAlignment.Right,
				}),
				scope:New("TextLabel")({
					Name = "Key",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -4, 0, 2),
					Size = UDim2.fromOffset(16, 16),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundColor3 = Theme.Iron.Sunken, -- S136: the key on a plaque
					BackgroundTransparency = Theme.BadgeAlpha,
					-- owner 2026-12-11: mana and energy share one key (the class resource potion)
					Text = Keybinds.Label(scope, if slotKind == "hp" then "potion_hp" else "potion_mana"),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Iron.Text,
				}),
				-- Cooldown sweep (fills from the bottom)
				scope:New("Frame")({
					Name = "Cooldown",
					AnchorPoint = Vector2.new(0, 1),
					Position = UDim2.fromScale(0, 1),
					Size = scope:Computed(function(use): UDim2
						return UDim2.fromScale(1, use(cooldown))
					end),
					BackgroundColor3 = Theme.Shade,
					BackgroundTransparency = 0.45,
					ZIndex = 3,
					[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				}),
			},
		})
		Motion.feedback(scope, slot :: GuiButton, Theme.Corner.Small) -- W28: hover sheen and a sink while held
		DragDrop.register(scope, slot :: GuiObject, slotId)
		Tooltip.attach(
			scope,
			slot :: GuiObject,
			scope:Computed(function(use): string
				local id = use(assigned)
				if id and use(isElixir) then
					-- S122: cooldown and uses left today, on the name's line (a HUD tooltip is one line)
					local state = use(elixir)
					local t = use(now)
					local wait = FullElixir.readyIn(state, t)
					local time = if wait > 0
						then Text.get(use, "fullElixir.wait", { time = Time.format(wait) })
						else Text.get(use, "fullElixir.ready")
					return `{ItemText.get(use, id)} · {Text.get(use, "fullElixir.slot", {
						time = time,
						left = FullElixir.leftToday(state, t),
						max = Config.FullElixir.dailyLimit,
					})}`
				end
				return if id then ItemText.get(use, id) else Text.get(use, `potion.slot.{use(kindOf)}`)
			end),
			scope:Computed(function(use): string
				return if use(Device.Touch) then "" else Text.get(use, "potion.pick.hint")
			end)
		)
		table.insert(slots, slot)
	end

	-- Picker: the potion qualities of the opened kind found in the backpack.
	local pickerList = scope:Computed(function(use, s: Scope): { Instance }
		local kind = use(picker)
		if not kind then
			return {}
		end
		local inv = use(inventory) or {}
		local found: { [string]: number } = {}
		for _, item in inv do
			-- S122: one rule with the server (the elixir fits every slot)
			if Potions.fitsSlot(Items.get(item.id), kind) then
				found[item.id] = (found[item.id] or 0) + item.n
			end
		end
		local ids = {}
		for id in found do
			table.insert(ids, id)
		end
		table.sort(ids)
		local list: { Instance } = {}
		if #ids == 0 then
			table.insert(
				list,
				s:New("TextLabel")({
					Size = UDim2.fromOffset(240, 32),
					BackgroundTransparency = 1,
					Text = Text.get(use, "potion.pick.empty"),
					TextWrapped = true,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Iron.Text,
				})
			)
		end
		for i, id in ids do
			-- S122: the elixir row carries the item's glyph and colour (no quality numeral)
			local def = Items.get(id)
			local elixirRow = def ~= nil and def.use ~= nil and def.use.kind == "fullElixir"
			table.insert(
				list,
				s:New("TextButton")({
					LayoutOrder = i,
					Size = UDim2.fromOffset(240, Theme.Size.MinTouch),
					AutoButtonColor = true,
					BackgroundColor3 = Theme.Iron.Raised,
					Text = if elixirRow and def
						then `{def.icon.glyph} {ItemText.get(use, id)} ({found[id]})`
						else `{ItemText.get(use, id)} ({found[id]})`,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = if elixirRow and def then Theme.readable(def.icon.color, "iron") else Theme.Iron.Text,
					[OnEvent("Activated")] = function()
						picker:set(nil)
						props.Assign(kind, id)
					end,
					[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				})
			)
		end
		return list
	end)

	return scope:New("Frame")({
		Name = "PotionBar",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromOffset(SIZE * SHOWN + 6 * (SHOWN - 1), SIZE),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Slots",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 6),
					}),
					slots :: any,
				},
			}),
			scope:New("Frame")({
				Name = "Picker",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 0, -8),
				Size = UDim2.fromOffset(252, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundColor3 = Theme.Iron.Surface,
				Visible = scope:Computed(function(use): boolean
					return use(picker) ~= nil
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, 6),
						PaddingBottom = UDim.new(0, 6),
						PaddingLeft = UDim.new(0, 6),
						PaddingRight = UDim.new(0, 6),
					}),
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 4),
					}),
					pickerList :: any,
				},
			}),
		},
	})
end

return PotionBar
