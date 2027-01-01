--!strict
-- Potion bar (DESIGN §9): audit R01 (mikstury P1, owner 2026-12-15) two slots, life (Z) and the class resource (X:
-- mana or energy by Data/Classes.resource; the other resource's slot is hidden), showing the assigned potion, how many
-- of its kind are left and the cooldown (Logic/Potions.interval of the character level). Click / tap drinks; drop a potion
-- from the backpack to assign it; right-click (or long-press on touch) opens a picker with the qualities you carry.
-- S122: the Elixir of Wholeness fits every slot (Logic/Potions.fitsSlot); its slot shows the saved elixir cooldown
-- (character.fullElixir.readyAt, os.time = server time), "0/10" once today's limit is used up, no quality numeral.
-- Owner 2026-11-10 (a potion drunk at full is used up): only a plain tap or click drinks. The release of a long press
-- (tooltip, picker) and of the press that dropped a potion here does not, and a tap or click (however slow) on a slot
-- whose picker is open closes it (Logic/PotionPress).
-- Owner 2026-11-10 ("too much text"; UI plan package A, no keys or mouse buttons in a HUD line): the tooltip names the
-- potion (an empty slot its kind; the elixir in one line "Elixir of Wholeness · in 2:30 · today 3/10"); the key is on
-- the slot's plaque, and on PC the right button's picker is the tooltip's details.
-- HUD R02 (package `pasek`, audit hud.pasek P4, owner's answer R01/PYTANIA 7): two round flasks, health (Z) and the
-- class's resource (X: mana or energy by the class, the other slot stays hidden, never a dead slot), then the Cloak of
-- Luring as a third flask on V while the account has cloak time (Hud/LureSlot). The liquid's level says how many are
-- left (full from FULL_AT up), the count on a plate over the liquid ("0" red), the key on a plate at the bottom, the
-- cooldown as a round clock dial (Hud/CooldownDial) with the seconds. The quality numeral moved to the tooltip's name.
-- walka-E (merged onto the flasks): a drink flashes its flask (a small "A" when Auto Potions drank it,
-- UI/PotionFeedback), the count turns yellow under LOW_COUNT, a flask whose pool is full is dimmed (it still drinks),
-- and the health flask's edge pulses red while the low health warning is on (Logic/LowHp) and the potion is ready.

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
local CooldownDial = require(script.Parent.CooldownDial)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local Motion = require(script.Parent.Parent.Parent.Motion)
local Keybinds = require(script.Parent.Parent.Parent.Keybinds)
local ItemIcon = require(script.Parent.Parent.Parent.Components.ItemIcon)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LowHp = require(ReplicatedStorage.Shared.Logic.LowHp)
local LureSlot = require(script.Parent.LureSlot)
local PotionFeedback = require(script.Parent.Parent.Parent.PotionFeedback)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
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

local PICK_ICON = 28 -- the picture in a row of the potion picker

export type Props = {
	LayoutOrder: number?,
	Use: (kind: string) -> (),
	Assign: (kind: string, itemId: string?) -> (),
}

local SIZE = 56
-- HUD R02: the liquid's level is full from this many potions up (a look, not a rule), never under LOW while any is left.
local FULL_AT = 10
local LOW = 0.15
-- the 12-px plates (critic R01 pass 2)
local PLATE_TEXT = Theme.TextSize.Caption
local PLATE_H = PLATE_TEXT + 4

-- The liquid of a round flask filled `level` (0..1) from the bottom: a circle whose UIGradient (top to bottom) is clear
-- above the level and opaque under it (a frame's ClipsDescendants does not follow its UICorner).
local function liquidMask(level: number): NumberSequence
	local cut = math.clamp(1 - level, 0.002, 0.998)
	return NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(cut - 0.001, 1),
		NumberSequenceKeypoint.new(cut, 0),
		NumberSequenceKeypoint.new(1, 0),
	})
end

-- the light on the glass: bright at the top edge, gone at half the flask
local GLEAM = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.68),
	NumberSequenceKeypoint.new(0.45, 0.9),
	NumberSequenceKeypoint.new(1, 1),
})

local BOTTLE: { [string]: string } = { hp = "it_potion_hp", mana = "it_potion_mp" } -- energy: the flask's silhouette in its colour
local LOW_COUNT = 10 -- walka-E: the count turns yellow under this many potions
local FLASH = 0.45 -- walka-E: seconds of a drink's flash on the flask
local AUTO_SHOWN = 1.2 -- walka-E: seconds the "A" of Auto Potions stays on the flask
local CALL_PERIOD = 0.6 -- walka-E: one half of the health flask's red pulse (s)
local MAX_OF: { [string]: string } = { hp = "maxHp", mana = "maxMana", energy = "maxEnergy" }

local function numberOf(v: any): number
	return if type(v) == "number" then v else 0
end

-- walka-E: the flask's edge: brass, or a red pulse (a looped tween, only while `calling`) on the health flask.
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

local KINDS: { { kind: string, color: Color3 } } = {
	{ kind = "hp", color = Theme.Resource.Hp },
	{ kind = "mana", color = Theme.Resource.Mana },
	{ kind = "energy", color = Theme.Resource.Energy },
}

-- The bar's slots on screen (life and the class resource); Logic/HudZones.ACTION_BAR.potions is one more (the cloak).
local SHOWN = 2

local function PotionBar(scope: Scope, props: Props): Instance
	local inventory = State.Value({ "character", "inventory" })
	local class = State.Value({ "character", "class" })
	local resource = scope:Computed(function(use): string
		local def = Classes.get(use(class) or "")
		return if def and def.resource == "energy" then "energy" else "mana"
	end)
	local potionBar = State.Value({ "character", "potionBar" })
	local cooldowns = State.Value({ "potions" })
	local level = State.Value({ "character", "level" })
	local elixir = State.Value({ "character", "fullElixir" }) -- S122
	local now = scope:Value(Workspace:GetServerTimeNow())
	local picker = scope:Value(nil :: string?)
	local derived = State.Value({ "derived", "values" })
	local pools: { [string]: any } = {
		hp = State.Value({ "character", "hp" }),
		mana = State.Value({ "character", "mana" }),
		energy = State.Value({ "character", "energy" }),
	}
	local alive = true
	table.insert(scope, function()
		alive = false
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
	local flasks: { Fusion.Computed<boolean> } = {} -- whether each flask shows
	for index, entry in KINDS do
		-- Audit R01 (mikstury P2): the potion the slot drinks now: its own while carried, else the quality it falls
		-- back to (Logic/Potions.fallback, as PotionService), so the slot never shows 0 with potions in the backpack
		local assigned = scope:Computed(function(use): string?
			local bar = use(potionBar)
			local own = if type(bar) == "table" then bar[entry.kind] else nil
			local def = own and Items.get(own)
			local inv = use(inventory)
			if (def and def.use and def.use.kind == "fullElixir") or count(inv, own) > 0 then
				return own
			end
			return Potions.fallback(own, entry.kind, use(level) or 1, function(id: string): boolean
				return count(inv, id) > 0
			end) or own
		end)
		local amount = scope:Computed(function(use): number
			return count(use(inventory), use(assigned))
		end)
		local carried = scope:Computed(function(use): boolean
			for _, item in use(inventory) or {} do
				if Potions.fitsSlot(Items.get(item.id), entry.kind) then
					return true
				end
			end
			return false
		end)
		local assignedDef = scope:Computed(function(use): Items.ItemDef?
			local id = use(assigned)
			return if id then Items.get(id) else nil
		end)
		local isElixir = scope:Computed(function(use): boolean
			local def = use(assignedDef)
			return def ~= nil and def.use ~= nil and def.use.kind == "fullElixir"
		end)
		-- seconds left and the dial's fraction
		local wait = scope:Computed(function(use): { left: number, fraction: number }
			if use(isElixir) then
				-- S122: the saved elixir cooldown (os.time on the server = Roblox server time here)
				local left = FullElixir.readyIn(use(elixir), use(now))
				return { left = left, fraction = math.clamp(left / Config.FullElixir.cooldown, 0, 1) }
			end
			local c = use(cooldowns)
			local ready = if type(c) == "table" then c[entry.kind] else nil
			if type(ready) ~= "number" then
				return { left = 0, fraction = 0 }
			end
			-- S54: the interval grows with the character level (Logic/Potions, same function as the server).
			local left = math.max(0, ready - use(now))
			return { left = left, fraction = math.clamp(left / Potions.interval(use(level) or 1), 0, 1) }
		end)
		local cooldown = scope:Computed(function(use): number
			return use(wait).fraction
		end)
		local liquidColor = scope:Computed(function(use): Color3
			local def = use(assignedDef)
			if def and use(isElixir) then
				return Theme.readable(def.icon.color, "iron")
			end
			return entry.color
		end)
		local fill = scope:Computed(function(use): number
			local n = use(amount)
			if use(assigned) == nil or n <= 0 then
				return 0
			end
			return math.clamp(n / FULL_AT, LOW, 1)
		end)
		local countText = scope:Computed(function(use): string
			if use(isElixir) then
				-- S122: "0/10" once today's limit is used up, else how many are carried
				local leftToday = FullElixir.leftToday(use(elixir), use(now))
				if leftToday <= 0 then
					return `0/{Config.FullElixir.dailyLimit}`
				end
			end
			return if use(assigned) then tostring(use(amount)) else ""
		end)
		local none = scope:Computed(function(use): boolean
			return use(assigned) ~= nil and use(amount) <= 0
		end)
		-- walka-E: the pool is full (the flask dims; a press still drinks, owner 2026-11-10)
		local full = scope:Computed(function(use): boolean
			local values = use(derived)
			local max = if type(values) == "table" then numberOf(values[MAX_OF[entry.kind]]) else 0
			return max > 0 and numberOf(use(pools[entry.kind])) >= max - 0.5
		end)
		-- walka-E: the health flask calls while health is low and the potion is ready
		local calling = scope:Computed(function(use): boolean
			return entry.kind == "hp" and use(lowHp) and use(amount) > 0 and use(cooldown) <= 0
		end)
		-- walka-E: a drink's flash (the veil's transparency jumps down and tweens back) and Auto Potions' "A"
		local flash = scope:Value(1)
		local flashShown = scope:Tween(flash, TweenInfo.new(FLASH, Enum.EasingStyle.Quad, Enum.EasingDirection.Out))
		local autoShown = scope:Value(false)
		local autoToken = 0
		table.insert(
			scope,
			PotionFeedback.onDrunk(function(resource: string, _restored: number, auto: boolean)
				if not alive or resource ~= entry.kind then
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
		local slotId = `pot:{entry.kind}`
		-- Owner 2026-11-10: the press now on the slot (touch or left button), for what its release does. Kept until
		-- Activated reads it: InputEnded may come first, and the next press replaces it.
		local press: { at: number, pickerOpen: boolean, touch: boolean }? = nil

		local flaskShown = scope:Computed(function(use): boolean
			if entry.kind == "hp" then
				return true
			elseif use(resource) ~= entry.kind then
				return false
			end
			-- UI review 2, round 3: a phone's thumb zone has no empty slot (one shows once a potion for it is carried)
			return not use(PhoneLayout.Compact) or use(assigned) ~= nil or use(carried)
		end)
		table.insert(flasks, flaskShown)
		local slot = scope:New("TextButton")({
			Name = `Potion_{entry.kind}`,
			-- UI review 2: on a phone the health flask stands last, next to the attack button
			LayoutOrder = scope:Computed(function(use): number
				return if entry.kind == "hp" and use(PhoneLayout.Compact) then #KINDS + 2 else index
			end),
			Size = UDim2.fromOffset(SIZE, SIZE),
			Visible = flaskShown,
			AutoButtonColor = false,
			BackgroundColor3 = Theme.Iron.Sunken, -- HUD R02: the flask's dark glass
			BackgroundTransparency = Theme.HudAlpha,
			Text = "",
			[OnEvent("Activated")] = function()
				local p = press
				press = nil
				local action = PotionPress.release({
					heldFor = if p then os.clock() - p.at else 0,
					dropped = DragDrop.PressDropped(slotId),
					pickerOpen = if p then p.pickerOpen else Fusion.peek(picker) == entry.kind,
					touch = if p then p.touch else false,
				})
				if action == "drink" then
					props.Use(entry.kind)
				elseif action == "close" then
					picker:set(nil)
				end
			end,
			[OnEvent("MouseButton2Click")] = function()
				picker:set(if Fusion.peek(picker) == entry.kind then nil else entry.kind)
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
				press = { at = os.clock(), pickerOpen = Fusion.peek(picker) == entry.kind, touch = touch }
				if touch then
					pressToken += 1
					local token = pressToken
					task.delay(PotionPress.PICKER_HOLD, function()
						if token == pressToken then
							picker:set(entry.kind)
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
				scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				callStroke(scope, calling),
				-- the liquid: how many are left (HUD R02); walka-E: dimmed while the pool is full
				scope:New("Frame")({
					Name = "Liquid",
					Size = UDim2.fromScale(1, 1),
					BackgroundColor3 = liquidColor,
					BackgroundTransparency = scope:Computed(function(use): number
						return if use(full) then 0.6 else 0.25
					end),
					BorderSizePixel = 0,
					Visible = scope:Computed(function(use): boolean
						return use(fill) > 0
					end),
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
						scope:New("UIGradient")({
							Rotation = 90,
							Transparency = scope:Computed(function(use): NumberSequence
								return liquidMask(use(fill))
							end),
						}),
					},
				}),
				-- the glass's gleam
				scope:New("Frame")({
					Name = "Gleam",
					Position = UDim2.fromScale(0.12, 0.05),
					Size = UDim2.fromScale(0.76, 0.44),
					BackgroundColor3 = Theme.Plain,
					BorderSizePixel = 0,
					ZIndex = 2,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
						scope:New("UIGradient")({ Rotation = 90, Transparency = GLEAM }),
					},
				}),
				-- UI review 2: the potion's bottle over the liquid (the disc said only a number), pale when none is left
				ArtIcon(scope, {
					Name = "Icon",
					Key = scope:Computed(function(use): string
						local bottle = BOTTLE[entry.kind]
						return if bottle and not use(isElixir) then UiArt.hudIcon(bottle) else UiArt.hud("potion_empty")
					end),
					Glyph = "◊",
					GlyphColor = entry.color,
					ImageScale = 0.72,
					Size = UDim2.fromScale(1, 1),
					Visible = scope:Computed(function(use): boolean
						return use(assigned) ~= nil
					end),
					Transparency = scope:Computed(function(use): number
						return if use(none) then 0.55 else 0
					end),
					ZIndex = 2,
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Title },
				}),
				-- nothing assigned: the same small "+" as an empty skill slot
				scope:New("TextLabel")({
					Name = "Empty",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.45),
					Size = UDim2.fromOffset(PLATE_H, PLATE_H),
					BackgroundTransparency = 1,
					Text = "+",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = PLATE_TEXT,
					TextColor3 = Theme.Iron.TextMuted,
					TextTransparency = 0.35,
					Visible = scope:Computed(function(use): boolean
						return use(assigned) == nil
					end),
				}),
				-- walka-E: the drink's flash in the potion's colour, over the liquid and under the cooldown
				scope:New("Frame")({
					Name = "Flash",
					Size = UDim2.fromScale(1, 1),
					BackgroundColor3 = entry.color,
					BackgroundTransparency = flashShown,
					ZIndex = 2,
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				}),
				-- walka-E: Auto Potions drank this one
				scope:New("TextLabel")({
					Name = "Auto",
					Position = UDim2.fromOffset(0, 0),
					Size = UDim2.fromOffset(PLATE_H, PLATE_H),
					BackgroundColor3 = Theme.Iron.Sunken,
					BackgroundTransparency = Theme.BadgeAlpha,
					Text = "A",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = PLATE_TEXT,
					TextColor3 = Theme.Brass.Bright,
					Visible = autoShown,
					ZIndex = 7,
					[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
				}),
				-- the cooldown: a round clock dial with the seconds (HUD R02)
				CooldownDial(scope, { Fraction = cooldown, Round = true, ZIndex = 3 }),
				scope:New("TextLabel")({
					Name = "Seconds",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.new(1, 0, 0, Theme.TextSize.Large),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						local w = use(wait)
						return if w.fraction > 0
							then Text.get(use, "hud.potion.wait", { s = math.ceil(w.left) })
							else ""
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Glow.Hot,
					TextStrokeColor3 = Theme.Shade,
					TextStrokeTransparency = 0.1,
					ZIndex = 5,
				}),
				-- how many are left on a plate in the upper right corner (the key stands at the bottom); "0" red
				scope:New("TextLabel")({
					Name = "Count",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, 4, 0, -4),
					Size = UDim2.fromOffset(PLATE_H, PLATE_H),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundColor3 = scope:Computed(function(use): Color3
						return if use(none) then Theme.Badge.Urgent else Theme.Iron.Sunken
					end),
					BackgroundTransparency = scope:Computed(function(use): number
						return if use(none) then 0 else Theme.BadgeAlpha
					end),
					Visible = scope:Computed(function(use): boolean
						return use(countText) ~= ""
					end),
					Text = countText,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = scope:Computed(function(use): Color3
						if use(none) then
							return Theme.Badge.UrgentText
						end
						-- walka-E: few potions left
						return if use(amount) < LOW_COUNT then Theme.Resource.Energy else Theme.Iron.Text
					end),
					ZIndex = 6,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
						scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 4), PaddingRight = UDim.new(0, 4) }),
					},
				}),
				scope:New("TextLabel")({
					Name = "Key",
					Visible = scope:Computed(function(use): boolean
						return use(Device.Touch) ~= true
					end),
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 1),
					Size = UDim2.fromOffset(PLATE_H, PLATE_H),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundColor3 = Theme.Iron.Sunken, -- S136: the key on a plaque
					BackgroundTransparency = Theme.BadgeAlpha,
					-- owner 2026-12-11: mana and energy share one key (the class resource potion)
					Text = Keybinds.Label(scope, if entry.kind == "hp" then "potion_hp" else "potion_mana"),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = PLATE_TEXT,
					TextColor3 = Theme.Iron.Text,
					ZIndex = 6,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
						scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 3), PaddingRight = UDim.new(0, 3) }),
					},
				}),
			},
		})
		Motion.feedback(scope, slot :: GuiButton, UDim.new(0.5, 0)) -- W28: hover sheen and a sink while held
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
				return if id then ItemText.get(use, id) else Text.get(use, `potion.slot.{entry.kind}`)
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
					Text = `{ItemText.get(use, id)} ({found[id]})`,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = if elixirRow and def then Theme.readable(def.icon.color, "iron") else Theme.Iron.Text,
					[OnEvent("Activated")] = function()
						picker:set(nil)
						props.Assign(kind, id)
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIPadding")({ PaddingLeft = UDim.new(0, PICK_ICON + 10) }),
						ItemIcon(s, {
							Def = def,
							AnchorPoint = Vector2.new(0, 0.5),
							Position = UDim2.new(0, -(PICK_ICON + 4), 0.5, 0),
							Size = UDim2.fromOffset(PICK_ICON, PICK_ICON),
						}),
					},
				})
			)
		end
		return list
	end)

	-- HUD R02: the Cloak of Luring as the third flask while the account has cloak time
	local lureOwned = LureSlot.owned(scope)
	table.insert(slots, LureSlot.new(scope, { Size = SIZE, LayoutOrder = #KINDS + 1, PlateText = PLATE_TEXT }))

	-- a phone: as wide as the slots shown, from the arc on (the page and target buttons stand beside them)
	local shownCount = scope:Computed(function(use): number
		local count = if use(lureOwned) then 1 else 0
		for _, one in flasks do
			count += if use(one) then 1 else 0
		end
		return count
	end)
	scope:Observer(shownCount):onBind(function()
		PhoneLayout.Flasks:set(math.clamp(Fusion.peek(shownCount), 1, SHOWN + 1))
	end)
	local root = scope:New("Frame")({
		Name = "PotionBar",
		LayoutOrder = props.LayoutOrder,
		-- two flasks (SHOWN), three with the cloak (Logic/HudZones.ACTION_BAR.potions keeps room for three)
		Size = scope:Computed(function(use): UDim2
			if use(PhoneLayout.Compact) then
				local count = use(shownCount)
				return UDim2.fromOffset(SIZE * count + 6 * (count - 1), SIZE)
			end
			return if use(lureOwned)
				then UDim2.fromOffset(SIZE * (SHOWN + 1) + 6 * SHOWN, SIZE)
				else UDim2.fromOffset(SIZE * SHOWN + 6 * (SHOWN - 1), SIZE)
		end),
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
	-- HUD R02 (package `dostosowanie`): the player may hide and scale the potion group; it keeps its place in the
	-- action bar (a phone's bar holds only it, at Logic/PhoneHud's `potions`)
	HudSlots.bind(scope, "potions", root :: GuiObject, { place = false })
	return root
end

return PotionBar
