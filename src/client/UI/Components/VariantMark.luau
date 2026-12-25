--!strict
-- 2026-12-24 (owner: "a default emoji, not an icon in our style"): the marks before a monster's name as pictures: one
-- star Elite, two Elite II, a crown a boss (Logic/Nameplate.BADGE_ART), and the arrow of a monster walking home. Used
-- by the monster plate and the target frame. The pictures are built only for a monster that has a mark (most have
-- none) and rebuilt only when the marks change.
-- 2026-12-25: a skull before them for the strengthened monsters of a party hunting ground.
--   VariantMark(scope, { Variant, Returning?, Strong?, Side, ... }) -> Frame, VariantMark.width(variant, returning,
--   side, strong) px, VariantMark.strong(model)

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaProfiles = require(ReplicatedStorage.Shared.Data.AreaProfiles)
local ArtIcon = require(script.Parent.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Nameplate = require(ReplicatedStorage.Shared.Logic.Nameplate)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Variant: UsedAs<string?>,
	Returning: UsedAs<boolean>?,
	Strong: UsedAs<boolean>?, -- a monster of a party hunting ground (VariantMark.strong)
	Side: number, -- a picture's side
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	Transparency: UsedAs<number>?,
	Visible: UsedAs<boolean>?,
	ZIndex: number?,
}

local GAP = 1
local STRONG = "crest_undead" -- the skull of a lethal blow (Logic/TelegraphCue)
local GLYPH: { [string]: string } = { star = "★", crown = "❖", recall = "«", [STRONG] = "▲" }

local VariantMark = {}

local function icons(variant: string?, returning: boolean?, strong: boolean?): { string }
	local out: { string } = if returning then { "recall" } else {}
	if strong then
		table.insert(out, STRONG)
	end
	local badge: { string }? = Nameplate.BADGE_ART[variant or "normal"]
	if badge then
		for _, icon in badge do
			table.insert(out, icon)
		end
	end
	return out
end

-- 2026-12-25: whether a monster is a strengthened one of a party hunting ground (Entities/Monster's attribute).
function VariantMark.strong(model: Model?): boolean
	return model ~= nil and model:GetAttribute("AreaProfile") == AreaProfiles.PARTY.id
end

-- How much room the marks take, with a gap after them (0 without a mark).
function VariantMark.width(variant: string?, returning: boolean?, side: number, strong: boolean?): number
	local n = #icons(variant, returning, strong)
	return if n > 0 then n * (side + GAP) + 3 else 0
end

local function new(_: any, scope: Scope, props: Props): Frame
	local side = props.Side
	-- one string, so the pictures are not rebuilt while the monster only loses HP
	local marks = scope:Computed(function(use): string
		return table.concat(icons(use(props.Variant), use(props.Returning), use(props.Strong)), ",")
	end)
	return scope:New("Frame")({
		Name = "VariantMark",
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(0, side),
		AutomaticSize = Enum.AutomaticSize.X,
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Visible = if props.Visible ~= nil then props.Visible else true,
		ZIndex = props.ZIndex,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GAP),
			}) :: any,
			scope:Computed(function(use, inner: Scope): { Instance }
				local out: { Instance } = {}
				local list = use(marks)
				if list == "" then
					return out
				end
				for i, icon in string.split(list, ",") do
					table.insert(
						out,
						ArtIcon(inner, {
							LayoutOrder = i,
							Key = UiArt.hudIcon(icon),
							Glyph = GLYPH[icon] or "◆",
							GlyphColor = Theme.Brass.Bright,
							GlyphStroke = 0.3,
							Transparency = props.Transparency,
							Size = UDim2.fromOffset(side, side),
							ZIndex = props.ZIndex,
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = side - 3 },
						})
					)
				end
				return out
			end) :: any,
		} :: any,
	}) :: Frame
end

return setmetatable(VariantMark, { __call = new })
