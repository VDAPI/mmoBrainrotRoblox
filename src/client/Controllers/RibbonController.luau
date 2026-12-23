--!strict
-- The ribbons of the auras that have them (Util/RibbonLook, 2026-12-23) crawl and clench on every client: their
-- attachments from Logic/RibbonMotion at the server's time, so everyone sees the same beat. Only the characters nearest to
-- the camera move; the others keep the ribbons as they were (they lie round the feet at any moment).

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Pool = require(script.Parent.Parent.Vfx.Pool)
local RibbonLook = require(ReplicatedStorage.Shared.Util.RibbonLook)
local State = require(script.Parent.Parent.UI.State)

local RibbonController = {
	Name = "RibbonController",
	Deps = {},
}

local RADIUS = 90 -- studs from the camera
local MOST, MOST_LOW = 10, 4 -- characters moved; on a phone or at low quality
local SETTLE = 5 -- how fast the ribbons take up a change of the run (share per second)
local CHECK = 0.5 -- seconds between the choices of the nearest

type Mover = {
	host: BasePart,
	root: BasePart,
	humanoid: Humanoid?,
	pose: RibbonLook.Pose,
	velocity: Vector3,
	low: boolean?, -- how fine its curves were last drawn
}

function RibbonController.Init(_registry) end

local function mover(host: Instance): Mover?
	local model = host.Parent
	local root = model and model:FindFirstChild("HumanoidRootPart")
	if not host:IsA("BasePart") or not root or not root:IsA("BasePart") then
		return nil
	end
	local pose = RibbonLook.bind(host)
	if not pose then
		return nil
	end
	return {
		host = host,
		root = root,
		humanoid = (model :: Instance):FindFirstChildOfClass("Humanoid"),
		pose = pose,
		velocity = Vector3.zero,
	}
end

function RibbonController.Start()
	local known: { [Instance]: Mover } = {}
	local moving: { Mover } = {}
	local untilCheck = 0

	local function choose()
		local camera = Workspace.CurrentCamera
		local eye = if camera then camera.CFrame.Position else Vector3.zero
		local near: { { mover: Mover, far: number } } = {}
		local seen: { [Instance]: Mover } = {}
		for _, host in CollectionService:GetTagged(RibbonLook.TAG) do
			if host:IsDescendantOf(Workspace) then
				local m = known[host] or mover(host)
				if m then
					seen[host] = m
					local far = (m.root.Position - eye).Magnitude
					if far <= RADIUS then
						table.insert(near, { mover = m, far = far })
					end
				end
			end
		end
		known = seen
		table.sort(near, function(a, b)
			return a.far < b.far
		end)
		local low = Pool.isTouch() or State.Get({ "account", "settings", "quality" }) == "low"
		moving = {}
		for i = 1, math.min(#near, if low then MOST_LOW else MOST) do
			local m = near[i].mover
			moving[i] = m
			if m.low ~= low then
				m.low = low
				RibbonLook.detail(m.host, low)
			end
		end
	end

	RunService.RenderStepped:Connect(function(dt: number)
		untilCheck -= dt
		if untilCheck <= 0 then
			untilCheck = CHECK
			choose()
		end
		if #moving == 0 then
			return
		end
		local now = Workspace:GetServerTimeNow()
		local take = 1 - math.exp(-SETTLE * dt)
		for _, m in moving do
			if m.host.Parent and m.root.Parent then
				local v = m.root.CFrame:VectorToObjectSpace(m.root.AssemblyLinearVelocity)
				m.velocity = m.velocity:Lerp(v, take)
				m.pose(now, m.velocity.X, m.velocity.Z, RibbonLook.ground(m.root, m.humanoid))
			end
		end
	end)
end

return RibbonController
