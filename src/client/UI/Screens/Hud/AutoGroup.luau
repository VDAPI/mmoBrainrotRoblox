--!strict
-- UI plan phase 2 (owner 2026-10-31, "too much information and too many options on one screen"): the Cloak of Luring
-- (S122), Auto Hunt and Auto Potions (S134d) behind one "Auto" button instead of three buttons in a row. It shows while
-- the account has any of them (each of the three still shows only while it has time or is owned, never a dead
-- button); a click opens the three as they were (state, time left, tooltip, Auto Potions' own panel), a second click
-- closes them.
-- HUD R02 postac (audit hud.postac P4): the button is a round-ended plate with the word "AUTO" in the portrait's row of discs (the
-- zone map's `auto`, HudZones.INSIDE.auto = "portrait"); three pips in it say which of Lure, Hunt and Potions runs (a
-- lamp-amber pip each), the rim turns amber while any runs or the panel is open, and its tooltip names the running
-- ones. When the player moved the portrait (Układ HUD) and not the button, the button follows the portrait.
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): the panel opens at the zone map's `autoPopover`
-- (PC: under the effects row, owner 2026-12-16; a phone: right of its Auto button at the start of the row under its
-- portrait, PhoneHud.AUTO_POPOVER). The panel hangs from the button, so it moves with it.
-- Package A review (owner 2026-11-10, "things covering each other"): the panel is as big as its place, a part narrower
-- for each one the account lacks, with the parts PART_GAP apart in its middle.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AutoGrindButton = require(script.Parent.AutoGrindButton)
local AutoPotionButton = require(script.Parent.AutoPotionButton)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudLayout = require(ReplicatedStorage.Shared.Logic.HudLayout)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local LureButton = require(script.Parent.LureButton)
local PetRing = require(script.Parent.PetRing)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Parent.Scale)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- a part: Hud/LureButton, Hud/AutoGrindButton and Hud/AutoPotionButton draw a 48-px button with its time under it (68
-- tall in all)
local PART_W = 48
local PART_GAP = 8
local PIP = 5 -- the side of a pip (px)
local PARTS = { "lure", "grind", "potion" } -- the pips' order, the panel's order too
local PART_KEYS: { [string]: string } = {
	lure = "hud.auto.part.lure",
	grind = "hud.auto.part.grind",
	potion = "hud.auto.part.potion",
}

-- `Shown`: set here, whether the button shows (the portrait's pet stands in its place while it does not).
local function AutoGroup(scope: Scope, buttonShown: Fusion.Value<boolean>?): { Instance }
	local open = scope:Value(false)
	local hovered = scope:Value(false)
	local parts: { GuiObject } = {
		LureButton(scope, UDim2.new()) :: GuiObject,
		AutoGrindButton(scope, UDim2.new()) :: GuiObject,
		AutoPotionButton(scope, UDim2.new()) :: GuiObject,
	}
	-- how many of the three the account has now (each part's own Visible)
	local count = scope:Value(0)
	local function recount()
		local n = 0
		for _, part in parts do
			if part.Visible then
				n += 1
			end
		end
		count:set(n)
		if buttonShown then
			buttonShown:set(n > 0)
		end
		if n == 0 then
			open:set(false)
		end
	end
	for index, part in parts do
		part.LayoutOrder = index
		table.insert(scope, part:GetPropertyChangedSignal("Visible"):Connect(recount))
	end
	task.defer(recount)

	-- which of them runs: the cloak on, a hunt going, the potions on
	local lure = State.Value({ "account", "lure" })
	local grind = State.Value({ "autoGrind" })
	local potion = State.Value({ "account", "autoPotion" })
	local runs = scope:Computed(function(use): { [string]: boolean }
		local l, g, p = use(lure), use(grind), use(potion)
		return {
			lure = type(l) == "table" and l.on == true,
			grind = type(g) == "table" and g.active == true,
			potion = type(p) == "table" and p.on == true,
		}
	end)
	local running = scope:Computed(function(use): boolean
		local r = use(runs)
		return r.lure or r.grind or r.potion
	end)
	local lit = scope:Computed(function(use): boolean
		return use(open) or use(running)
	end)
	local shown = scope:Computed(function(use): boolean
		return use(count) > 0
	end)

	-- the button's place: the phone's row place, else the zone's (in the medallion); after the player moved the
	-- portrait but not the button, the same spot of the moved portrait at its scale
	local portraitEntry = HudSlots.entry(scope, "portrait")
	local autoEntry = HudSlots.entry(scope, "auto")
	local frame = HudZones.FRAME_PC
	local follow = scope:Computed(function(use): { x: number, y: number, s: number }?
		if use(PhoneLayout.Compact) then
			return nil
		end
		local pe, ae = use(portraitEntry), use(autoEntry)
		if not pe or pe.x == nil or pe.y == nil or (ae and ae.x ~= nil) then
			return nil
		end
		local screen: Vector2 = use(Scale.HudSize)
		local s = HudLayout.scaleOf(pe)
		-- owner 2026-12-16: the portrait also carries PC's corner scale (its zone's size, HudZones.frameScale); the
		-- button's own size is its zone's already
		local k = HudZones.frameScale(screen.X, false)
		local px, py = HudLayout.inside(
			(pe.x :: number) * screen.X,
			(pe.y :: number) * screen.Y,
			frame.portrait.w * s * k,
			frame.portrait.h * s * k,
			screen.X,
			screen.Y
		)
		return { x = px + frame.autoAt.x * s * k, y = py + frame.autoAt.y * s * k, s = s }
	end)
	-- without a pet the last disc of the portrait's row closes up to the PvP sign (PC, its built-in place)
	local petShown = PetRing.shown(scope)
	local closeUp = scope:Computed(function(use): number
		if use(petShown) or use(PhoneLayout.Compact) or use(HudSlots.Zones).topLeft ~= true then
			return 0
		end
		return frame.autoNoPet * HudZones.frameScale(use(Scale.HudSize).X, false)
	end)
	local zoneAt = PhoneLayout.Position(scope, "auto", HudSlots.at(scope, "auto"))
	local builtIn = scope:Computed(function(use): UDim2
		return use(zoneAt) - UDim2.fromOffset(use(closeUp), 0)
	end)
	local size = PhoneLayout.Size(scope, "auto", HudSlots.sizeOf(scope, "auto"))

	-- the panel hangs from the button: PC at `autoPopover` (as an offset from `auto`), a phone right of the button
	local popoverAt = HudSlots.at(scope, "autoPopover")
	local autoAt = HudSlots.at(scope, "auto")
	local panelOffset = scope:Computed(function(use): UDim2
		if use(PhoneLayout.Compact) then
			local auto = use(PhoneLayout.Places).auto
			return UDim2.fromOffset(auto.w + Theme.Padding.Small, 0)
		end
		local a, b = use(popoverAt), use(autoAt)
		return UDim2.fromOffset(a.X.Offset - b.X.Offset + use(closeUp), a.Y.Offset - b.Y.Offset)
	end)
	local zoneSize = HudSlots.sizeOf(scope, "autoPopover")
	local panelSize = scope:Computed(function(use): UDim2
		local full: UDim2 = if use(PhoneLayout.Compact)
			then UDim2.fromOffset(PhoneHud.AUTO_POPOVER.w, PhoneHud.AUTO_POPOVER.h)
			else use(zoneSize)
		local missing = math.clamp(#parts - use(count), 0, #parts - 1)
		return UDim2.fromOffset(full.X.Offset - missing * (PART_W + PART_GAP), full.Y.Offset)
	end)

	local pips: { Instance } = {}
	for index, part in PARTS do
		table.insert(
			pips,
			scope:New("Frame")({
				Name = `Pip{index}`,
				LayoutOrder = index,
				Size = UDim2.fromOffset(PIP, PIP),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(runs)[part] then Theme.Glow.Lamp else Theme.Iron.Selected
				end),
				ZIndex = 7,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({ Thickness = 1, Color = Theme.Shade }),
				},
			})
		)
	end

	local button = scope:New("TextButton")({
		Name = "AutoButton",
		Position = scope:Computed(function(use): UDim2
			local f = use(follow)
			return if f then UDim2.fromOffset(f.x - use(closeUp) * f.s, f.y) else use(builtIn)
		end),
		Size = size,
		BackgroundColor3 = Theme.Plain,
		Text = "",
		AutoButtonColor = false,
		Visible = shown,
		ZIndex = 5,
		[OnEvent("Activated")] = function()
			open:set(not Fusion.peek(open))
		end,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[Children] = {
			-- the moved portrait's scale while the button follows it
			scope:New("UIScale")({
				Scale = scope:Computed(function(use): number
					local f = use(follow)
					return if f then f.s else 1
				end),
			}),
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			-- forged iron, amber while lit (kit .pf-auto / .pf-auto.on)
			scope:New("UIGradient")({
				Rotation = 60,
				Color = scope:Computed(function(use): ColorSequence
					if use(lit) then
						return ColorSequence.new(Theme.Accent.Deep, Theme.Accent.EdgeDark)
					end
					return ColorSequence.new(Theme.Iron.Selected, Theme.Iron.Sunken)
				end),
			}),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = scope:Computed(function(use): number
					return if use(lit) then 3 else 2
				end),
				Color = scope:Computed(function(use): Color3
					if use(lit) then
						return Theme.Accent.Hot
					end
					return if use(hovered) then Theme.Brass.Bright else Theme.Brass.Line
				end),
			}),
			-- its word instead of a picture: the turning arrow read as "reset" (owner 2026-12-27)
			scope:New("TextLabel")({
				Name = "Word",
				Size = UDim2.fromScale(1, 1), -- in the very middle; the pips fit under it
				BackgroundTransparency = 1,
				Text = Text.T(scope, "hud.auto.short"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.Text,
				ZIndex = 6,
			}),
			scope:New("Frame")({
				Name = "Pips",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -4),
				Size = UDim2.fromOffset(3 * PIP + 2 * 2, PIP),
				BackgroundTransparency = 1,
				ZIndex = 7,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 2),
					}),
					pips :: any,
				},
			}),
			scope:New("Frame")({
				Name = "AutoPanel",
				Position = panelOffset,
				Size = panelSize,
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				Active = true,
				ZIndex = 8,
				Visible = scope:Computed(function(use): boolean
					return use(shown) and use(open)
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
					scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, PART_GAP),
					}),
					parts :: any,
				},
			}),
		} :: any,
	}) :: GuiObject

	Tooltip.attach(
		scope,
		button,
		Text.T(scope, "hud.auto"),
		scope:Computed(function(use): string?
			local r = use(runs)
			local names = {}
			for _, part in PARTS do
				if r[part] then
					table.insert(names, Text.get(use, PART_KEYS[part]))
				end
			end
			if #names == 0 then
				return Text.get(use, "hud.auto.idle")
			end
			return Text.get(use, "hud.auto.running", { list = table.concat(names, ", ") })
		end)
	)
	-- HUD R02 dostosowanie: the player may move, scale and hide it
	HudSlots.bind(scope, "auto", button)
	return { button }
end

return AutoGroup
