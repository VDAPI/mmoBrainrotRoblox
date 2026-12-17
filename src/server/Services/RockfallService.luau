--!strict
-- Open world S5 (docs/zespol/swiat/PLAN.md §12: the mountain shortcuts have traps): falling rocks on the stretches of
-- Wiszący Most and Szlak Olbrzymów under crumbling walls (Data/WayDangers `rockfalls`, Logic/PassDangers). Every TICK
-- s a zone with a living player in it drops a rock every `rockfall.every` s near one of them: a dark shadow on the
-- ground for `warn` s (step out of it), then the rock falls for `fall` s and hits every player within `radius` of
-- the impact for `damage` x the max HP (source "world"). The shadow, the rock and its shards are plain parts in
-- Workspace.World.Rockfalls, gone after a few seconds. Off (the live game, VaelOpenWorld unset): Start does nothing.

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Log = require(Shared.Util.Log)
local PassDangers = require(Shared.Logic.PassDangers)
local Rng = require(Shared.Logic.Rng)
local WayDangers = require(Shared.Data.WayDangers)
local WorldLayout = require(Shared.Data.WorldLayout)

local log = Log.new("Rockfall")

local RockfallService = {
	Name = "RockfallService",
	Deps = { "ResourceService" },
}

local TICK = 0.5
local SPREAD = 4 -- studs round the target the rock may land
local DROP = 48 -- studs over the ground the rock starts its fall

local ResourceService: any
local rng = Rng.new(os.time())
local nextAt: { [string]: number } = {}
local folder: Folder? = nil

local function container(): Folder
	local f = folder
	if f and f.Parent then
		return f
	end
	local world = Workspace:FindFirstChild("World") or Workspace
	local made = Instance.new("Folder")
	made.Name = "Rockfalls"
	made.Parent = world
	folder = made
	return made
end

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function hit(point: Vector3)
	local cfg = WayDangers.rockfall
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root and not ResourceService.IsDead(player) then
			local d = root.Position - point
			if Vector3.new(d.X, 0, d.Z).Magnitude <= cfg.radius and d.Y > -4 and d.Y < 10 then
				ResourceService.Damage(player, ResourceService.Max(player, "hp") * cfg.damage, "world")
			end
		end
	end
end

-- The shadow, then the falling rock and its shards at the ground point.
local function drop(point: Vector3)
	local cfg = WayDangers.rockfall
	local parent = container()
	local shadow = Instance.new("Part")
	shadow.Name = "RockShadow"
	shadow.Shape = Enum.PartType.Cylinder
	shadow.Anchored = true
	shadow.CanCollide = false
	shadow.CanQuery = false
	shadow.CanTouch = false
	shadow.Material = Enum.Material.SmoothPlastic
	shadow.Color = Color3.fromRGB(24, 20, 18)
	shadow.Transparency = 0.75
	shadow.Size = Vector3.new(0.2, cfg.radius * 0.6, cfg.radius * 0.6)
	shadow.CFrame = CFrame.new(point + Vector3.new(0, 0.15, 0)) * CFrame.Angles(0, 0, math.rad(90))
	shadow.Parent = parent
	-- the shadow grows to the hit's reach and darkens while the rock comes
	TweenService:Create(shadow, TweenInfo.new(cfg.warn), {
		Size = Vector3.new(0.2, cfg.radius * 2, cfg.radius * 2),
		Transparency = 0.35,
	}):Play()
	Debris:AddItem(shadow, cfg.warn + cfg.fall + 0.3)
	task.delay(cfg.warn, function()
		local size = 3 + rng:float(0, 2)
		local rock = Instance.new("Part")
		rock.Name = "FallingRock"
		rock.Anchored = true
		rock.CanCollide = false
		rock.CanQuery = false
		rock.CanTouch = false
		rock.Material = Enum.Material.Rock
		rock.Color = Color3.fromRGB(104, 100, 94)
		rock.Size = Vector3.new(size, size * 0.8, size * 0.9)
		local spin = CFrame.Angles(rng:float(0, 6), rng:float(0, 6), rng:float(0, 6))
		rock.CFrame = CFrame.new(point + Vector3.new(0, DROP, 0)) * spin
		rock.Parent = parent
		local tween = TweenService:Create(
			rock,
			TweenInfo.new(cfg.fall, Enum.EasingStyle.Quad, Enum.EasingDirection.In),
			{ CFrame = CFrame.new(point + Vector3.new(0, size * 0.35, 0)) * spin * CFrame.Angles(1.2, 0, 0.8) }
		)
		tween:Play()
		Debris:AddItem(rock, cfg.fall + 3)
		task.delay(cfg.fall, function()
			hit(point)
			-- a few shards bounce off
			for _ = 1, 4 do
				local shard = Instance.new("Part")
				shard.Name = "RockShard"
				shard.Material = Enum.Material.Rock
				shard.Color = rock.Color
				shard.CanCollide = false
				shard.CanQuery = false
				shard.CanTouch = false
				shard.Size = Vector3.new(0.8, 0.6, 0.7) * rng:float(0.8, 1.6)
				shard.CFrame = CFrame.new(point + Vector3.new(0, 1.5, 0))
				shard.AssemblyLinearVelocity = Vector3.new(rng:float(-14, 14), rng:float(12, 22), rng:float(-14, 14))
				shard.Parent = parent
				Debris:AddItem(shard, 1.6)
			end
		end)
	end)
end

local function step(now: number)
	-- the living players in each zone
	local inZone: { [string]: { { zone: PassDangers.Zone, root: BasePart } } } = {}
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root and not ResourceService.IsDead(player) then
			local p = root.Position
			local zone = PassDangers.zoneAt(p.X, p.Y, p.Z)
			if zone then
				local list = inZone[zone.id] or {}
				table.insert(list, { zone = zone, root = root })
				inZone[zone.id] = list
			end
		end
	end
	local every = WayDangers.rockfall.every
	for id, list in inZone do
		local at = nextAt[id]
		if at == nil then
			-- a fresh zone waits a little before its first rock
			nextAt[id] = now + rng:float(every[1], every[2]) * 0.5
		elseif now >= at then
			nextAt[id] = now + rng:float(every[1], every[2])
			local target = list[rng:int(1, #list)]
			local p = target.root.Position
			local x, y, z = PassDangers.pick(target.zone, p.X, p.Z, SPREAD, rng)
			drop(Vector3.new(x, y, z))
		end
	end
	-- a zone left empty starts over
	for id in nextAt do
		if not inZone[id] then
			nextAt[id] = nil
		end
	end
end

function RockfallService.Init(registry)
	ResourceService = registry.Get("ResourceService")
end

function RockfallService.Start()
	if not WorldLayout.proto or #PassDangers.zones() == 0 then
		return
	end
	task.spawn(function()
		while true do
			task.wait(TICK)
			local ok, err = pcall(function(): any
				step(os.clock())
				return nil
			end)
			if not ok then
				log:warn("rockfall step failed: %s", tostring(err))
			end
		end
	end)
end

return RockfallService
