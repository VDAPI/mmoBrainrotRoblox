--!strict
-- D1 (owner 2026-12-22: "I don't see a preview of the companions"): a live pet in any ViewportFrame: it breathes,
-- blinks, looks about, sits down after a few seconds, a flyer beats its wings (Anim/PetRig, Logic/PetMotion, the same
-- motion as in the world, standing still). It never turns by itself: `turn` is the player's hand. Its bones rest while
-- the viewport cannot be seen; `stop` ends it (its frame connection and its model).
-- A pet that puffs (Data/PetRigs `breath`) does it here too, drawn as squares (Vfx/PetBreath).
--   * UI/Components/PetPreview shows one alone (the pet window);
--   * a window with its own viewport (the wardrobe) puts one beside its figure; PetActor.closeUp brings that window's
--     camera to the pet and back.
-- The pet stands in a WorldModel of its own: a plain ViewportFrame does not promise to move a skinned mesh.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local PetBreath = require(script.Parent.Parent.Vfx.PetBreath)
local PetFrame = require(ReplicatedStorage.Shared.Logic.PetFrame)
local PetRig = require(script.Parent.PetRig)
local Rng = require(ReplicatedStorage.Shared.Logic.Rng)

local PetActor = {}

-- The light of a viewport that shows a pet alone (the wardrobe's)
PetActor.LIGHT = table.freeze({
	ambient = Color3.fromRGB(160, 150, 140),
	color = Color3.fromRGB(255, 240, 220),
	direction = Vector3.new(-1, -1, -1),
})

export type Actor = {
	model: Model,
	turn: (radians: number) -> (), -- turned about its middle, from where it was put
	-- the point to look at and the distance at zoom 1 (Logic/PetFrame), `fov` in degrees
	aim: (view: PetFrame.View, fov: number, aspect: number) -> (Vector3, number),
	stop: () -> (),
}

local HEAD_EASE = 5 -- per second: how fast a bust follows the head
local MAX_DT = 0.1

-- Whether `gui` can be seen: every frame round it visible and its screen on.
local function onScreen(gui: GuiObject): boolean
	local item: Instance? = gui
	while item do
		if item:IsA("GuiObject") and not item.Visible then
			return false
		elseif item:IsA("LayerCollector") then
			return item.Enabled
		end
		item = item.Parent
	end
	return false
end

local function vec(v: Vector3): PetFrame.Vec
	return { v.X, v.Y, v.Z }
end

-- Pet `petId` alive in `viewport`, its middle over `at` (default the origin), the floor at `at`, its front along `at`'s
-- look. Nil when the pet has no look.
function PetActor.new(viewport: ViewportFrame, petId: string, at: CFrame?): Actor?
	local built = CosmeticLook.buildPet(petId)
	if not built then
		return nil
	end
	local model: Model = built
	local place = at or CFrame.identity
	local stage = Instance.new("WorldModel")
	stage.Name = "PetStage"
	stage.Parent = viewport
	model.Parent = stage

	-- the box at rest in the space of the pivot (a rigid look has no attributes: its pivot is `lift` above its feet)
	local size, middle = model:GetAttribute("PetSize"), model:GetAttribute("PetMiddle")
	local liftAttr = model:GetAttribute("PetLift")
	local lift = if type(liftAttr) == "number" then liftAttr else 0
	local box, mid = Vector3.one, Vector3.zero
	if typeof(size) == "Vector3" and typeof(middle) == "Vector3" then
		box, mid = size, middle
	else
		local cf, extents = model:GetBoundingBox()
		box, mid = extents, model:GetPivot():PointToObjectSpace(cf.Position) + Vector3.new(0, lift, 0)
	end
	local flies = model:GetAttribute("Flies") == true

	local rig: PetRig.Rig? = nil
	local function guarded(run: () -> ())
		local ok, err = (pcall :: any)(run)
		if not ok then
			rig = nil -- the pet stays as it stands
			warn(`[PetActor] {petId}: bones off ({err})`)
		end
	end
	local breath: PetBreath.Breath? = nil
	guarded(function()
		local made = PetRig.new(model, Rng.seedOf(petId))
		rig = made
		breath = if made then PetBreath.new(model, made, stage) else nil
	end)

	local clock, turned = 0, 0
	local headRest: Vector3? = nil
	local head: Vector3? = nil
	-- the frame of the pet's root (its feet) now; the turn goes about the box's middle
	local function frame(): CFrame
		local hover = if flies then PetFrame.HOVER + math.sin(clock * 2.5) * PetFrame.BOB else 0
		return place * CFrame.Angles(0, turned, 0) * CFrame.new(-mid.X, hover, -mid.Z)
	end
	local function put()
		model:PivotTo(frame() * CFrame.new(0, lift, 0))
	end
	local function pose(dt: number, snap: boolean)
		clock += dt
		local bones = rig
		if bones then
			guarded(function()
				PetRig.step(bones, { now = clock, dt = dt, speed = 0, yawRate = 0, still = clock, snap = snap })
				local now = PetRig.jointAt(bones, PetFrame.HEAD)
				if now then
					headRest = headRest or now
					local from = head or now
					head = from:Lerp(now, 1 - math.exp(-HEAD_EASE * dt))
				end
			end)
		end
		if flies then
			put()
		end
		if breath and rig then
			PetBreath.step(breath, clock, viewport.CurrentCamera)
		end
	end
	put()
	pose(1 / 60, true)

	local connection = RunService.RenderStepped:Connect(function(dt: number)
		if onScreen(viewport) then
			pose(math.min(dt, MAX_DT), false)
		end
	end)

	return {
		model = model,
		turn = function(radians: number)
			if radians ~= turned then
				turned = radians
				put()
			end
		end,
		aim = function(view: PetFrame.View, fov: number, aspect: number): (Vector3, number)
			local target, distance = PetFrame.aim({
				size = vec(box),
				middle = vec(mid),
				head = if head then vec(head) else nil,
				headRest = if headRest then vec(headRest) else nil,
			}, view, math.rad(fov), aspect)
			local still = place * CFrame.Angles(0, turned, 0) * CFrame.new(-mid.X, 0, -mid.Z)
			local hover = if flies then PetFrame.HOVER else 0 -- the camera does not bob along
			return still:PointToWorldSpace(Vector3.new(target[1], target[2] + hover, target[3])), distance
		end,
		stop = function()
			connection:Disconnect()
			stage:Destroy()
		end,
	}
end

-- The camera of a window that shows a pet beside its figure: close on the pet while `set(actor)`, back at the window's
-- own view after `set(nil)`, eased between the two.
export type CloseUp = {
	set: (actor: Actor?) -> (),
	-- for PreviewTurn's Aim: the window's own aim in, the eased one out
	aim: (target: Vector3, distance: number, camera: Camera, viewport: ViewportFrame) -> (Vector3, number),
	-- for PreviewTurn's Spin: the hand turns the pet itself, the figure stays behind it
	spin: () -> ((radians: number) -> ())?,
}

local EASE_TIME = 0.45 -- seconds from one view to the other

function PetActor.closeUp(): CloseUp
	local actor: Actor? = nil
	local share: number? = nil -- 0 the window's view .. 1 the pet's (nil: not drawn yet, the first view is set at once)
	local last = os.clock()
	local near: Vector3? = nil
	local nearDistance = 0
	return {
		set = function(to: Actor?)
			actor = to
		end,
		aim = function(target: Vector3, distance: number, camera: Camera, viewport: ViewportFrame): (Vector3, number)
			local now = os.clock()
			local dt = now - last
			last = now
			local want = if actor then 1 else 0
			local at = share or want
			at = if at < want then math.min(want, at + dt / EASE_TIME) else math.max(want, at - dt / EASE_TIME)
			share = at
			if actor then
				local size = viewport.AbsoluteSize
				near, nearDistance = actor.aim("whole", camera.FieldOfView, size.X / math.max(size.Y, 1))
			end
			if at == 0 or not near then
				return target, distance
			end
			local k = at * at * (3 - 2 * at)
			return target:Lerp(near, k), distance + (nearDistance - distance) * k
		end,
		spin = function(): ((radians: number) -> ())?
			return if actor then actor.turn else nil
		end,
	}
end

return PetActor
