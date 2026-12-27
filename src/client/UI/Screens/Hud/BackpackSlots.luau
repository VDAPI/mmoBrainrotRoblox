--!strict
-- Audit przedmioty-lup 2026-12-15 (P6): a small iron button in the "something waits" row (Hud/WaitingRow) with the
-- number of free backpack slots, only while few are left (Config.Loot.fewSlots or fewer): brass, a red "!" at 0. A click
-- opens the backpack (to sell or drop before loot stays on the ground). Free slots: Logic/Inventory over the
-- character's inventory and its capacity (the backpack item and the pockets pass).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local Inventory = require(ReplicatedStorage.Shared.Logic.Inventory)
local Motion = require(script.Parent.Parent.Parent.Motion)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	LayoutOrder: number,
	Open: () -> (),
}

local ART = UiArt.hud("slot_backpack")
local ROW = HudStack.WAITING

local BackpackSlots = {}

-- The free slots of the character's backpack (nil outside a character).
function BackpackSlots.free(scope: Scope): Fusion.Computed<number?>
	local inventory = State.Value({ "character", "inventory" })
	local backpack = State.Value({ "character", "equipment", "backpack" })
	local pockets = State.Value({ "passes", "pockets" })
	return scope:Computed(function(use): number?
		local inv = use(inventory)
		if type(inv) ~= "table" then
			return nil
		end
		local bag = use(backpack)
		local capacity = Inventory.capacityOf(if type(bag) == "table" then bag.id else nil, use(pockets) == true)
		return Inventory.freeSlots(inv, capacity)
	end)
end

-- Whether the button shows: few free slots left.
function BackpackSlots.shows(free: number?): boolean
	return free ~= nil and free <= Config.Loot.fewSlots
end

function BackpackSlots.new(scope: Scope, props: Props, free: Fusion.Computed<number?>): Instance
	local full = scope:Computed(function(use): boolean
		return use(free) == 0
	end)
	local artShown = ArtIcon.Shown(scope, ART)
	local button = scope:New("TextButton")({
		Name = "BackpackSlots",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromOffset(ROW, ROW),
		Visible = scope:Computed(function(use): boolean
			return BackpackSlots.shows(use(free))
		end),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		Text = scope:Computed(function(use): string
			return if use(artShown) or UiArtState.waiting(use, ART) then "" else "□"
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Large,
		TextColor3 = Theme.Brass.Bright,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			props.Open()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = scope:Computed(function(use): Color3
					return if use(full) then Theme.Iron.Danger else Theme.Brass.Line
				end),
			}),
			ArtIcon.Image(scope, {
				Key = ART,
				Tint = Theme.Brass.Bright,
				Size = UDim2.fromScale(0.55, 0.55),
				Position = UDim2.fromScale(0.5, 0.5),
				AnchorPoint = Vector2.new(0.5, 0.5),
			}),
			scope:New("TextLabel")({
				Name = "Count",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(1, -3, 0, 3),
				-- UI review 2: full = the red rim and a red dot, the number only while there is room left
				Size = scope:Computed(function(use): UDim2
					local side = if use(full) then 10 else 20
					return UDim2.fromOffset(side, side)
				end),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(full) then Theme.Badge.Urgent else Theme.Iron.Sunken
				end),
				Text = scope:Computed(function(use): string
					return if use(full) then "" else tostring(use(free) or "")
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(full) then Theme.Badge.UrgentText else Theme.Iron.Text
				end),
				ZIndex = 2,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({ Color = Theme.Iron.Surface, Thickness = Theme.Stroke.Thin }),
				},
			}),
		},
	})
	Motion.feedback(scope, button :: GuiButton, nil)
	Tooltip.attach(
		scope,
		button :: GuiObject,
		scope:Computed(function(use): string
			return if use(full)
				then Text.get(use, "loot.slots.full")
				else Text.get(use, "loot.slots", { n = use(free) or 0 })
		end)
	)
	return button
end

return BackpackSlots
