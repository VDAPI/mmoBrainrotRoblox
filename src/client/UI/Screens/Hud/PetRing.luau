--!strict
-- Owner 2026-12-15 (pets variant A, docs/zespol/pety/R01/PROJEKT.md "UI"): a small round tile with the glyph of the pet
-- out at the right end of the portrait's name row, ringed by RING dots that light up with its PD towards the next level
-- (all lit at the top level). Only while a pet is out. A click / tap (a 44 px target over the tile) opens the pet
-- window. It stands inside the portrait (Hud/init), so it needs no HUD zone of its own.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PetLevels = require(ReplicatedStorage.Shared.Data.PetLevels)
local PetProgress = require(ReplicatedStorage.Shared.Logic.PetProgress)
local State = require(script.Parent.Parent.Parent.State)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Position: UDim2, -- the centre of the tile in the portrait
	Open: () -> (),
}

local SIZE = 26 -- the tile (with the dots 34 tall: inside the name row and the gap over the bars)
local RING = 12 -- dots round it
local DOT = 5
local TARGET = 44 -- the touch target over it

local function PetRing(scope: Scope, props: Props): Instance
	local equipped = State.Value({ "account", "pets", "equipped" })
	local levels = State.Value({ "account", "pets", "levels" })
	local showRing = State.Value({ "account", "settings", "petRing" })
	local def = scope:Computed(function(use): Cosmetics.Def?
		local id = use(equipped)
		return if type(id) == "string" then Cosmetics.get(id) else nil
	end)
	-- 0..1 towards the next level (1 at the top)
	local progress = scope:Computed(function(use): number
		local d = use(def)
		if not d then
			return 0
		end
		local e = PetProgress.entry(use(levels), d.id)
		if e.lv >= PetLevels.MAX_LEVEL then
			return 1
		end
		return e.xp / math.max(1, PetProgress.toNext(e.lv))
	end)
	local color = scope:Computed(function(use): Color3
		local d = use(def)
		return if d then Theme.tint(d.color) else Theme.Brass.Bright
	end)

	local dots: { Instance } = {}
	for i = 1, RING do
		local angle = (i - 1) / RING * math.pi * 2
		local r = SIZE / 2 + 4
		table.insert(
			dots,
			scope:New("Frame")({
				Name = `Dot{i}`,
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(0.5, math.sin(angle) * r, 0.5, -math.cos(angle) * r),
				Size = UDim2.fromOffset(DOT, DOT),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(progress) * RING >= i - 0.5 then Theme.Resource.Exp else Theme.Resource.Track
				end),
				ZIndex = 4,
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			})
		)
	end

	return scope:New("TextButton")({
		Name = "PetRing",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = props.Position,
		Size = UDim2.fromOffset(TARGET, TARGET),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		ZIndex = 4,
		-- owner 2026-12-15: the player can hide it (settings, Interface: "Pet ring")
		Visible = scope:Computed(function(use): boolean
			return use(def) ~= nil and use(showRing) ~= false
		end),
		[OnEvent("Activated")] = props.Open,
		[Children] = {
			scope:New("Frame")({
				Name = "Tile",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(SIZE, SIZE),
				BackgroundColor3 = Theme.Iron.Raised,
				ZIndex = 4,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1.5,
						Color = color,
					}),
					scope:New("TextLabel")({
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local d = use(def)
							return if d then d.icon else ""
						end),
						TextScaled = true,
						FontFace = Theme.Fonts.Body,
						TextColor3 = Theme.Iron.Heading,
						ZIndex = 5,
						[Children] = scope:New("UIPadding")({
							PaddingLeft = UDim.new(0, 5),
							PaddingRight = UDim.new(0, 5),
							PaddingTop = UDim.new(0, 5),
							PaddingBottom = UDim.new(0, 5),
						}),
					}),
				},
			}),
			dots :: any,
		},
	})
end

return PetRing
