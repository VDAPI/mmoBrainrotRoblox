--!strict
-- D1 (owner 2026-12-22: "I don't see a preview of the companions"): one pet from close by, alive (Anim/PetActor), in the
-- player's hand (Components/PreviewTurn: nothing turns by itself). View "whole" fills the frame with the pet, "bust"
-- with its head (the pet window's tile). `Icon` true (a phone, a list) shows its PNG instead when there is one; without
-- the PNG the pet itself, without a model its glyph. Only what is shown exists: the viewport, its frame connections and
-- the model go with a change of the pet and with the window's scope.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PetActor = require(script.Parent.Parent.Parent.Anim.PetActor)
local PetFrame = require(ReplicatedStorage.Shared.Logic.PetFrame)
local PreviewOrbit = require(ReplicatedStorage.Shared.Logic.PreviewOrbit)
local PreviewTurn = require(script.Parent.PreviewTurn)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Pet: UsedAs<string?>, -- a pet's cosmetic id
	View: PetFrame.View?, -- default "whole"
	Icon: UsedAs<boolean>?, -- its PNG when there is one
	Buttons: boolean?, -- ◀ ▶ at the sides (default: only for "whole")
	Surface: Theme.SurfaceName?, -- the buttons' background
	Corner: UDim?,
	GlyphColor: UsedAs<Color3>?,
	Name: string?,
	Size: UsedAs<UDim2>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: number?,
	Visible: UsedAs<boolean>?,
}

local FOV = 40 -- the previews' lens
local GLYPH_ROOM = UDim.new(0.15, 0)

local function PetPreview(scope: Scope, props: Props): Frame
	local view: PetFrame.View = props.View or "whole"
	local petId = scope:Computed(function(use): string?
		local id = use(props.Pet)
		local def = if id then Cosmetics.get(id) else nil
		return if def and def.kind == "pet" then id else nil
	end)
	local asIcon = scope:Computed(function(use): boolean
		local id = use(petId)
		return id ~= nil and use(props.Icon) == true and UiArtState.ready(use, UiArt.cosmetic(id))
	end)

	local function picture(s: Scope, id: string): Instance
		local def = Cosmetics.get(id)
		return ArtIcon(s, {
			Key = UiArt.cosmetic(id),
			Glyph = if def then def.icon else "",
			GlyphColor = props.GlyphColor or Theme.Paper.Heading,
			Size = UDim2.fromScale(1, 1),
			Corner = props.Corner,
			Label = { TextScaled = true, FontFace = Theme.Fonts.Body },
			LabelChildren = s:New("UIPadding")({
				PaddingLeft = GLYPH_ROOM,
				PaddingRight = GLYPH_ROOM,
				PaddingTop = GLYPH_ROOM,
				PaddingBottom = GLYPH_ROOM,
			}),
		})
	end

	local function live(s: Scope, id: string): Instance?
		local viewport = s:New("ViewportFrame")({
			Name = "Live",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			Ambient = Color3.fromRGB(160, 150, 140),
			LightColor = Color3.fromRGB(255, 240, 220),
			LightDirection = Vector3.new(-1, -1, -1),
			Active = true, -- a drag here turns the pet, not the game's camera
			[Children] = if props.Corner then s:New("UICorner")({ CornerRadius = props.Corner }) else nil,
		}) :: ViewportFrame
		local actor = PetActor.new(viewport, id)
		if not actor then
			viewport:Destroy()
			return nil
		end
		table.insert(s, actor.stop)
		local camera = Instance.new("Camera")
		camera.FieldOfView = FOV
		camera.Parent = viewport
		viewport.CurrentCamera = camera
		table.insert(s, camera)
		PreviewTurn(s, {
			Viewport = viewport,
			Camera = camera,
			Yaw = PreviewOrbit.THREE_QUARTER,
			Buttons = if props.Buttons ~= nil then props.Buttons else view == "whole",
			Surface = props.Surface,
			Aim = function(): (Vector3, number)
				local size = viewport.AbsoluteSize
				return actor.aim(view, FOV, size.X / math.max(size.Y, 1))
			end,
		})
		return viewport
	end

	return scope:New("Frame")({
		Name = props.Name or "PetPreview",
		Size = props.Size or UDim2.fromScale(1, 1),
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		Visible = if props.Visible ~= nil then props.Visible else true,
		BackgroundTransparency = 1,
		[Children] = scope:Computed(function(use, s: Scope): Instance?
			local id = use(petId)
			if not id then
				return nil
			end
			return (if use(asIcon) then nil else live(s, id)) or picture(s, id)
		end) :: any,
	}) :: Frame
end

return PetPreview
