--!strict
-- The camera kick (owner 2026-11-10, skill juice): the one writer of Humanoid.CameraOffset for every shake of the game
-- (a boss's blow or roar, a heavy hit on us, our own big skills, others' big skills nearby; CombatFxController.shake
-- and VfxController call Kick). A kick's size and time come from Logic/CameraShake (the "Hit feel" option
-- settings.shake, 0 = none, and the graphics level); while any kick runs, a RenderStep just before the camera's (the
-- Roblox camera and CameraController's view from above both read CameraOffset) writes their sum, and the offset goes
-- back to zero after the last one. 2026-12-23: Zoom closes the camera in for a moment at our own signature blow
-- (FieldOfView): it gives the remembered value back at its end, and at once when we die or change character, when the
-- camera is not the player's any more (a cutscene, a film) or something else writes FieldOfView. Runs on the effect clock (AnimLab freezes a kick with the effect).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local CameraShakeLogic = require(ReplicatedStorage.Shared.Logic.CameraShake)
local Clock = require(script.Parent.Clock)
local State = require(script.Parent.Parent.UI.State)

local CameraShake = {}

local STEP_NAME = "VaelthornCameraKick"
local MAX_KICKS = 8 -- the oldest goes when more run at once (a storm of blows)
local MIN_STUDS = 0.01 -- a kick smaller than this is not started

local kicks: { CameraShakeLogic.Kick } = {}
local bound = false
local lastHumanoid: Humanoid? = nil
local rng = Random.new()

local function humanoidOf(): Humanoid?
	local character = Players.LocalPlayer.Character
	return if character then character:FindFirstChildOfClass("Humanoid") else nil
end

-- The zoom that runs: the camera, its own FieldOfView, the value we wrote last, whose body, the start and the degrees.
type Zoom = { camera: Camera, base: number, wrote: number, humanoid: Humanoid, start: number, degrees: number }
local zoom: Zoom? = nil

-- Ends the zoom at once and gives FieldOfView back (unless something else wrote it meanwhile). FilmController calls it
-- before it remembers the player's FieldOfView.
function CameraShake.EndZoom()
	local z = zoom
	if not z then
		return
	end
	zoom = nil
	if math.abs(z.camera.FieldOfView - z.wrote) < 0.01 then
		z.camera.FieldOfView = z.base
	end
end

local function stepZoom(humanoid: Humanoid?, now: number)
	local z = zoom
	if not z then
		return
	end
	local share = CameraShakeLogic.zoomEnvelope(now - z.start)
	if
		not share
		or humanoid ~= z.humanoid
		or z.humanoid.Health <= 0
		or Workspace.CurrentCamera ~= z.camera
		or z.camera.CameraType ~= Enum.CameraType.Custom
		or math.abs(z.camera.FieldOfView - z.wrote) >= 0.01
	then
		CameraShake.EndZoom()
		return
	end
	local value = z.base - z.degrees * share
	z.camera.FieldOfView = value
	z.wrote = value
end

local function step()
	local humanoid = humanoidOf()
	stepZoom(humanoid, Clock.now())
	-- a new character: the old one keeps no offset
	if lastHumanoid and lastHumanoid ~= humanoid and lastHumanoid.Parent then
		lastHumanoid.CameraOffset = Vector3.zero
	end
	lastHumanoid = humanoid
	local now = Clock.now()
	if CameraShakeLogic.prune(kicks, now) == 0 then
		if humanoid then
			humanoid.CameraOffset = Vector3.zero
		end
		lastHumanoid = nil
		if not zoom then
			bound = false
			RunService:UnbindFromRenderStep(STEP_NAME)
		end
		return
	end
	if humanoid then
		local x, y, z = CameraShakeLogic.offset(kicks, now)
		humanoid.CameraOffset = Vector3.new(x, y, z)
	end
end

local function bind()
	if not bound then
		bound = true
		RunService:BindToRenderStep(STEP_NAME, Enum.RenderPriority.Camera.Value - 1, step)
	end
end

-- Closes our camera in by `degrees` for a moment (Data/SkillJuice weight `zoom`), scaled by the "Hit feel" option. Only
-- while the camera is the player's; a new zoom takes the old one's place from the camera's own FieldOfView.
function CameraShake.Zoom(degrees: number)
	local size = CameraShakeLogic.zoomSize(degrees, State.Get({ "account", "settings", "shake" }))
	local camera = Workspace.CurrentCamera
	local humanoid = humanoidOf()
	if size <= 0 or not camera or not humanoid or humanoid.Health <= 0 then
		return
	end
	if camera.CameraType ~= Enum.CameraType.Custom then
		return
	end
	CameraShake.EndZoom()
	local base = camera.FieldOfView
	zoom = { camera = camera, base = base, wrote = base, humanoid = humanoid, start = Clock.now(), degrees = size }
	bind()
end

-- Shakes our camera with `strength` (0..1.5: 0.2 a light jolt, 0.5 a heavy blow, 1 a boss's slam), scaled by the
-- "Hit feel" option and the graphics level. walka-B: `toward` (world, optional) is the way the blow travels: the camera
-- jolts that way (in the root's frame at the kick's start) and springs back; without it a jolt of its own.
function CameraShake.Kick(strength: number, toward: Vector3?)
	local amp = CameraShakeLogic.amp(
		strength,
		State.Get({ "account", "settings", "shake" }),
		State.Get({ "account", "settings", "quality" })
	)
	local humanoid = humanoidOf()
	if amp < MIN_STUDS or not humanoid then
		return
	end
	local dx: number?, dz: number? = nil, nil
	local root = humanoid.RootPart
	if toward and root then
		local flat = Vector3.new(toward.X, 0, toward.Z)
		if flat.Magnitude > 0.05 then
			local into = root.CFrame:VectorToObjectSpace(flat.Unit)
			dx, dz = into.X, into.Z
		end
	end
	table.insert(kicks, {
		amp = amp,
		start = Clock.now(),
		seconds = CameraShakeLogic.seconds(strength),
		seed = rng:NextNumber(0, 2 * math.pi),
		dx = dx,
		dz = dz,
	})
	if #kicks > MAX_KICKS then
		table.remove(kicks, 1)
	end
	bind()
end

return CameraShake
