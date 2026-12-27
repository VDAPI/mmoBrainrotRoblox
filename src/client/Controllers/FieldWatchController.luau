--!strict
-- The watch over the fields on the client (owner 2026-12-17, docs/zespol/swiat/PLAN.md §14 "Straż pól"; data
-- Data/FieldWatch, rules Logic/FieldWatch, server FieldWatchService). Nothing here is replicated or collides.
--   * the patrols: a patrolling guard's figure (Data/Npcs, placed by the server at its loop's start) walks its loop
--     here, from the server time (Logic/FieldWatch.guardAt), so every client sees it in the same place with nothing
--     sent; only within the site's wake radius of the camera (farther it keeps its last place). Its root moves
--     (anchored, on the terrain under it); NpcAnimController reads the move as a walk (Logic/NpcSteps).
--   * the light: at night a guard near the camera carries a lantern (a patrol a torch), its light through the light
--     budget (Util/LightBudget); gone by day and far away.
--   * the alarm: the server marks the site's guards (WatchAlarm, WatchAlarmAt; WatchShout on the one nearest the
--     monster): they turn to the monster for RULES.alarmLook seconds, the shouter says a line in a bubble and the
--     tower sounds its horn (Data/Sfx "watch.horn").

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local DayCycle = require(ReplicatedStorage.Shared.Logic.DayCycle)
local FieldWatch = require(ReplicatedStorage.Shared.Logic.FieldWatch)
local LightBudget = require(script.Parent.Parent.Util.LightBudget)
local Streamed = require(script.Parent.Parent.Util.Streamed)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)

local FieldWatchController = {
	Name = "FieldWatchController",
	Deps = { "WorldController", "SfxController" },
}

local WorldController: any
local SfxController: any

local RULES = FieldWatch.RULES

local UPDATE = 1 / 30 -- seconds between two moves of a patrol far from the camera
-- Studs from the camera within which a patrol moves every frame (a tester 2026-12-27: "walk up to him and he lags": the
-- figure close up is posed every frame, NpcAnimController, but its root moved on every second one).
local SMOOTH_RADIUS = 120
local LIGHT_RADIUS = 160 -- studs from the camera within which a guard carries its light at night
local BUBBLE_RANGE = 120 -- studs from the camera within which the shout shows
local BUBBLE_SECONDS = 4
local FRESH = 6 -- seconds an alarm is news (an older attribute is a late joiner's: ignored)
local TURN = 4 -- rad per second a guard turns to the alarm and back

type Tracked = {
	guard: FieldWatch.Guard,
	model: Model,
	root: BasePart,
	lift: number?, -- the root's height over the ground under it (measured once the ground under its first place streams in)
	base: CFrame, -- a post's own place (as the server stands it)
	yaw: number, -- the facing shown (degrees)
	lookUntil: number, -- os.clock() until it looks at the alarm
	lookAt: Vector3?,
	light: BasePart?,
	last: number, -- os.clock() of its last move
}

local tracked: { [string]: Tracked } = {}
local visible: { [string]: boolean } = {}
local lastUpdate = 0
local brokenUntil = 0
local night = false

local function groundAt(x: number, z: number, near: number): number?
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { Workspace.Terrain }
	params.IgnoreWater = true
	local hit = Workspace:Raycast(Vector3.new(x, near + 40, z), Vector3.new(0, -120, 0), params)
	return if hit then hit.Position.Y else nil
end

local function yawCFrame(position: Vector3, facing: number): CFrame
	return CFrame.new(position) * CFrame.Angles(0, math.rad(facing), 0)
end

local function angleTo(from: number, to: number): number
	return (to - from + 180) % 360 - 180
end

local function facingTo(from: Vector3, to: Vector3): number
	return FieldWatch.heading({ from.X, from.Z }, { to.X, to.Z })
end

local function dropLight(t: Tracked)
	local light = t.light
	if light then
		local point = light:FindFirstChildOfClass("PointLight")
		if point then
			LightBudget.Forget(point)
		end
		light:Destroy()
		t.light = nil
	end
end

-- A lantern (a post) or a torch (a patrol) in the guard's left hand.
local function makeLight(t: Tracked)
	local hand = t.model:FindFirstChild("LeftHand") :: BasePart?
	local holder = hand or t.root
	local torch = t.guard.kind == "patrol"
	local part = Instance.new("Part")
	part.Name = "FieldWatchLight"
	part.Size = if torch then Vector3.new(0.35, 1.6, 0.35) else Vector3.new(0.7, 0.9, 0.7)
	part.Color = if torch then Color3.fromHex("#FF9A3C") else Color3.fromHex("#FFC873")
	part.Material = Enum.Material.Neon
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Massless = true
	part.Anchored = false
	local offset = if hand then CFrame.new(0, if torch then 0.5 else -0.7, 0) else CFrame.new(-1.2, -0.6, -0.4)
	part.CFrame = holder.CFrame * offset
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = holder
	weld.Part1 = part
	weld.Parent = part
	local point = Instance.new("PointLight")
	point.Color = part.Color
	point.Range = if torch then 16 else 14
	point.Brightness = if torch then 1.6 else 1.2
	point.Shadows = false
	point.Parent = part
	part.Parent = t.model
	LightBudget.SetWanted(point, true)
	t.light = part
end

local function track(model: Model)
	local id = model.Name
	local guard = FieldWatch.guard(id)
	if not guard or tracked[id] then
		return
	end
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	local ground = groundAt(root.Position.X, root.Position.Z, root.Position.Y)
	local t: Tracked = {
		guard = guard,
		model = model,
		root = root,
		lift = if ground then root.Position.Y - ground else nil,
		base = root.CFrame,
		yaw = guard.facing,
		lookUntil = 0,
		lookAt = nil,
		light = nil,
		last = 0,
	}
	tracked[id] = t
	local alarm = model:GetAttributeChangedSignal("WatchAlarm"):Connect(function()
		local at = model:GetAttribute("WatchAlarm")
		local where = model:GetAttribute("WatchAlarmAt")
		if type(at) == "number" and typeof(where) == "Vector3" and Workspace:GetServerTimeNow() - at < FRESH then
			t.lookAt = where
			t.lookUntil = os.clock() + RULES.alarmLook
		end
	end)
	local shout = model:GetAttributeChangedSignal("WatchShoutAt"):Connect(function()
		local at = model:GetAttribute("WatchShoutAt")
		local key = model:GetAttribute("WatchShout")
		if type(at) ~= "number" or type(key) ~= "string" or Workspace:GetServerTimeNow() - at >= FRESH then
			return
		end
		FieldWatchController.Shout(t, key)
	end)
	Streamed.untilGone(model, { alarm, shout }, function()
		dropLight(t)
		if tracked[id] == t then
			tracked[id] = nil
		end
	end)
end

-- The shout in a bubble over the guard's head and the site's horn at its tower.
function FieldWatchController.Shout(t: Tracked, key: string)
	local camera = Workspace.CurrentCamera
	local head = t.model:FindFirstChild("Head") :: BasePart?
	local site = FieldWatch.site(t.guard.site)
	if site then
		local y = groundAt(site.tower.x, site.tower.z, t.root.Position.Y) or t.root.Position.Y
		pcall(SfxController.Play, "watch.horn", Vector3.new(site.tower.x, y + 14, site.tower.z), nil, `watch:{site.id}`)
	end
	if not head or not camera or (camera.CFrame.Position - head.Position).Magnitude > BUBBLE_RANGE then
		return
	end
	local old = t.model:FindFirstChild("FieldWatchShout")
	if old then
		old:Destroy()
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "FieldWatchShout"
	gui.Adornee = head
	gui.Size = UDim2.fromOffset(240, 80)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 4.2, 0)
	gui.MaxDistance = BUBBLE_RANGE
	gui.LightInfluence = 0
	local box = Instance.new("Frame")
	box.AnchorPoint = Vector2.new(0.5, 1)
	box.Position = UDim2.fromScale(0.5, 1)
	box.Size = UDim2.fromOffset(240, 0)
	box.AutomaticSize = Enum.AutomaticSize.Y
	box.BackgroundColor3 = Theme.Paper.Raised
	box.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = Theme.Corner.Medium
	corner.Parent = box
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.Paper.Border
	stroke.Thickness = 2
	stroke.Parent = box
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 8)
	padding.PaddingRight = UDim.new(0, 8)
	padding.PaddingTop = UDim.new(0, 5)
	padding.PaddingBottom = UDim.new(0, 5)
	padding.Parent = box
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 0)
	label.AutomaticSize = Enum.AutomaticSize.Y
	label.BackgroundTransparency = 1
	label.TextWrapped = true
	label.Text = Text.now(key)
	label.FontFace = Theme.Fonts.Body
	label.TextSize = Theme.TextSize.Small
	label.TextColor3 = Theme.Paper.Text
	label.Parent = box
	gui.Parent = t.model
	task.delay(BUBBLE_SECONDS, function()
		gui:Destroy()
	end)
end

-- Which sites the camera is near (the same hysteresis as the server's wake).
local function updateVisible(at: Vector3)
	for _, site in FieldWatch.SITES do
		local d = math.sqrt((at.X - site.watch[1]) ^ 2 + (at.Z - site.watch[2]) ^ 2)
		visible[site.id] = FieldWatch.awake(d, visible[site.id] == true)
	end
end

local function step(t: Tracked, dt: number, now: number, serverNow: number, at: Vector3)
	local guard = t.guard
	local x, z, facing
	if guard.patrol then
		x, z, facing = FieldWatch.guardAt(guard, serverNow)
	else
		x, z, facing = t.base.Position.X, t.base.Position.Z, guard.facing
	end
	local position = t.base.Position
	if guard.patrol then
		local lift = t.lift
		if not lift then
			-- the ground under the server's place first (the figure stands there until it walks)
			local under = groundAt(t.base.Position.X, t.base.Position.Z, t.base.Position.Y)
			if not under then
				return
			end
			lift = t.base.Position.Y - under
			t.lift = lift
		end
		local ground = groundAt(x, z, t.root.Position.Y)
		position = Vector3.new(x, if ground then ground + (lift :: number) else t.root.Position.Y, z)
	end
	local lookAt = t.lookAt
	if lookAt and now < t.lookUntil then
		facing = facingTo(position, lookAt)
	end
	local turn = angleTo(t.yaw, facing)
	local most = math.deg(TURN) * dt
	t.yaw = (t.yaw + math.clamp(turn, -most, most)) % 360
	local cf = yawCFrame(position, t.yaw)
	if (t.root.CFrame.Position - cf.Position).Magnitude > 0.01 or math.abs(turn) > 0.05 then
		t.root.CFrame = cf
	end
	-- the light at night near the camera
	local close = (position - at).Magnitude <= LIGHT_RADIUS
	if night and close then
		if not t.light then
			makeLight(t)
		end
	elseif t.light then
		dropLight(t)
	end
end

local function update()
	local now = os.clock()
	local camera = Workspace.CurrentCamera
	if now < brokenUntil or not camera then
		return
	end
	local at = camera.Focus.Position
	if now - lastUpdate >= UPDATE then
		lastUpdate = now
		updateVisible(at)
		if WorldController.HasDayNight() then
			local clock = WorldController.TimeOfDay()
			night = DayCycle.isNight(clock)
		else
			night = false
		end
	end
	local serverNow = Workspace:GetServerTimeNow()
	for _, t in tracked do
		if visible[t.guard.site] then
			local dt = now - t.last
			local smooth = t.guard.kind == "patrol" and (t.root.Position - at).Magnitude <= SMOOTH_RADIUS
			if smooth or dt >= UPDATE then
				t.last = now
				step(t, math.min(dt, 0.25), now, serverNow, at)
			end
		elseif t.light then
			dropLight(t)
		end
	end
end

function FieldWatchController.Init(registry: any)
	WorldController = registry.Get("WorldController")
	SfxController = registry.Get("SfxController")
end

function FieldWatchController.Start()
	task.spawn(function()
		local world = Workspace:WaitForChild("World", 120)
		local folder = world and world:WaitForChild("Npcs", 120)
		if not folder then
			return
		end
		local function added(child: Instance)
			if child:IsA("Model") and FieldWatch.guard(child.Name) then
				-- the figure's parts may still be arriving
				task.defer(function()
					if child:WaitForChild("HumanoidRootPart", 30) then
						track(child)
					end
				end)
			end
		end
		for _, child in folder:GetChildren() do
			added(child)
		end
		folder.ChildAdded:Connect(added)
	end)
	RunService.Heartbeat:Connect(function()
		local ok = pcall(update)
		if not ok then
			brokenUntil = os.clock() + 1 -- a broken frame waits a second, never spams
		end
	end)
end

return FieldWatchController
