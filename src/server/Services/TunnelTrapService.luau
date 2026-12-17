--!strict
-- Open world S5 (PLAN §12 "shortcuts are harder: traps"): the traps of the tunnel ways (Logic/TunnelWay.traps, places in
-- Data/Terrain/Tunnels, numbers in Config.Tunnels). Every INTERVAL s each living character is tested against the traps
-- near it; a character in a resting trap's reach sets it off: a creak and a puff of dust (the deadfall's net shakes,
-- the cracked prop sheds grit), and `warn` s later whoever still stands in its reach takes `damage` of their max HP
-- (ResourceService.Damage, source "trap") while rock or crates fall there. Then the trap rests `cooldown` s. Step out
-- in time and nothing happens. Off (the live game, VaelOpenWorld unset): Start does nothing.

local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Log = require(Shared.Util.Log)
local TunnelWay = require(Shared.Logic.TunnelWay)
local WorldLayout = require(Shared.Data.WorldLayout)

local log = Log.new("TunnelTrap")

local TunnelTrapService = {
	Name = "TunnelTrapService",
	Deps = { "ResourceService" },
}

local INTERVAL = 0.2
local FALLING = 4 -- pieces that drop when a trap springs (looks only, no collision)

local ResourceService: any

type State = { trap: TunnelWay.Trap, readyAt: number, springAt: number? }

local states: { State } = {}

local function rootOf(player: Player): BasePart?
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- A puff of dust under the roof over the trap (a short burst, then the emitter goes).
local function dust(trap: TunnelWay.Trap)
	local anchor = Instance.new("Part")
	anchor.Name = "TrapDust"
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.CanQuery = false
	anchor.CanTouch = false
	anchor.Transparency = 1
	anchor.Size = Vector3.new(trap.r * 1.6, 0.4, trap.r * 1.6)
	anchor.Position = Vector3.new(trap.x, trap.roof - 1.5, trap.z)
	local emitter = Instance.new("ParticleEmitter")
	emitter.Color = ColorSequence.new(Color3.fromRGB(150, 138, 120))
	emitter.LightEmission = 0
	emitter.Size = NumberSequence.new(1.2, 3)
	emitter.Transparency = NumberSequence.new(0.35, 1)
	emitter.Lifetime = NumberRange.new(1, 1.6)
	emitter.Speed = NumberRange.new(2, 5)
	emitter.SpreadAngle = Vector2.new(40, 40)
	emitter.Acceleration = Vector3.new(0, -8, 0)
	emitter.Rate = 0
	emitter.Parent = anchor
	anchor.Parent = Workspace
	emitter:Emit(24)
	Debris:AddItem(anchor, 3)
end

-- The falling pieces: rock (a rockfall) or crates and a log (a deadfall), dropped from the roof, gone after a while.
local function drop(trap: TunnelWay.Trap)
	for i = 1, FALLING do
		local piece = Instance.new("Part")
		piece.Name = "TrapPiece"
		piece.Anchored = false
		piece.CanCollide = true
		piece.CanQuery = false
		piece.CanTouch = false
		piece.CastShadow = false
		local a = (i / FALLING) * math.pi * 2
		local r = trap.r * 0.45
		if trap.kind == "deadfall" then
			piece.Material = Enum.Material.Wood
			piece.Color = Color3.fromRGB(96, 68, 46)
			piece.Size = Vector3.new(2.2, 2.2, 2.2)
		else
			piece.Material = Enum.Material.Slate
			piece.Color = Color3.fromRGB(92, 90, 96)
			piece.Size = Vector3.new(2.4, 1.8, 2)
		end
		piece.CFrame = CFrame.new(trap.x + math.cos(a) * r, trap.roof - 2.5, trap.z + math.sin(a) * r)
			* CFrame.Angles(a, a * 0.7, 0)
		piece.Parent = Workspace
		piece:SetNetworkOwner(nil)
		Debris:AddItem(piece, 4)
	end
end

local function spring(state: State, now: number)
	local trap = state.trap
	state.springAt = nil
	state.readyAt = now + trap.cooldown
	drop(trap)
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root and not ResourceService.IsDead(player) then
			local p = root.Position
			if TunnelWay.inTrap(trap, p.X, p.Y - 3, p.Z) then
				local amount = math.floor(ResourceService.Max(player, "hp") * trap.damage + 0.5)
				ResourceService.Damage(player, amount, "trap")
			end
		end
	end
end

local function step(now: number): ()
	local positions: { Vector3 } = {}
	for _, player in Players:GetPlayers() do
		local root = rootOf(player)
		if root and not ResourceService.IsDead(player) then
			table.insert(positions, root.Position)
		end
	end
	for _, state in states do
		local trap = state.trap
		if state.springAt then
			if now >= state.springAt then
				spring(state, now)
			end
			continue
		end
		if now < state.readyAt then
			continue
		end
		for _, p in positions do
			-- the root stands about 3 studs over the feet
			if TunnelWay.inTrap(trap, p.X, p.Y - 3, p.Z) then
				state.springAt = now + trap.warn
				dust(trap)
				break
			end
		end
	end
end

function TunnelTrapService.Init(registry)
	ResourceService = registry.Get("ResourceService")
end

function TunnelTrapService.Start()
	if not WorldLayout.proto then
		return
	end
	for _, trap in TunnelWay.traps() do
		table.insert(states, { trap = trap, readyAt = 0, springAt = nil })
	end
	if #states == 0 then
		return
	end
	log:info("%d tunnel traps armed", #states)
	task.spawn(function()
		while true do
			task.wait(INTERVAL)
			local ok, err = pcall(function()
				step(os.clock())
			end)
			if not ok then
				log:warn("trap step failed: %s", tostring(err))
			end
		end
	end)
end

return TunnelTrapService
