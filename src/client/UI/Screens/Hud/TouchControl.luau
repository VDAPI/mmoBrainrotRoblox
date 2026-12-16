--!strict
-- HUD R02 (package `telefon`, audit R01 telefon P1-P3): what the round touch buttons of the right thumb share.
--   TouchControl.face(scope, props)   the face of a forged iron button: the HUD icon (UiArt.hudIcon, a colour icon
--                                     of F0c's sheet) with its caption as the fallback while the sheet is not
--                                     uploaded (the caption takes the size that fits the button, never under 13 px:
--                                     11 pt on a phone), and an optional value plate (seconds) at the bottom inside.
--   TouchControl.bindWhile(scope, id, root, when, options?)
--                                     UI/HudSlots.bind of `root` as element `id` while `when` is true (the phone's
--                                     buttons register only on a phone, the PC action bar only off it: both cannot
--                                     hold one id of HudSlots.Bound); nothing for an id Logic/HudLayout does not know
--                                     yet (the jump button until its SPECS line, WPISY-telefon).
--   TouchControl.bindPhone(scope, id, root, options?)  bindWhile on a phone (UI/PhoneLayout.Compact).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudLayout = require(ReplicatedStorage.Shared.Logic.HudLayout)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

local TouchControl = {}

-- The caption's least size: 13 virtual px is 11 pt at a phone's UI scale (the brief's floor on a phone).
TouchControl.MIN_TEXT = 13
-- The value plate (seconds) at the bottom inside the button: Caption size on a dark plate with a rim.
local PLATE_TEXT = Theme.TextSize.Caption
local PLATE_H = PLATE_TEXT + 4

export type FaceProps = {
	Key: UsedAs<string?>, -- a Logic/UiArt key (UiArt.hudIcon)
	Caption: UsedAs<string>, -- the fallback while the icon is not drawn
	Room: UsedAs<number>, -- the button's side (virtual px): the caption fits it less a margin
	Color: UsedAs<Color3>?, -- the caption's colour (default Iron.Text)
	Dim: UsedAs<boolean>?, -- greyed out (a cooldown, a block)
	Value: UsedAs<string>?, -- a short value on a plate at the bottom inside ("" = none)
	ZIndex: number?,
}

function TouchControl.face(scope: Scope, props: FaceProps): { Instance }
	local shown = ArtIcon.Shown(scope, props.Key)
	local z = props.ZIndex or 2
	local value = props.Value
	local hasValue = scope:Computed(function(use): boolean
		return value ~= nil and use(value) ~= ""
	end)
	return {
		ArtIcon.Image(scope, {
			Key = props.Key,
			Disabled = props.Dim,
			Size = UDim2.fromScale(0.62, 0.62),
			Position = UDim2.fromScale(0.5, 0.5),
			AnchorPoint = Vector2.new(0.5, 0.5),
			ZIndex = z,
		}),
		scope:New("TextLabel")({
			Name = "Caption",
			BackgroundTransparency = 1,
			Size = UDim2.fromScale(1, 1),
			Visible = scope:Computed(function(use): boolean
				return not use(shown) and not use(hasValue)
			end),
			Text = props.Caption,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = scope:Computed(function(use): number
				return TextMeasure.fitSize(
					use,
					use(props.Caption),
					Theme.Fonts.BodyBold,
					Theme.TextSize.Caption,
					TouchControl.MIN_TEXT,
					(use(props.Room) :: number) - 8
				)
			end),
			TextColor3 = scope:Computed(function(use): Color3
				local dim = props.Dim ~= nil and use(props.Dim) == true
				if dim then
					return Theme.Iron.TextMuted
				end
				return if props.Color ~= nil then use(props.Color) else Theme.Iron.Text
			end),
			ZIndex = z,
		}),
		scope:New("TextLabel")({
			Name = "Value",
			AnchorPoint = Vector2.new(0.5, 1),
			Position = UDim2.new(0.5, 0, 1, -3),
			Size = UDim2.fromOffset(PLATE_H * 2, PLATE_H),
			Visible = hasValue,
			BackgroundColor3 = Theme.Iron.Sunken,
			BackgroundTransparency = Theme.BadgeAlpha,
			Text = scope:Computed(function(use): string
				return if value ~= nil then use(value) else ""
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = PLATE_TEXT,
			TextColor3 = Theme.Iron.Text,
			ZIndex = z + 1,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
				scope:New("UIStroke")({ Thickness = 1, Color = Theme.Shade }),
			},
		}),
	}
end

-- Binds `root` as HUD element `id` (UI/HudSlots.bind) for as long as `when` is true.
function TouchControl.bindWhile(
	scope: Scope,
	id: string,
	root: GuiObject,
	when: UsedAs<boolean>,
	options: HudSlots.BindOptions?
)
	if not HudLayout.ELEMENTS[id] then
		return
	end
	local inner: Scope? = nil
	local function drop()
		if inner then
			Fusion.doCleanup(inner)
			inner = nil
		end
	end
	local function apply()
		local on = Fusion.peek(when) == true
		if on and not inner then
			local s = (scope :: any):innerScope() :: Scope
			inner = s
			HudSlots.bind(s, id, root, options)
		elseif not on then
			drop()
		end
	end
	if typeof(when) == "table" then
		scope:Observer(when :: any):onBind(apply)
	else
		apply()
	end
	table.insert(scope, drop)
end

-- Binds `root` as HUD element `id` on a phone only (UI/PhoneLayout.Compact).
function TouchControl.bindPhone(scope: Scope, id: string, root: GuiObject, options: HudSlots.BindOptions?)
	TouchControl.bindWhile(scope, id, root, PhoneLayout.Compact, options)
end

return TouchControl
