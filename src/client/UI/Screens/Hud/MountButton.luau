--!strict
-- Mount buttons (S96, docs/DESIGN-15.md §2): a slot after the potions in the action bar on PC (with the key label)
-- and a round button right of the sprint button on touch devices. Both only show once the character owns a mount
-- (MountController.Has); the accent colour means riding. Both call MountController.Toggle.
-- Final UI review 2026-11-10: a tablet's stands in the touch corner left of the page button (Logic/HudStack.MOUNT); at
-- its literal offsets it stood on party rows 3 and 4 and inside the thumbstick zone.
-- Owner 2026-12-16 after testing R02 ("the mounts have no icons / previews on the HUD"): both buttons show the
-- character's own mount (Logic/Mounts.activeOf, with its skin) in a small still ViewportFrame seen from its side
-- (Util/MountLook.preview, as in the mounts window); without one (the level 10 loan horse) the HUD sheet's mount icon.
-- There are no per-mount icon pictures (UiArt) yet: the preview stands in for them.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Motion = require(script.Parent.Parent.Parent.Motion)
local MountLook = require(ReplicatedStorage.Shared.Util.MountLook)
local Mounts = require(ReplicatedStorage.Shared.Logic.Mounts)
local PreviewOrbit = require(ReplicatedStorage.Shared.Logic.PreviewOrbit)
local State = require(script.Parent.Parent.Parent.State)
local Keybinds = require(script.Parent.Parent.Parent.Keybinds)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local TouchControl = require(script.Parent.TouchControl)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Riding: Fusion.UsedAs<any>,
	Has: Fusion.UsedAs<boolean>,
	OnToggle: () -> (),
	LayoutOrder: number?, -- slot: place in the action bar
	SlotSize: number?, -- slot: side (the action bar's slot size)
}

local TOUCH_SIZE = HudStack.TOUCH_BUTTON
local GLYPH = "»" -- only until the HUD sheet's icon loads (R02b: no colour emoji)

-- the side view of the preview: the mount window's point and pitch, a little nearer (the button is small)
local LOOK_AT = Vector3.new(0, 2.4, 0)
local PITCH = math.atan(2.4 / 13)
local DISTANCE = 11.5

local MountButton = {}

-- The button's face: the active mount's still preview, or the HUD sheet's mount icon while there is none.
local function face(scope: Scope, color: Fusion.UsedAs<Color3>): { Instance }
	local mounts = State.Value({ "character", "mounts" })
	local skins = State.Value({ "account", "cosmetics", "mountSkins" })
	local shown = scope:Computed(function(use): string
		local id = Mounts.activeOf(use(mounts) :: any)
		if not id then
			return ""
		end
		local map = use(skins)
		local worn = if type(map) == "table" then map[id] else nil
		return `{id}|{if type(worn) == "string" then worn else ""}`
	end)
	local hasModel = scope:Value(false)
	local viewport = scope:New("ViewportFrame")({
		Name = "Preview",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Ambient = Color3.fromRGB(170, 160, 150),
		LightColor = Color3.fromRGB(255, 240, 220),
		LightDirection = Vector3.new(-1, -1, -1),
		Visible = hasModel,
	}) :: ViewportFrame
	local camera = Instance.new("Camera")
	camera.FieldOfView = 40
	camera.Parent = viewport
	viewport.CurrentCamera = camera
	table.insert(scope, camera)
	local orbit = PreviewOrbit.new(PreviewOrbit.SIDE, PITCH)
	local x, y, z = PreviewOrbit.eye(orbit, DISTANCE)
	camera.CFrame = CFrame.lookAt(LOOK_AT + Vector3.new(x, y, z), LOOK_AT)
	local model: Model? = nil
	local function rebuild()
		if model then
			model:Destroy()
			model = nil
		end
		local key = Fusion.peek(shown)
		local id, skin = string.match(key, "^([^|]+)|(.*)$")
		if id then
			model = MountLook.preview(id, if skin ~= "" then skin else nil)
			if model then
				model.Parent = viewport
			end
		end
		hasModel:set(model ~= nil)
	end
	rebuild()
	scope:Observer(shown):onChange(rebuild)
	table.insert(scope, function()
		if model then
			model:Destroy()
		end
	end)
	return {
		viewport,
		ArtIcon(scope, {
			Key = UiArt.hudIcon("mount"),
			Glyph = GLYPH,
			GlyphColor = color,
			ImageScale = 0.7,
			Size = UDim2.fromScale(1, 1),
			Visible = scope:Computed(function(use): boolean
				return not use(hasModel)
			end),
		}),
	}
end

local function riding(use: Fusion.Use, value: Fusion.UsedAs<any>): boolean
	return use(value) == true
end

local function label(scope: Scope, props: Props): Fusion.Computed<string>
	return scope:Computed(function(use): string
		return Text.get(use, if riding(use, props.Riding) then "hud.dismount" else "hud.mount")
	end)
end

-- PC: a square slot after the potion bar.
function MountButton.Slot(scope: Scope, props: Props): Instance
	local size = props.SlotSize or 56
	local slot = scope:New("TextButton")({
		Name = "MountSlot",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromOffset(size, size),
		Visible = scope:Computed(function(use): boolean
			return use(props.Has) == true and use(Device.Touch) ~= true
		end),
		AutoButtonColor = false,
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if riding(use, props.Riding) then Theme.Iron.Accent else Theme.Iron.Raised
		end),
		BackgroundTransparency = Theme.HudAlpha,
		Text = "",
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			props.OnToggle()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = Theme.Glow.Ready,
			}),
			-- owner 2026-12-16: the character's mount (or the HUD sheet's icon)
			face(scope, Theme.Iron.Text) :: any,
			scope:New("TextLabel")({
				Name = "Key",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -4, 0, 2),
				Size = UDim2.fromOffset(16, 16),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundColor3 = Theme.Iron.Sunken, -- S136: the key on a plaque
				BackgroundTransparency = Theme.BadgeAlpha,
				Text = Keybinds.Label(scope, "mount"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.Text,
			}),
		},
	})
	Motion.feedback(scope, slot :: GuiButton, Theme.Corner.Small) -- W28: hover sheen and a sink while held
	Tooltip.attach(scope, slot :: GuiObject, label(scope, props))
	return slot
end

-- Touch: a round button right of the sprint button, in the same row.
function MountButton.Touch(scope: Scope, props: Props): Instance
	local button = scope:New("TextButton")({
		Name = "MountButton",
		-- W29: a phone's place is Logic/PhoneHud's; a tablet's the touch corner's (Logic/HudStack.MOUNT, its centre)
		AnchorPoint = PhoneLayout.Anchor(scope, "mount", Vector2.new(0.5, 0.5)),
		Position = PhoneLayout.Position(scope, "mount", UDim2.new(1, HudStack.MOUNT.x, 1, HudStack.MOUNT.y)),
		Size = PhoneLayout.Size(scope, "mount", UDim2.fromOffset(TOUCH_SIZE, TOUCH_SIZE)),
		Visible = scope:Computed(function(use): boolean
			return use(props.Has) == true and use(Device.Touch) == true
		end),
		AutoButtonColor = false,
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if riding(use, props.Riding) then Theme.Iron.Accent else Theme.Iron.Surface
		end),
		BackgroundTransparency = Theme.HudAlpha,
		Text = "",
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			props.OnToggle()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = Theme.Glow.Ready,
			}),
			-- owner 2026-12-16: the character's mount in the round button (a ring keeps it inside), else the HUD sheet's
			-- icon (HUD R02 telefon: the caption alone did not fit)
			scope:New("Frame")({
				Name = "Face",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(0.86, 0.86),
				BackgroundTransparency = 1,
				ClipsDescendants = true,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					face(
						scope,
						scope:Computed(function(use): Color3
							return if riding(use, props.Riding) then Theme.Iron.AccentText else Theme.Iron.Text
						end)
					) :: any,
				},
			}),
		},
	})
	Motion.feedback(scope, button :: GuiButton, nil) -- W28: sinks while held
	TouchControl.bindPhone(scope, "mount", button :: GuiObject)
	return button
end

return MountButton
