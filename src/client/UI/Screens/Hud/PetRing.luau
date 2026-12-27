--!strict
-- The pet that is out, in the HUD portrait (owner 2026-12-15, pets variant A; its look: owner 2026-12-27, "make it look
-- like a pet, not a purple nothing"; the frame without a panel): the last disc of the portrait's row with the pet's own
-- face (the head cut from the picture of its model, Data/PetFaces), a ring that fills clockwise with its PD towards the
-- next level (full at the top level; it skips the part under the level) and its level in a small badge. The tooltip says its name, category, level and PD; a click /
-- tap opens the pet window. It stands inside the portrait (Hud/Portrait), so it needs no HUD zone of its own. A still
-- picture: nothing runs per frame.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CooldownDial = require(script.Parent.CooldownDial)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PetFaces = require(ReplicatedStorage.Shared.Data.PetFaces)
local PetLevels = require(ReplicatedStorage.Shared.Data.PetLevels)
local PetProgress = require(ReplicatedStorage.Shared.Logic.PetProgress)
local PotionPress = require(ReplicatedStorage.Shared.Logic.PotionPress)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Position: Fusion.UsedAs<UDim2>, -- the medallion's centre in the portrait
	Visible: Fusion.UsedAs<boolean>, -- a pet is out and the player did not hide it (PetRing.shown)
	Open: () -> (),
}

-- diameters, from the outside in: the dark edge, the brass rim, the PD ring, the inner rim, the face
local EDGE = 40
local RING = 37
local INNER = 31.5
local FACE = 30
local TARGET = 44 -- the touch target over it
local BADGE = { x = 15.5, y = 9, h = 17, w = 17, wide = 22 } -- the level; `wide`: with two digits
-- the ring's degrees (clockwise from the top) the badge covers: the fill jumps over them
local GAP = { from = 92, span = 56 }

local PetRing = {}

local function petOf(use: Fusion.Use, equipped: Fusion.Value<any>): Cosmetics.Def?
	local id = use(equipped)
	local def = if type(id) == "string" then Cosmetics.get(id) else nil
	return if def and def.kind == "pet" then def else nil
end

-- Whether the medallion shows: a pet is out and the setting (owner 2026-12-15, Interface) is on.
function PetRing.shown(scope: Scope): Fusion.Computed<boolean>
	local equipped = State.Value({ "account", "pets", "equipped" })
	local setting = State.Value({ "account", "settings", "petRing" })
	return scope:Computed(function(use): boolean
		return petOf(use, equipped) ~= nil and use(setting) ~= false
	end)
end

-- The brass of the rims, lit from the top left.
local function brass(scope: Scope): Instance
	return scope:New("UIGradient")({
		Rotation = 45,
		Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Theme.Brass.Light),
			ColorSequenceKeypoint.new(0.5, Theme.Brass.Frame),
			ColorSequenceKeypoint.new(1, Theme.Brass.Dark),
		}),
	})
end

local function disc(scope: Scope, name: string, side: number, z: number, color: Color3, inside: any): Instance
	return scope:New("Frame")({
		Name = name,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(side, side),
		BackgroundColor3 = color,
		ZIndex = z,
		[Children] = { scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }), inside } :: any,
	})
end

function PetRing.new(scope: Scope, props: Props): Instance
	local equipped = State.Value({ "account", "pets", "equipped" })
	local levels = State.Value({ "account", "pets", "levels" })
	local def = scope:Computed(function(use): Cosmetics.Def?
		return petOf(use, equipped)
	end)
	local level = scope:Computed(function(use): number
		local d = use(def)
		return if d then PetProgress.entry(use(levels), d.id).lv else 1
	end)
	-- what is left to the next level (0 at the top): the dark part of the ring
	local left = scope:Computed(function(use): number
		local d = use(def)
		if not d then
			return 1
		end
		local e = PetProgress.entry(use(levels), d.id)
		if e.lv >= PetLevels.MAX_LEVEL then
			return 0
		end
		local lit = math.clamp(e.xp / math.max(1, PetProgress.toNext(e.lv)), 0, 1) * (360 - GAP.span)
		return 1 - (if lit > GAP.from then lit + GAP.span else lit) / 360
	end)

	local key = scope:Computed(function(use): string?
		local d = use(def)
		return if d then UiArtState.cosmetic(use, d.id) else nil
	end)
	local look = scope:Computed(function(use): UiArtState.Look?
		return UiArtState.look(use, use(key))
	end)
	-- the head's square in the picture (an old picture without one shows whole)
	local face = scope:Computed(function(use): { number }?
		return PetFaces[use(key) or ""]
	end)

	local pressedAt: number? = nil
	local button = scope:New("TextButton")({
		Name = "PetRing",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = props.Position,
		Size = UDim2.fromOffset(TARGET, TARGET),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		ZIndex = 5,
		Visible = props.Visible,
		-- a touch held for the tooltip was reading it: its release opens nothing (as Hud/Portrait's PvP shield)
		[OnEvent("InputBegan")] = function(input: InputObject)
			pressedAt = if input.UserInputType == Enum.UserInputType.Touch then os.clock() else nil
		end,
		[OnEvent("Activated")] = function()
			local heldFor = if pressedAt then os.clock() - pressedAt else 0
			pressedAt = nil
			if heldFor < PotionPress.TIP_HOLD then
				props.Open()
			end
		end,
		[Children] = {
			disc(scope, "Edge", EDGE, 5, Theme.Resource.Track, nil),
			disc(
				scope,
				"Pd",
				RING,
				7,
				Theme.Resource.Exp:Lerp(Theme.Plain, 0.25),
				CooldownDial(
					scope,
					{ Fraction = left, Round = true, Color = Theme.Iron.Selected, Alpha = 0, ZIndex = 7 }
				)
			),
			disc(scope, "Inner", INNER, 8, Theme.Plain, brass(scope)),
			-- behind the face: the pet's colour as a lit iron tone, so a dark and a pale animal both stand off it
			disc(
				scope,
				"Back",
				FACE,
				9,
				Theme.Plain,
				scope:New("UIGradient")({
					Rotation = 90,
					Color = scope:Computed(function(use): ColorSequence
						local d = use(def)
						local tone = if d then Theme.tint(d.color) else Theme.Brass.Frame
						return ColorSequence.new(
							Theme.mix(Theme.mix(tone, Theme.Iron.Selected, 0.5), Theme.Plain, 0.18),
							Theme.mix(tone, Theme.Iron.Sunken, 0.65)
						)
					end),
				})
			),
			scope:New("ImageLabel")({
				Name = "Face",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(FACE, FACE),
				BackgroundTransparency = 1,
				Image = scope:Computed(function(use): string
					local l = use(look)
					return if l then l.image else ""
				end),
				ImageRectOffset = scope:Computed(function(use): Vector2
					local l, f = use(look), use(face)
					if not l then
						return Vector2.zero
					end
					return if f then l.offset + Vector2.new(f[1], f[2]) else l.offset
				end),
				ImageRectSize = scope:Computed(function(use): Vector2
					local l, f = use(look), use(face)
					if not l then
						return Vector2.zero
					end
					return if f then Vector2.new(f[3], f[3]) else l.size
				end),
				ZIndex = 10,
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			}),
			-- only when the picture could not load
			scope:New("TextLabel")({
				Name = "Glyph",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(FACE, FACE),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local d = use(def)
					return if d then d.icon else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.Heading,
				Visible = scope:Computed(function(use): boolean
					return use(look) == nil and not UiArtState.waiting(use, use(key))
				end),
				ZIndex = 10,
			}),
			-- the level
			scope:New("Frame")({
				Name = "Level",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(0.5, BADGE.x, 0.5, BADGE.y),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(if use(level) > 9 then BADGE.wide else BADGE.w, BADGE.h)
				end),
				BackgroundColor3 = Theme.Iron.Sunken,
				ZIndex = 11,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = Theme.Brass.Frame,
					}),
					scope:New("TextLabel")({
						Name = "Text",
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return tostring(use(level))
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Tiny,
						TextColor3 = Theme.Iron.Text,
						ZIndex = 12,
					}),
				},
			}),
		} :: any,
	})
	Tooltip.attach(
		scope,
		button :: GuiObject,
		scope:Computed(function(use): string
			local d = use(def)
			return if d then Text.get(use, d.nameKey) else ""
		end),
		scope:Computed(function(use): string?
			local d = use(def)
			if not d then
				return nil
			end
			local e = PetProgress.entry(use(levels), d.id)
			local category = PetLevels.CATEGORY[d.id]
			local first = Text.get(use, "pet.level", {
				n = e.lv,
				cat = if category then Text.get(use, `pet.cat.{category}`) else "",
			})
			local second = if e.lv >= PetLevels.MAX_LEVEL
				then Text.get(use, "pet.exp.max")
				else Text.get(use, "pet.exp", { xp = e.xp, need = PetProgress.toNext(e.lv) })
			return `{first}\n{second}`
		end)
	)
	return button
end

return PetRing
