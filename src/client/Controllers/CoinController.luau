--!strict
-- Kapłan A (package K): the Fortune coins on the ground (Services/CoinService, folder Workspace.FortuneCoins). A coin
-- belongs to one player: the others never see it (local transparency, light off). Your own coins turn slowly and bob
-- a little so they read as something to pick up. Looks only; picking up is the server's (walk into it).

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local CoinController = {
	Name = "CoinController",
}

local SPIN = 2.2 -- rad/s
local BOB = 0.15 -- studs up and down
local BOB_SPEED = 2.5 -- rad/s

type Own = { part: BasePart, base: Vector3, phase: number }

local own: { [BasePart]: Own } = {}

local function track(part: Instance)
	if not part:IsA("BasePart") then
		return
	end
	if part:GetAttribute("Owner") ~= Players.LocalPlayer.UserId then
		part.LocalTransparencyModifier = 1
		local light = part:FindFirstChildOfClass("PointLight")
		if light then
			light.Enabled = false
		end
		return
	end
	own[part] = { part = part, base = part.Position, phase = math.random() * math.pi * 2 }
	-- the server moves a coin only while a magnet pulls it: follow the new spot
	part:GetPropertyChangedSignal("Position"):Connect(function()
		local entry = own[part]
		if entry and (part.Position - entry.base).Magnitude > BOB * 2 + 0.05 then
			entry.base = part.Position
		end
	end)
end

local function watch(folder: Instance)
	for _, child in folder:GetChildren() do
		track(child)
	end
	folder.ChildAdded:Connect(track)
	folder.ChildRemoved:Connect(function(child: Instance)
		if child:IsA("BasePart") then
			own[child] = nil
		end
	end)
end

function CoinController.Start()
	local existing = Workspace:FindFirstChild("FortuneCoins")
	if existing then
		watch(existing)
	end
	Workspace.ChildAdded:Connect(function(child: Instance)
		if child.Name == "FortuneCoins" and child:IsA("Folder") then
			watch(child)
		end
	end)
	RunService.RenderStepped:Connect(function()
		if next(own) == nil then
			return
		end
		local t = os.clock()
		for part, entry in own do
			if part.Parent == nil then
				own[part] = nil
				continue
			end
			local lift = math.sin(t * BOB_SPEED + entry.phase) * BOB
			part.CFrame = CFrame.new(entry.base + Vector3.new(0, lift, 0)) * CFrame.Angles(0, t * SPIN + entry.phase, 0)
		end
	end)
end

return CoinController
