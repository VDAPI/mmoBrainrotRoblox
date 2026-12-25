--!strict
-- The colour a dye is shown in (postac R11 v3): what it does to the clothes the player wears. A body B outfit takes a
-- dye's own colour there (`dye.bodyB`), any other look its main colour. The wardrobe asks about the outfit it shows
-- (Wardrobe/Model); the shops, which show no figure, about the worn one.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Components.ArtIcon)
local BodyB = require(ReplicatedStorage.Shared.Util.BodyB)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local State = require(script.Parent.State)
local Theme = require(script.Parent.Theme)
local UiArtState = require(script.Parent.UiArtState)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

local DyeLook = {}

-- The body B outfit the active character wears (Data/OutfitsB id); nil for the Roblox avatar, a kit and an outfit whose
-- models are not in the place.
function DyeLook.worn(use: Use): string?
	local account = use(State.Value({ "account" }))
	local class = use(State.Value({ "character", "class" }))
	local sex = CharacterLook.fitOf(use(State.Value({ "character", "look" })))
	if type(account) ~= "table" or type(class) ~= "string" then
		return nil
	elseif type(account.settings) == "table" and account.settings.robloxAvatar == true then
		return nil
	end
	local look = CharacterLook.bodyBOf(CharacterLook.outfitOf(account, class, sex), class)
	return if BodyB.ready(look) then look else nil
end

-- The colour (hex) of a cosmetic's tile: a dye's on the worn outfit, any other thing's own.
function DyeLook.color(use: Use, def: Cosmetics.Def): string
	return if def.dye then BodyB.dyeColor(DyeLook.worn(use), def.dye) else def.color
end

-- The picture of a cosmetic (Logic/UiArt). A dye's is a bottle painted in its main colour, so on a body B outfit it has
-- none: its tile shows the colour.
function DyeLook.art(use: Use, def: Cosmetics.Def): string?
	return if def.dye and DyeLook.worn(use) then nil else UiArtState.cosmetic(use, def.id)
end

-- A cosmetic's icon on a shop card: its picture or glyph; a dye on a body B outfit is a disc of its colour.
function DyeLook.icon(scope: Scope, def: Cosmetics.Def, size: number): Instance
	local disc = scope:Computed(function(use): boolean
		return def.dye ~= nil and DyeLook.worn(use) ~= nil
	end)
	return ArtIcon(scope, {
		Key = scope:Computed(function(use): string?
			return DyeLook.art(use, def)
		end),
		Glyph = scope:Computed(function(use): string
			return if use(disc) then "" else def.icon
		end),
		GlyphColor = Theme.readable(def.color, "paper"),
		Size = UDim2.fromOffset(size, size),
		Children = if def.dye
			then scope:New("Frame")({
				Name = "Disc",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(0.7, 0.7),
				Visible = disc,
				BackgroundColor3 = scope:Computed(function(use): Color3
					return Theme.tint(DyeLook.color(use, def))
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({ Color = Theme.Brass.Frame, Thickness = Theme.Stroke.Normal }),
				},
			})
			else nil,
	})
end

return DyeLook
