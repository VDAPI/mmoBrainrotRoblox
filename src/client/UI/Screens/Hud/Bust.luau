--!strict
-- The own character's head and shoulders in the HUD portrait's medallion (owner 2026-12-25: "the frame of our character
-- should have our character in it"): face, hair, beard, outfit and dye as in the game, headwear and hood included. A
-- still picture: built and posed once (Anim/PreviewRig, stopped at once), nothing runs per frame, and made again only
-- when the look, the outfit, its dye, the class or the "Roblox avatar" switch changes. The game's look is dressed on
-- the server's mannequin, so a mount, a swing or a respawn never shows; the player's own Roblox avatar is a copy of
-- the character in the world. `Shown` is false while there is nothing to show (the class emblem stands in).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local OwnFigure = require(script.Parent.Parent.Parent.Components.OwnFigure)
local PreviewRig = require(script.Parent.Parent.Parent.Parent.Anim.PreviewRig)
local State = require(script.Parent.Parent.Parent.State)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Shown: Fusion.Value<boolean>, -- set here: a bust is in the frame
	ClassColor: Fusion.UsedAs<Color3>,
}

local REBUILD_AFTER = 0.25 -- s: several changes in a row make one bust
local FOV = 25
-- 2026-12-25 (seen in the game: the face was dark and looked down): almost straight ahead and a little from below the
-- eyes, so the character looks at the player
local YAW = math.rad(6)
local RISE = -0.05 -- the camera's height over the point it looks at, as a share of its distance
-- the picture's edges, in heads (the Head part's height)
local SHOULDERS = 0.32 -- under the chin
local HAT_MAX = 0.8 -- over the head: a taller hat, crest or horns run out of the frame, the face stays big
local MARGIN = 1.08 -- the round frame cuts the corners
local HELD = { "VaelthornWeapon", "VaelthornOffhand" }

-- The camera on the head of `model`, from a little under the chin to the top of what it wears on the head.
local function aim(camera: Camera, model: Model): boolean
	local head = model:FindFirstChild("Head")
	if not head or not head:IsA("BasePart") then
		return false
	end
	local at, unit = head.Position, head.Size.Y
	local top = at.Y + unit / 2
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") and item.Transparency < 1 then
			local off = item.Position - at
			if math.abs(off.X) < unit * 0.4 and math.abs(off.Z) < unit * 0.7 then
				local cf, size = item.CFrame, item.Size
				local half = (
					math.abs(cf.RightVector.Y) * size.X
					+ math.abs(cf.UpVector.Y) * size.Y
					+ math.abs(cf.LookVector.Y) * size.Z
				) / 2
				top = math.max(top, item.Position.Y + half)
			end
		end
	end
	top = math.min(top, at.Y + unit * (0.5 + HAT_MAX))
	local bottom = at.Y - unit * (0.5 + SHOULDERS)
	local point = Vector3.new(at.X, (top + bottom) / 2, at.Z)
	local distance = (top - bottom) / 2 * MARGIN / math.tan(math.rad(FOV / 2)) + unit / 2
	-- a figure at the origin faces -Z (Logic/PreviewOrbit.FRONT)
	local eye = point + Vector3.new(math.sin(YAW), RISE, -math.cos(YAW)) * distance
	camera.CFrame = CFrame.lookAt(eye, point)
	return true
end

local function Bust(scope: Scope, props: Props): Instance
	local classId = State.Value({ "character", "class" })
	local look = State.Value({ "character", "look" })
	local cosmetics = State.Value({ "account", "cosmetics" })
	local robloxAvatar = State.Value({ "account", "settings", "robloxAvatar" })
	local outfitId = scope:Computed(function(use): string?
		return CharacterLook.outfitOf({ cosmetics = use(cosmetics) }, use(classId))
	end)
	local dye = State.Value({ "account", "cosmetics", "equipped", "dye" })

	local viewport = scope:New("ViewportFrame")({
		Name = "Bust",
		Size = UDim2.fromScale(1, 1),
		-- a mid tone of the class colour: a dark hood and a pale face both stand off it
		BackgroundColor3 = scope:Computed(function(use): Color3
			return Theme.mix(use(props.ClassColor), Theme.Iron.Sunken, 0.6)
		end),
		-- the light falls from the camera's side, its upper left (the direction is the way the light travels; the
		-- figure faces -Z): the full light over this ambient would burn a pale face out
		Ambient = Color3.fromRGB(150, 150, 158),
		LightColor = Color3.fromRGB(165, 152, 135),
		LightDirection = Vector3.new(-0.5, -0.35, 1),
		Visible = props.Shown,
		[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
	}) :: ViewportFrame
	local camera = Instance.new("Camera")
	camera.FieldOfView = FOV
	camera.Parent = viewport
	viewport.CurrentCamera = camera
	table.insert(scope, camera)

	local alive = true
	local model: Model? = nil
	local function clear()
		if model then
			model:Destroy()
			model = nil
		end
	end
	table.insert(scope, function()
		alive = false
		clear()
	end)

	local function build(): Model?
		local class = Fusion.peek(classId)
		if type(class) ~= "string" or class == "" then
			return nil
		end
		local avatar = Fusion.peek(robloxAvatar) == true
		local spec = CharacterLook.resolve({
			classId = class,
			look = Fusion.peek(look),
			outfitId = Fusion.peek(outfitId),
			dye = Fusion.peek(dye),
			robloxAvatar = avatar,
		})
		local figure: Model
		if avatar then
			local clone = OwnFigure.clone()
			if not clone then
				return nil
			end
			for _, name in HELD do
				local held = clone:FindFirstChild(name)
				if held then
					held:Destroy()
				end
			end
			figure = clone
			AvatarBuild.applyProcedural(figure, spec, false, true)
		else
			if not ReplicatedStorage:FindFirstChild(AvatarBuild.MANNEQUIN) then
				return nil -- the server is still making it (ChildAdded below)
			end
			figure = AvatarBuild.previewFigure()
			AvatarBuild.applyProcedural(figure, spec, true, true)
		end
		PreviewRig.prepare(figure)
		local rig = PreviewRig.start(figure)
		if rig then
			rig.stop() -- posed once: a portrait stands still
		end
		return figure
	end

	local function rebuild()
		clear()
		local ok, made = pcall(build)
		if not ok then
			warn(`[Bust] {made}`)
		end
		local figure = if ok then made else nil
		if figure and aim(camera, figure) then
			figure.Parent = viewport
			model = figure
		elseif figure then
			figure:Destroy()
		end
		props.Shown:set(model ~= nil)
	end

	local pending = false
	local function later()
		if pending then
			return
		end
		pending = true
		task.delay(REBUILD_AFTER, function()
			pending = false
			if alive then
				rebuild()
			end
		end)
	end
	for _, value in { classId, look, outfitId, dye, robloxAvatar } :: { any } do
		table.insert(scope, scope:Observer(value):onChange(later))
	end
	table.insert(
		scope,
		ReplicatedStorage.ChildAdded:Connect(function(child)
			if child.Name == AvatarBuild.MANNEQUIN then
				later()
			end
		end)
	)

	-- the Roblox avatar is copied from the character in the world: again on a new body and once its clothes are on
	local player = Players.LocalPlayer
	local keyWatch: RBXScriptConnection? = nil
	local function onAvatar()
		if Fusion.peek(robloxAvatar) == true then
			later()
		end
	end
	local function watch(character: Model?)
		if keyWatch then
			keyWatch:Disconnect()
			keyWatch = nil
		end
		if character then
			keyWatch = character:GetAttributeChangedSignal(AvatarBuild.LOOK_KEY):Connect(onAvatar)
			onAvatar()
		end
	end
	watch(player.Character)
	table.insert(scope, player.CharacterAdded:Connect(watch))
	table.insert(scope, player.CharacterAppearanceLoaded:Connect(onAvatar))
	table.insert(scope, function()
		watch(nil)
	end)

	later()
	return viewport
end

return Bust
