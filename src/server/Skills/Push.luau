--!strict
-- Knockback and pull of skills (S28): moves a monster (or a player in PvP, half the distance) along the ground over a
-- short moment. Bosses do not move. A ray along the path stops the move before walls (Logic/Knockback gets the free
-- fraction); the body is put back on the ground at the end and the monster's AI walks on from there.
-- S80: Push.Moved tells SkillService when a player starts being moved (a beam ends, Logic/Channel "knockback").
-- Cleric A (pakiet H): Push.leapTo moves the caster to an ally at once (Leap to the Wounded).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Frontline = require(ReplicatedStorage.Shared.Logic.Frontline)
local Knockback = require(ReplicatedStorage.Shared.Logic.Knockback)
local Signal = require(ReplicatedStorage.Packages.Signal)

local Push = {}

local SECONDS = 0.22
-- S76: how long a push / pull slides; a pulling trap or circleTarget waits this long before its blow
Push.DURATION = SECONDS
local moving: { [Model]: boolean } = {}

-- S65: told after every knockback / pull of an entity (CombatService breaks the Runic Seal of a moved player).
local movedHandlers: { (entity: any) -> () } = {}

function Push.OnMoved(handler: (entity: any) -> ())
	table.insert(movedHandlers, handler)
end

-- S80: fired when a knockback or a pull starts moving a player (channels end, Logic/Channel "knockback")
Push.Moved = Signal.new()

local function blockers(): RaycastParams
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local exclude: { Instance } = {}
	for _, name in { "Monsters", "Vaelthorn_Effects", "Vaelthorn_Loot", "Vaelthorn_CombatFx" } do
		local folder = Workspace:FindFirstChild(name)
		if folder then
			table.insert(exclude, folder)
		end
	end
	for _, player in game:GetService("Players"):GetPlayers() do
		if player.Character then
			table.insert(exclude, player.Character)
		end
	end
	params.FilterDescendantsInstances = exclude
	params.IgnoreWater = true
	return params
end

local function modelOf(entity: any): (Model?, BasePart?, string)
	if entity.kind == "monster" and entity.monster then
		local monster = entity.monster
		return monster.model, monster.root, if monster.isBoss then "boss" else "monster"
	end
	if entity.kind == "player" and entity.player then
		local model = entity.player.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		return model, root, "player"
	end
	return nil, nil, "boss"
end

-- Moves `entity` horizontally to `goal` (already shortened before walls).
local function slide(entity: any, model: Model, root: BasePart, goal: Vector3)
	if moving[model] then
		return
	end
	moving[model] = true
	if entity.kind == "player" then
		Push.Moved:Fire(entity)
	end
	local start = root.Position
	local offset = model:GetPivot().Position - start
	local params = blockers()
	local below = Workspace:Raycast(start + Vector3.new(0, 1, 0), Vector3.new(0, -30, 0), params)
	local height = if below then start.Y - below.Position.Y else nil
	local elapsed = 0
	local connection: RBXScriptConnection
	connection = RunService.Heartbeat:Connect(function(dt: number)
		elapsed += dt
		if not model.Parent or not root.Parent then
			connection:Disconnect()
			moving[model] = nil
			return
		end
		local u = math.min(1, elapsed / SECONDS)
		local at = start:Lerp(Vector3.new(goal.X, start.Y, goal.Z), Knockback.progress(u))
		model:PivotTo(CFrame.new(at + offset) * model:GetPivot().Rotation)
		if u >= 1 then
			connection:Disconnect()
			moving[model] = nil
			-- back on the ground (the slope may have changed under the path)
			local hit = Workspace:Raycast(at + Vector3.new(0, 6, 0), Vector3.new(0, -30, 0), params)
			if hit and height then
				local ground = Vector3.new(at.X, hit.Position.Y + height, at.Z)
				model:PivotTo(CFrame.new(ground + offset) * model:GetPivot().Rotation)
			end
			if entity.kind == "monster" and entity.monster and entity.monster.humanoid then
				entity.monster.humanoid:MoveTo(root.Position)
			end
			for _, handler in movedHandlers do
				handler(entity)
			end
		end
	end)
end

local function freeFraction(from: Vector3, direction: Vector3, distance: number): number
	if distance <= 0 then
		return 0
	end
	local origin = from + Vector3.new(0, 1.5, 0)
	local hit = Workspace:Raycast(origin, direction.Unit * (distance + Knockback.WALL_GAP), blockers())
	if not hit then
		return 1
	end
	return math.clamp((hit.Position - origin).Magnitude / distance, 0, 1)
end

-- Hunter A P6b (Unmoved, Services/HunterMarksmanService): fn(player) -> true keeps that player in place under
-- knockbacks (pulls still move them).
local steadyRules: { (player: Player) -> boolean } = {}

function Push.RegisterSteady(fn: (player: Player) -> boolean)
	table.insert(steadyRules, fn)
end

local function steady(entity: any): boolean
	local player = entity.kind == "player" and entity.player
	if not player then
		return false
	end
	for _, rule in steadyRules do
		if rule(player) then
			return true
		end
	end
	return false
end

-- Pushes `entity` `distance` studs away from `source` (position). Returns true when it moved.
function Push.knockback(entity: any, source: Vector3, distance: number): boolean
	if #steadyRules > 0 and steady(entity) then
		return false
	end
	local model, root, kind = modelOf(entity)
	if not model or not root then
		return false
	end
	local d = Knockback.scaled(distance, kind)
	if d <= 0 then
		return false
	end
	local p = root.Position
	local back = -root.CFrame.LookVector
	local dx, dz = Knockback.direction(p.X, p.Z, source.X, source.Z, back.X, back.Z)
	local direction = Vector3.new(dx, 0, dz)
	local gx, gz = Knockback.destination(p.X, p.Z, dx, dz, d, freeFraction(p, direction, d))
	slide(entity, model, root, Vector3.new(gx, p.Y, gz))
	return true
end

-- Pulls `entity` towards `to` (stops a little short).
function Push.pull(entity: any, to: Vector3): boolean
	local model, root, kind = modelOf(entity)
	if not model or not root then
		return false
	end
	local p = root.Position
	local d = Knockback.scaled(Knockback.pullDistance(p.X, p.Z, to.X, to.Z), kind)
	if d <= 0.5 then
		return false
	end
	local dx, dz = Knockback.direction(to.X, to.Z, p.X, p.Z)
	local direction = Vector3.new(dx, 0, dz)
	local gx, gz = Knockback.destination(p.X, p.Z, dx, dz, d, freeFraction(p, direction, d))
	slide(entity, model, root, Vector3.new(gx, p.Y, gz))
	return true
end

-- Cleric A (pakiet H, Leap to the Wounded): the caster leaps at once to Data/Skills.FRONTLINE.leapGap studs before
-- `at` (Logic/Frontline.landing), stopped before walls, facing `at`. Returns where they stand.
function Push.leapTo(player: Player, root: BasePart, at: Vector3): Vector3
	local model = player.Character
	local p = root.Position
	local lx, lz = Frontline.landing(p.X, p.Z, at.X, at.Z)
	local dx, dz = lx - p.X, lz - p.Z
	local d = math.sqrt(dx * dx + dz * dz)
	if not model or d < 0.5 then
		return p
	end
	local direction = Vector3.new(dx / d, 0, dz / d)
	local gx, gz = Knockback.destination(p.X, p.Z, direction.X, direction.Z, d, freeFraction(p, direction, d))
	local destination = Vector3.new(gx, p.Y, gz)
	local face = Vector3.new(at.X, p.Y, at.Z)
	if (face - destination).Magnitude < 0.1 then
		face = destination + direction
	end
	model:PivotTo(CFrame.lookAt(destination, face))
	return destination
end

return Push
