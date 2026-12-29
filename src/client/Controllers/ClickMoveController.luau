--!strict
-- Owner 2026-12-09 ("Niech po kliknięciu myszką da się chodzić na mapie LPM"): Margonem's click to move in the 3D world.
--   * A left click on the ground (TargetController.OnGroundClick: no enemy or teammate picked there, no window or
--     button under the cursor) walks the character to the clicked spot; a click on an NPC walks up to them like the
--     guide's "Walk" (NavController.WalkToNpc: ends facing them with the "Talk [E]" hint).
--   * Mouse only (a tap keeps stopping walks, the joystick moves on touch), not in shift lock / first person (the
--     click aims at the screen centre there), not during Auto Hunt (the server drives the character), not over
--     a ProximityPrompt that the click triggered. Setting "Click to move" (account.settings.clickMove, default on).
--   * The path comes from Util/PathAgent (the guide's agent); until it is there the character heads straight for the
--     spot, and without a path it keeps going straight. Stalls use Logic/WalkStall like the guide: jump, a new path,
--     a step aside, a new path, then a short note and a stop.
--   * A gold ring marks the spot (a short pulse on every click) and disappears on arrival or a stop.
--   * Stopped by the movement keys / joystick (TargetController.Halt, no walking on to the old spot), a new click, a run
--     to an enemy the player picked (Logic/GroundWalk: one that attacks us does not end it), the guide's walk, a teleport, death and a new character. The guide's target is never touched.

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GroundWalk = require(ReplicatedStorage.Shared.Logic.GroundWalk)
local NavPath = require(ReplicatedStorage.Shared.Logic.NavPath)
local NavTarget = require(script.Parent.Parent.UI.NavTarget)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PathAgent = require(script.Parent.Parent.Util.PathAgent)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local WalkStall = require(ReplicatedStorage.Shared.Logic.WalkStall)
local WorldPos = require(script.Parent.Parent.UI.WorldPos)

local ClickMoveController = {
	Name = "ClickMoveController",
	Deps = { "TargetController", "NavController" },
}

local NAV = Config.Nav
local TICK = 0.1
local MOVE_TO_REFRESH = 1 -- seconds between MoveTo calls to the same waypoint (MoveTo gives up after 8 s)
local PROMPT_WINDOW = 0.25 -- a prompt triggered this close to the click took the click
local PROMPT_WAIT = 0.06 -- seconds the walk waits for a prompt to answer the same click
local RAY_LENGTH = 1000
local COLOR = Color3.fromHex("#F2E28A")
local FOLDER_NAME = "Vaelthorn_ClickMove"
-- Never the ground of a click: the character, the client's looks, living models (a dead monster's body, others).
local SKIP = {
	"Monsters",
	"VaelthornNav",
	"Vaelthorn_Effects",
	"Vaelthorn_CombatFx",
	"Vaelthorn_TownDetail",
	"Vaelthorn_ClientDecor",
	FOLDER_NAME,
}

local scope = Fusion.scoped(Fusion)
local TargetController: any
local NavController: any
local player = Players.LocalPlayer

-- Walk state.
local active = false
local token = 0
local destination = Vector3.zero
local points: { NavPath.Point } = {}
local index = 2
local pathVersion = 0
local issuedIndex = 0
local issuedAt = -math.huge
local sidestepUntil = -math.huge
local sidestepFlip = false
local promptAt = -math.huge
local stall = WalkStall.new()
local STALL: WalkStall.Params = { window = NAV.stallTime, gain = NAV.stallGain, recover = NAV.stallRecover }

-- The marker: an invisible anchor on the ground with a ring, a dot and a pulse ring.
local folder: Folder? = nil
local anchor: BasePart? = nil
local ring: CylinderHandleAdornment? = nil
local dot: CylinderHandleAdornment? = nil
local pulse: CylinderHandleAdornment? = nil
local pulseTween: Tween? = nil

local function root(): BasePart?
	local character = player.Character
	return character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function humanoid(): Humanoid?
	local character = player.Character
	return character and character:FindFirstChildOfClass("Humanoid")
end

local function flat(a: Vector3, b: Vector3): number
	return Vector2.new(a.X - b.X, a.Z - b.Z).Magnitude
end

local function toVector(p: NavPath.Point): Vector3
	return Vector3.new(p.x, p.y, p.z)
end

local function enabled(): boolean
	return State.Get({ "account", "settings", "clickMove" }) ~= false
end

local function adornment(name: string, parent: BasePart): CylinderHandleAdornment
	local a = Instance.new("CylinderHandleAdornment")
	a.Name = name
	a.Adornee = parent
	a.Color3 = COLOR
	a.AlwaysOnTop = false
	a.ZIndex = 1
	a.Height = 0.12
	-- the cylinder's axis is the adornee's Z: turned onto the part's up vector it lies on the ground
	a.CFrame = CFrame.Angles(math.rad(90), 0, 0)
	a.Transparency = 1
	a.Parent = parent
	return a
end

local function ensureMarker(): BasePart
	if anchor and anchor.Parent and folder and folder.Parent then
		return anchor
	end
	local f = Instance.new("Folder")
	f.Name = FOLDER_NAME
	f.Parent = Workspace
	folder = f
	local part = Instance.new("Part")
	part.Name = "Spot"
	part.Size = Vector3.new(0.2, 0.2, 0.2)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
	part.Parent = f
	anchor = part
	ring = adornment("Ring", part)
	dot = adornment("Dot", part)
	pulse = adornment("Pulse", part)
	return part
end

local function hideMarker()
	if pulseTween then
		pulseTween:Cancel()
		pulseTween = nil
	end
	for _, a in { ring, dot, pulse } do
		if a then
			a.Transparency = 1
		end
	end
end

local function showMarker(at: Vector3, normal: Vector3)
	local part = ensureMarker()
	-- lie flat on the ground (tilted with a slope): the part's up vector is the ground normal
	local up = if normal.Y > 0.5 then normal.Unit else Vector3.yAxis
	local side = up:Cross(Vector3.zAxis)
	if side.Magnitude < 0.01 then
		side = up:Cross(Vector3.xAxis)
	end
	part.CFrame = CFrame.fromMatrix(at + up * 0.12, side.Unit, up)
	local r, d, p = ring :: CylinderHandleAdornment, dot :: CylinderHandleAdornment, pulse :: CylinderHandleAdornment
	r.Radius, r.InnerRadius, r.Transparency = 1.5, 1.15, 0.2
	d.Radius, d.InnerRadius, d.Transparency = 0.35, 0, 0.15
	if pulseTween then
		pulseTween:Cancel()
	end
	p.Radius, p.InnerRadius, p.Transparency = 3.4, 3.05, 0.1
	local tween = TweenService:Create(
		p,
		TweenInfo.new(0.4, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
		{ Radius = 1.5, InnerRadius = 1.15, Transparency = 1 }
	)
	pulseTween = tween
	tween:Play()
end

local function stop(halt: boolean)
	if not active then
		return
	end
	active = false
	TargetController.SetGroundWalk(false)
	token += 1
	table.clear(points)
	WalkStall.reset(stall)
	sidestepUntil = -math.huge
	hideMarker()
	if halt then
		TargetController.Halt()
	end
end

function ClickMoveController.Stop()
	stop(true)
end

-- Asks for a path from `from` to the destination; the straight line stays until it comes.
local function compute(from: Vector3)
	token += 1
	local mine = token
	task.spawn(function()
		local path = PathAgent.compute(from, destination)
		if mine ~= token or not active then
			return
		end
		if path then
			points = path
			index = 2
			pathVersion += 1
			issuedIndex = 0
		end
	end)
end

local function start(spot: Vector3, normal: Vector3)
	local r, h = root(), humanoid()
	if not r or not h or h.Health <= 0 then
		return
	end
	if Fusion.peek(NavTarget.Walking) then
		NavController.StopWalk(true)
	end
	active = true
	TargetController.SetGroundWalk(true)
	destination = spot
	points = { { x = r.Position.X, y = r.Position.Y, z = r.Position.Z }, { x = spot.X, y = spot.Y, z = spot.Z } }
	index = 2
	pathVersion += 1
	issuedIndex = 0
	sidestepUntil = -math.huge
	WalkStall.reset(stall)
	showMarker(spot, normal)
	compute(r.Position)
end

local function arrive()
	stop(false)
end

local function stuck()
	stop(true)
	Toast.push(Text.now("nav.stuck"), "info", 3)
end

local function step()
	if not active then
		return
	end
	local r, h = root(), humanoid()
	if not r or not h or h.Health <= 0 or State.Get({ "death" }) ~= nil then
		stop(false)
		return
	end
	if State.Get({ "session", "phase" }) ~= "playing" then
		stop(false)
		return
	end
	if flat(r.Position, destination) <= NAV.clickArrive and math.abs(r.Position.Y - destination.Y) < 8 then
		arrive()
		return
	end
	local now = os.clock()
	if now < sidestepUntil or #points < 2 then
		return
	end
	local waypoint = points[index]
	while waypoint and index < #points and flat(r.Position, toVector(waypoint)) < NAV.waypointReach do
		index += 1
		waypoint = points[index]
	end
	if not waypoint then
		return
	end
	local target = toVector(waypoint)
	if index ~= issuedIndex or now - issuedAt > MOVE_TO_REFRESH then
		issuedIndex = index
		issuedAt = now
		h:MoveTo(target)
	end
	if waypoint.jump and flat(r.Position, target) < 6 then
		h.Jump = true
	end
	local action = WalkStall.step(
		stall,
		now,
		pathVersion * 10000 + index,
		flat(r.Position, target),
		flat(r.Position, destination),
		STALL
	)
	if action == "jump" then
		h.Jump = true
	elseif action == "repath" then
		compute(r.Position)
	elseif action == "sidestep" then
		sidestepFlip = not sidestepFlip
		local aside = PathAgent.sidestep(r.Position, target, sidestepFlip)
		if aside then
			sidestepUntil = now + NAV.sidestepTime
			h:MoveTo(aside)
			issuedIndex = 0
			token += 1
			local mine = token
			task.delay(NAV.sidestepTime, function()
				local rr = root()
				if active and mine == token and rr then
					compute(rr.Position)
				end
			end)
		else
			h.Jump = true
			compute(r.Position)
		end
	elseif action == "giveup" then
		stuck()
	end
end

local function excluded(): { Instance }
	local list: { Instance } = {}
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(list, other.Character)
		end
	end
	for _, name in SKIP do
		local f = Workspace:FindFirstChild(name)
		if f then
			table.insert(list, f)
		end
	end
	return list
end

-- The NPC whose model the ray hits first (colliding or not), or nil.
local function npcAt(ray: Ray, exclude: { Instance }): string?
	local world = Workspace:FindFirstChild("World")
	local npcFolder = world and world:FindFirstChild("Npcs")
	if not npcFolder then
		return nil
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = exclude
	params.IgnoreWater = true
	local hit = Workspace:Raycast(ray.Origin, ray.Direction * RAY_LENGTH, params)
	local instance: Instance? = hit and hit.Instance
	while instance and instance.Parent ~= npcFolder do
		instance = instance.Parent
	end
	if instance and Npcs.get(instance.Name) then
		return instance.Name
	end
	return nil
end

-- The walkable spot under the cursor (only what the character stands on: RespectCanCollide skips tree crowns, grass
-- and invisible looks) and its ground normal, or nil.
local function groundAt(ray: Ray, exclude: { Instance }): (Vector3?, Vector3?)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = exclude
	params.RespectCanCollide = true
	params.IgnoreWater = false
	local hit = Workspace:Raycast(ray.Origin, ray.Direction * RAY_LENGTH, params)
	if not hit then
		return nil, nil
	end
	if hit.Normal.Y >= 0.5 then
		return hit.Position, hit.Normal
	end
	-- a wall or a steep side: the ground just in front of it
	local outward = Vector3.new(hit.Normal.X, 0, hit.Normal.Z)
	local from = hit.Position + (if outward.Magnitude > 0.01 then outward.Unit * 2 else Vector3.zero)
	local down = Workspace:Raycast(from + Vector3.new(0, 3, 0), Vector3.new(0, -40, 0), params)
	if down and down.Normal.Y >= 0.5 then
		return down.Position, down.Normal
	end
	return nil, nil
end

-- Owner 2026-12-10: handlers that may take a ground click first (GatherController: a click on the water casts the
-- fishing rod there); the first that returns true takes it.
local claims: { (screenPosition: Vector2) -> boolean } = {}

function ClickMoveController.Claim(handler: (screenPosition: Vector2) -> boolean)
	table.insert(claims, handler)
end

local function onGroundClick(screenPosition: Vector2, touch: boolean)
	for _, claim in claims do
		if claim(screenPosition) then
			return
		end
	end
	if touch or not enabled() then
		return
	end
	if UserInputService.MouseBehavior == Enum.MouseBehavior.LockCenter then
		return -- shift lock / first person: the click aims at the screen centre
	end
	if TargetController.IsServerDriven() then
		return -- Auto Hunt moves the character
	end
	-- let a ProximityPrompt answer the same click first (its button is not in PlayerGui)
	task.wait(PROMPT_WAIT)
	if os.clock() - promptAt < PROMPT_WINDOW then
		return
	end
	local camera = Workspace.CurrentCamera
	local r = root()
	if not camera or not r then
		return
	end
	local ray = camera:ViewportPointToRay(screenPosition.X, screenPosition.Y)
	local exclude = excluded()
	local npcId = npcAt(ray, exclude)
	if npcId then
		stop(false)
		NavController.WalkToNpc(npcId)
		return
	end
	local spot, normal = groundAt(ray, exclude)
	if not spot or not normal then
		return
	end
	if flat(r.Position, spot) > NAV.clickRange then
		return
	end
	start(spot, normal)
end

function ClickMoveController.Init(registry)
	TargetController = registry.Get("TargetController")
	NavController = registry.Get("NavController")
end

function ClickMoveController.Start()
	TargetController.OnGroundClick(onGroundClick)
	ProximityPromptService.PromptTriggered:Connect(function()
		promptAt = os.clock()
	end)
	ProximityPromptService.PromptButtonHoldBegan:Connect(function()
		promptAt = os.clock()
	end)

	local elapsed = 0
	RunService.Heartbeat:Connect(function(dt)
		if not active then
			return
		end
		-- The player's own movement takes over at once; Halt keeps the character from walking on after release.
		local ends = GroundWalk.ends({
			moving = TargetController.MoveInput().Magnitude > 0.1,
			approaching = TargetController.IsApproaching(),
		})
		if ends then
			stop(ends == "halt")
			return
		end
		elapsed += dt
		if elapsed < TICK then
			return
		end
		elapsed = 0
		local ok, err = pcall(step :: any)
		if not ok then
			warn("[ClickMove] " .. tostring(err))
			stop(false)
		end
	end)
	-- The guide's walk takes the character over (it gives its own MoveTo).
	scope:Observer(NavTarget.Walking):onChange(function()
		if Fusion.peek(NavTarget.Walking) then
			stop(false)
		end
	end)
	scope:Observer(State.Value({ "character", "location", "map" })):onChange(function()
		if WorldPos.onFoot() then
			return -- open world S1: walked across a way (no teleport), the click-to-move goes on
		end
		stop(false)
	end)
	player.CharacterAdded:Connect(function()
		stop(false)
	end)
end

return ClickMoveController
